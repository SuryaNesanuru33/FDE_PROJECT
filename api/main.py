import asyncio
import json
import logging
import re
import time
import uuid
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException, Request, Response
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)
from pydantic import BaseModel

from .ingest import Client, Jsonb, db, land, migrate, sync
from .triage import ModelTriager, cfg, enabled, suggest


class Safe(logging.Formatter):
    def format(self, record):
        message = re.sub(r"[^\s\"<>]+@[^\s\"<>]+", "[email]", record.getMessage())
        return json.dumps(
            dict(
                event=re.sub(r"sk-ant-[\w-]+", "[key]", message), level=record.levelname
            )
        )


log = logging.getLogger("desk")
handler = logging.StreamHandler()
handler.setFormatter(Safe())
log.addHandler(handler)
log.setLevel(logging.INFO)
log.propagate = False
duration = Histogram("desk_request_seconds", "Request duration", ["route"])
errors = Counter("desk_errors", "Server failures")
last = Gauge("desk_last_sync", "Unix time of last successful import")
fallback = Counter("desk_fallback", "Model failures")


async def worker():
    while True:
        try:
            await asyncio.to_thread(sync)
            await asyncio.sleep(300)
        except Exception as e:
            log.error("sync_failed " + type(e).__name__)
            await asyncio.sleep(30)


@asynccontextmanager
async def lifespan(app):
    migrate()
    task = asyncio.create_task(worker())
    yield
    task.cancel()


app = FastAPI(lifespan=lifespan)


@app.middleware("http")
async def trace(request: Request, call_next):
    start = time.perf_counter()
    trace_id = uuid.uuid4().hex
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        response.headers["X-Trace-ID"] = trace_id
        return response
    finally:
        route = getattr(request.scope.get("route"), "path", "unknown")
        elapsed = time.perf_counter() - start
        duration.labels(route).observe(elapsed)
        if status >= 500:
            errors.inc()
        log.info(
            f"trace={trace_id} route={route} status={status} ms={elapsed * 1000:.1f}"
        )


@app.get("/healthz")
def live():
    return {"alive": True}


@app.get("/readyz")
def ready():
    try:
        with db() as c:
            c.execute("select 1 from tickets limit 1")
    except Exception:
        raise HTTPException(503, "Database unavailable")
    return {"ready": True}


@app.get("/metrics")
def metrics():
    with db() as c:
        last.set(
            c.execute(
                "select coalesce(extract(epoch from max(finished)),0) as ts from runs"
            ).fetchone()["ts"]
        )
    return Response(generate_latest(), headers={"Content-Type": CONTENT_TYPE_LATEST})


@app.post("/webhooks/ticket")
def receive(row: dict):
    client = Client()
    try:
        with db() as c:
            changed, bad, _ = land(c, row, client)
        return {"quarantined": bool(bad), "changed": changed}
    finally:
        client.http.close()


@app.get("/queue")
def queue():
    with db() as c:
        items = c.execute("""select external_id as id,payload->>'subj' as subject,payload->>'sender' as sender,
        updated from tickets where closed is null order by updated desc,external_id limit 40""").fetchall()
        return dict(items=items, name=cfg.name, teams=cfg.teams)


@app.get("/ticket/{key}")
def detail(key: str):
    with db() as c:
        t = c.execute(
            "select * from tickets where external_id=%s and closed is null for update",
            (key,),
        ).fetchone()
        if not t:
            raise HTTPException(409, "Already reviewed")
        run = c.execute(
            """select * from triage_runs where external_id=%s and created>= %s
          order by id desc limit 1""",
            (key, t["opened"]),
        ).fetchone()
        if not run:
            start = time.perf_counter()
            model = ModelTriager() if enabled() else None
            s = suggest(t["payload"], model)
            if s["source"] == "fallback":
                fallback.inc()
            ms = (time.perf_counter() - start) * 1000
            c.execute("update tickets set opened=now() where external_id=%s", (key,))
            run = c.execute(
                """insert into triage_runs(external_id,suggestion,ms,usd)
                values(%s,%s,%s,%s) returning *""",
                (key, Jsonb(s), ms, s["usd"]),
            ).fetchone()
        return dict(ticket=t["payload"], account=t["account"], run=run)


class Decision(BaseModel):
    category: str
    urgency: Literal["High", "Normal"]
    draft: str
    accepted: bool


@app.post("/decision/{rid}")
def decide(rid: int, d: Decision):
    if d.category not in cfg.teams:
        raise HTTPException(422)
    with db() as c:
        row = c.execute(
            """update tickets t set closed=clock_timestamp() from triage_runs r
        where r.id=%s and t.external_id=r.external_id and t.closed is null and t.opened=r.created
        returning t.payload,r.suggestion,extract(epoch from t.closed-t.opened) as seconds""",
            (rid,),
        ).fetchone()
        if not row:
            raise HTTPException(409, "Stale decision")
        label = d.model_dump(exclude={"accepted"})
        if d.accepted and any(row["suggestion"][k] != v for k, v in label.items()):
            raise HTTPException(422)
        c.execute(
            "insert into corrections(run_id,accepted,label,sample,seconds) values(%s,%s,%s,%s,%s)",
            (rid, d.accepted, Jsonb(label), Jsonb(row["payload"]), row["seconds"]),
        )
    return {"saved": True}


@app.get("/stats")
def stats():
    with db() as c:
        data = c.execute("""select count(*) reviewed,count(*) filter(where accepted) accepted,
        coalesce(sum(seconds),0) seconds from corrections""").fetchone()
        data.update(
            c.execute(
                """select count(*) pending from tickets where closed is null"""
            ).fetchone()
        )
        data.update(
            c.execute("""select count(*) filter(where suggestion->>'source'='fallback') failures,
        count(*) filter(where suggestion->>'escalate'='true') escalated,
        coalesce(sum(usd),0) cost,coalesce(percentile_cont(.95) within group(order by ms),0) p95 from triage_runs""").fetchone()
        )
        data.update(
            c.execute("""select count(*) filter(where reason is not null) quarantined,
        count(*) landed,max(received) latest from raw_events""").fetchone()
        )
        data["run"] = c.execute(
            "select * from runs order by id desc limit 1"
        ).fetchone()
        data["minutes"] = cfg.minutes
        data["mode"] = "Claude" if enabled() else "Rules"
        return data
