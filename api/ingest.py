import csv
import io
import os
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx
import psycopg
from prometheus_client import Counter
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field, ValidationError, field_validator

retries = Counter("upstream_retries", "Failed requests", ["reason"])


def db():
    return psycopg.connect(
        os.environ["DATABASE_URL"], row_factory=dict_row, connect_timeout=4
    )


def migrate():
    with db() as c:
        c.execute(Path("migrations/001.sql").read_text())


class Ticket(BaseModel):
    ticketId: str = Field(min_length=1, max_length=120, pattern=r"^[\w.-]+$")
    createdOn: datetime
    updatedOn: datetime | None = None
    fromAddr: str = Field(pattern=r"^[^@\s]+@[a-zA-Z0-9.-]+$")
    subj: str = Field(min_length=1, max_length=500)
    bodyText: str = Field(min_length=1, max_length=20000)
    sender: str = "Customer"
    prio: str | None = None

    @field_validator("createdOn", "updatedOn", mode="before")
    @classmethod
    def parse(cls, v):
        if not isinstance(v, str):
            raise ValueError("invalid date")
        try:
            d = datetime.fromisoformat(v)
        except ValueError:
            d = datetime.strptime(v, "%d/%m/%Y %H:%M")
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


class Client:
    def __init__(self):
        self.http = httpx.Client(
            base_url=os.getenv("UPSTREAM", "http://mock:8000"), timeout=3
        )
        self.accounts = {}
        self.last = 0

    def get(self, path, **params):
        for attempt in range(6):
            time.sleep(max(0, self.last + 0.2 - time.monotonic()))
            self.last = time.monotonic()
            delay = 0
            try:
                r = self.http.get(path, params=params)
                if r.status_code == 404 and path.startswith("/accounts/"):
                    return None
                if r.status_code != 429 and r.status_code < 500:
                    return r.raise_for_status()
                delay = float(r.headers.get("Retry-After", 0))
                reason = str(r.status_code)
            except httpx.TransportError:
                reason = "transport"
            retries.labels(reason).inc()
            time.sleep(delay + random.uniform(0, 0.15 * 2**attempt))
        raise RuntimeError("retry budget exhausted")


def land(c, row, client):
    rid = c.execute(
        "insert into raw_events(payload) values(%s) returning id", (Jsonb(row),)
    ).fetchone()["id"]
    try:
        t = Ticket.model_validate(row)
    except ValidationError as e:
        reason = ", ".join(str(x["loc"][0]) + ":" + x["type"] for x in e.errors())
        c.execute("update raw_events set reason=%s where id=%s", (reason, rid))
        return 0, 1, None
    domain = t.fromAddr.split("@")[1].lower()
    if domain not in client.accounts:
        try:
            result = client.get("/accounts/" + domain)
            client.accounts[domain] = result.json()["name"] if result else None
        except (httpx.HTTPError, RuntimeError, KeyError, ValueError):
            c.execute(
                "insert into dead_letters(source,reason) values('account',%s)",
                (str(rid),),
            )
            client.accounts[domain] = None
    stamp = t.updatedOn or t.createdOn
    changed = c.execute(
        """insert into tickets(external_id,updated,payload,account) values(%s,%s,%s,%s)
      on conflict(external_id) do update set updated=excluded.updated,payload=excluded.payload,
      account=excluded.account,opened=null,closed=null where tickets.updated<excluded.updated""",
        (t.ticketId, stamp, Jsonb(t.model_dump(mode="json")), client.accounts[domain]),
    ).rowcount
    return changed, 0, stamp


def sync():
    client = Client()
    with db() as c:
        c.autocommit = True
        if not c.execute("select pg_try_advisory_lock(7352) as ok").fetchone()["ok"]:
            return
        run = c.execute(
            "select * from runs where finished is null order by id desc limit 1"
        ).fetchone()
        if not run:
            run = c.execute("""insert into runs(since_ts,watermark)
            select coalesce(max(watermark)-interval '10 minutes','1970-01-01'),max(watermark)
            from runs returning *""").fetchone()
        try:
            while True:
                page = client.get(
                    "/tickets",
                    updated_since=run["since_ts"].isoformat(),
                    cursor=run["cursor"] or 0,
                ).json()
                cursor = page["next_cursor"]
                with c.transaction():
                    counts = [land(c, row, client) for row in page["items"]]
                    high = max((d for _, _, d in counts if d), default=None)
                    c.execute(
                        """update runs set cursor=%s,landed=landed+%s,changed=changed+%s,
                    rejected=rejected+%s,watermark=greatest(watermark,%s),failure=null,
                    finished=case when %s::text is null then now() end where id=%s""",
                        (
                            cursor,
                            len(counts),
                            sum(x for x, _, _ in counts),
                            sum(x for _, x, _ in counts),
                            high,
                            cursor,
                            run["id"],
                        ),
                    )
                run["cursor"] = cursor
                if cursor is None:
                    return
        except Exception as e:
            reason = type(e).__name__
            c.execute("update runs set failure=%s where id=%s", (reason, run["id"]))
            c.execute(
                "insert into dead_letters(source,reason) values('sync',%s)", (reason,)
            )
            raise
        finally:
            client.http.close()


if __name__ == "__main__":
    migrate()
    if "csv" in sys.argv or "replay" in sys.argv:
        client = Client()
        with db() as c:
            rows = (
                csv.DictReader(io.StringIO(client.get("/tickets.csv").text))
                if "csv" in sys.argv
                else [
                    x["payload"]
                    for x in c.execute("select payload from raw_events order by id")
                ]
            )
            for row in rows:
                land(c, row, client)
    else:
        sync()
