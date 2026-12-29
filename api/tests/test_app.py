"""Tests with a fake database connection, so they run without MySQL or Docker."""
import os
import sys
import datetime

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("DB_USER", "test")
os.environ.setdefault("DB_PASSWORD", "test")

import app as api  # noqa: E402


class FakeCursor:
    def __init__(self, db):
        self.db = db
        self.lastrowid = None

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def execute(self, sql, params=()):
        self.db.queries.append((sql, params))
        if sql.startswith("INSERT"):
            self.db.rows.append({"id": len(self.db.rows) + 1, "title": params[0],
                                 "requester": params[1], "priority": params[2],
                                 "status": "open",
                                 "created_at": datetime.datetime(2026, 12, 29, 9, 0)})
            self.lastrowid = len(self.db.rows)
            return 1
        if sql.startswith("UPDATE"):
            for row in self.db.rows:
                if row["id"] == params[1] and row["status"] != params[0]:
                    row["status"] = params[0]
                    return 1
            return 0
        return 1

    def fetchall(self):
        return [dict(r) for r in reversed(self.db.rows)]


class FakeDB:
    def __init__(self):
        self.rows, self.queries = [], []

    def cursor(self):
        return FakeCursor(self)

    def close(self):
        pass


@pytest.fixture
def client(monkeypatch):
    db = FakeDB()
    monkeypatch.setattr(api, "get_db", lambda: db)
    api.app.testing = True
    return api.app.test_client(), db


def test_health(client):
    c, _ = client
    assert c.get("/api/health").get_json() == {"status": "ok", "database": "ok"}


def test_create_and_list(client):
    c, _ = client
    res = c.post("/api/tickets", json={"title": "Outlook keeps asking for password",
                                       "requester": "Ali", "priority": "p2"})
    assert res.status_code == 201
    assert res.get_json()["priority"] == "P2"
    tickets = c.get("/api/tickets").get_json()
    assert tickets[0]["title"] == "Outlook keeps asking for password"


def test_validation(client):
    c, _ = client
    assert c.post("/api/tickets", json={"title": "x"}).status_code == 400
    assert c.post("/api/tickets", json={"title": "x", "requester": "y",
                                        "priority": "P9"}).status_code == 400


def test_sql_uses_parameters(client):
    c, db = client
    c.post("/api/tickets", json={"title": "x'); DROP TABLE tickets;--", "requester": "y"})
    sql, params = db.queries[-1]
    assert "DROP" not in sql and "DROP" in params[0]


def test_update_status(client):
    c, _ = client
    c.post("/api/tickets", json={"title": "Printer jam", "requester": "Sara"})
    assert c.patch("/api/tickets/1", json={"status": "resolved"}).status_code == 200
    assert c.patch("/api/tickets/1", json={"status": "bogus"}).status_code == 400
    assert c.patch("/api/tickets/99", json={"status": "closed"}).status_code == 404
