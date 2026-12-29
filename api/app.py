"""Tiny help desk ticket API: Flask + MySQL.

GET  /api/health         is the app up and can it reach the database?
GET  /api/tickets        list tickets, newest first
POST /api/tickets        {"title": "...", "requester": "...", "priority": "P3"}
PATCH /api/tickets/<id>  {"status": "resolved"}
"""
import os
import time

import pymysql
from flask import Flask, jsonify, request

PRIORITIES = {"P1", "P2", "P3", "P4"}
STATUSES = {"open", "in_progress", "resolved", "closed"}

app = Flask(__name__)


def get_db():
    return pymysql.connect(
        host=os.environ.get("DB_HOST", "db"),
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ.get("DB_NAME", "helpdesk"),
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=3,
        autocommit=True,
    )


def wait_for_db(retries=20, delay=2):
    """MySQL takes a few seconds on first start. Compose healthchecks cover most
    of it, this covers the rest."""
    for attempt in range(1, retries + 1):
        try:
            get_db().close()
            return True
        except Exception as err:  # MySQLError while starting, or an auth/plugin problem
            print(f"DB not ready ({attempt}/{retries}): {err}")
            time.sleep(delay)
    return False


def clean(text, limit):
    return (text or "").strip()[:limit]


@app.get("/api/health")
def health():
    try:
        conn = get_db()
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
        conn.close()
        return jsonify(status="ok", database="ok")
    except pymysql.MySQLError:
        return jsonify(status="degraded", database="unreachable"), 503


@app.get("/api/tickets")
def list_tickets():
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute(
            "SELECT id, title, requester, priority, status, created_at "
            "FROM tickets ORDER BY id DESC LIMIT 100"
        )
        rows = cur.fetchall()
    conn.close()
    for row in rows:
        row["created_at"] = row["created_at"].isoformat(sep=" ")
    return jsonify(rows)


@app.post("/api/tickets")
def create_ticket():
    data = request.get_json(silent=True) or {}
    title = clean(data.get("title"), 200)
    requester = clean(data.get("requester"), 100)
    priority = (data.get("priority") or "P3").upper()

    if not title or not requester:
        return jsonify(error="title and requester are required"), 400
    if priority not in PRIORITIES:
        return jsonify(error=f"priority must be one of {sorted(PRIORITIES)}"), 400

    conn = get_db()
    with conn.cursor() as cur:
        # parameters, never string formatting, so input can't change the SQL
        cur.execute(
            "INSERT INTO tickets (title, requester, priority) VALUES (%s, %s, %s)",
            (title, requester, priority),
        )
        new_id = cur.lastrowid
    conn.close()
    return jsonify(id=new_id, title=title, requester=requester,
                   priority=priority, status="open"), 201


@app.patch("/api/tickets/<int:ticket_id>")
def update_ticket(ticket_id):
    status = ((request.get_json(silent=True) or {}).get("status") or "").lower()
    if status not in STATUSES:
        return jsonify(error=f"status must be one of {sorted(STATUSES)}"), 400

    conn = get_db()
    with conn.cursor() as cur:
        changed = cur.execute("UPDATE tickets SET status = %s WHERE id = %s", (status, ticket_id))
    conn.close()
    if not changed:
        return jsonify(error="ticket not found or already in that status"), 404
    return jsonify(id=ticket_id, status=status)


if __name__ == "__main__":
    wait_for_db()
    app.run(host="0.0.0.0", port=5000)
