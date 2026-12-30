import json
import logging
import os
from pathlib import Path

import httpx
import pytest

from api import triage as tr
from api.ingest import Client, Ticket, db, land, migrate
from api.main import Safe
from scripts.erasure import purge

cases = json.loads(Path("eval/cases.v1.json").read_text())
ticket = cases[0]["ticket"]


def test_config():
    assert tr.load("harbour-freight").teams["Delivery"] == "Dispatch"


def test_guardrails(monkeypatch):
    calls = []

    def fail(*a, **kw):
        calls.append(kw)
        raise TimeoutError()

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setattr(httpx, "post", fail)
    assert (
        tr.suggest(dict(ticket, prio="P1"), tr.ModelTriager())["source"] == "override"
    )
    assert not calls
    s = tr.suggest(ticket, tr.ModelTriager())
    assert s["source"] == "fallback" and s["escalate"]
    assert tr.suggest(cases[19]["ticket"])["escalate"]


def test_cache_boundary(monkeypatch):
    bodies = []

    def post(url, **kwargs):
        bodies.append(kwargs["json"])
        output = tr.RulesTriager().predict(ticket)[0]
        return httpx.Response(
            200,
            request=httpx.Request("POST", url),
            json={
                "content": [{"text": output.model_dump_json()}],
                "usage": {
                    "cache_read_input_tokens": 1500,
                    "input_tokens": 40,
                    "output_tokens": 80,
                },
            },
        )

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setattr(httpx, "post", post)
    for case in cases[:2]:
        out = tr.suggest(case["ticket"], tr.ModelTriager())
        assert out["source"] == "claude" and out["usd"] == pytest.approx(0.00177)
    a, b = bodies
    assert a["system"] == b["system"] and a["messages"] != b["messages"]
    assert a["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert a["output_config"]["format"]["type"] == "json_schema"
    assert ticket["fromAddr"] not in json.dumps(a)


def test_redaction():
    record = logging.LogRecord(
        "test", 20, "", 0, "failed %s", ("test@example.org",), None
    )
    assert "test@example.org" not in Safe().format(record)


@pytest.mark.skipif(
    os.getenv("LIVE_CACHE_TEST") != "1", reason="Opt-in paid Anthropic requests"
)
def test_provider_cache():
    model = tr.ModelTriager()
    model.predict(ticket)
    model.predict(cases[1]["ticket"])
    assert model.cache_read > 0


def test_retry(monkeypatch):
    waits = []
    responses = iter(
        [
            httpx.Response(429, headers={"Retry-After": "2"}),
            httpx.Response(503),
            httpx.Response(404),
        ]
    )
    monkeypatch.setattr("api.ingest.time.sleep", waits.append)
    client = Client()
    client.http = httpx.Client(
        base_url="http://local",
        transport=httpx.MockTransport(lambda req: next(responses)),
    )
    assert client.get("/accounts/example.org") is None
    assert max(waits) >= 2


@pytest.mark.parametrize(
    "date", ["2026-01-01 00:00:00", "01/01/2026 00:00", "2026-01-01T00:00:00Z"]
)
def test_formats(date):
    assert Ticket(**dict(ticket, createdOn=date)).createdOn.tzinfo


@pytest.mark.skipif(not os.getenv("DATABASE_URL"), reason="Postgres required")
def test_store():
    migrate()
    client = Client()
    client.accounts["integration.test"] = None
    email = "integration@integration.test"
    row = dict(ticket, fromAddr=email, ticketId="TEST-INTEGRATION")
    with db() as c:
        assert land(c, row, client)[0] == 1
        assert land(c, row, client)[0] == 0
        assert land(c, dict(row, createdOn="2025-12-01"), client)[0] == 0
        assert land(c, dict(row, createdOn="bad"), client)[1] == 1
    assert purge(email=email)["tables"]["tickets"]["matched"] == 1
    assert purge(email=email, apply=True)["tables"]["raw_events"]["remaining"] == 0
