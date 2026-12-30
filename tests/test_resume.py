import os
import uuid
from unittest.mock import Mock

import pytest
from psycopg import sql

from api import ingest


@pytest.mark.skipif(not os.getenv("DATABASE_URL"), reason="Postgres required")
def test_resume_at_forty_percent(monkeypatch):
    schema = sql.Identifier("checkpoint_" + uuid.uuid4().hex)
    connect = ingest.db

    def scoped():
        conn = connect()
        conn.execute(sql.SQL("set search_path to {}").format(schema))
        conn.commit()
        return conn

    seen = []

    def page(self, path, **params):
        cursor = int(params["cursor"])
        seen.append(cursor)
        if seen == [0, 1, 2]:
            raise TimeoutError()
        row = dict(
            ticketId=str(cursor),
            createdOn="2026-01-01",
            fromAddr="user@example.test",
            subj="Test",
            bodyText="Shipping",
        )
        self.accounts["example.test"] = None
        response = Mock()
        response.json.return_value = dict(
            items=[row], next_cursor=str(cursor + 1) if cursor < 4 else None
        )
        return response

    with connect() as c:
        c.execute(sql.SQL("create schema {}").format(schema))
    try:
        monkeypatch.setattr(ingest, "db", scoped)
        monkeypatch.setattr(ingest.Client, "get", page)
        ingest.migrate()
        with pytest.raises(TimeoutError):
            ingest.sync()
        ingest.sync()
        assert seen == [0, 1, 2, 2, 3, 4]
        with scoped() as c:
            assert c.execute(
                "select landed,changed from runs where finished is not null"
            ).fetchall() == [dict(landed=5, changed=5)]
    finally:
        with connect() as c:
            c.execute(sql.SQL("drop schema {} cascade").format(schema))
