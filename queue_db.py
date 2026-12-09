"""Transactional offers for vacant appointment slots."""
import sqlite3
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS slots(
    id TEXT PRIMARY KEY, kind TEXT NOT NULL, starts INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS requests(
    id TEXT PRIMARY KEY, kind TEXT NOT NULL, earliest INTEGER NOT NULL,
    latest INTEGER NOT NULL, arrived INTEGER NOT NULL, CHECK(earliest <= latest)
);
CREATE TABLE IF NOT EXISTS offers(
    id INTEGER PRIMARY KEY, slot TEXT NOT NULL REFERENCES slots(id),
    request TEXT NOT NULL REFERENCES requests(id), deadline INTEGER NOT NULL,
    state TEXT NOT NULL CHECK(state IN ('Offered','Expired','Booked','Declined')),
    UNIQUE(slot, request)
);
CREATE UNIQUE INDEX IF NOT EXISTS slot_active ON offers(slot) WHERE state IN ('Offered','Booked');
CREATE UNIQUE INDEX IF NOT EXISTS request_active ON offers(request) WHERE state IN ('Offered','Booked');
"""


def connect(path):
    db = sqlite3.connect(path, isolation_level=None, timeout=10)
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA busy_timeout=10000")
    db.executescript(SCHEMA)
    return db


@contextmanager
def write(db):
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
        db.execute("COMMIT")
    except BaseException:
        db.execute("ROLLBACK")
        raise


def expire(db, now):
    db.execute("UPDATE offers SET state='Expired' WHERE state='Offered' AND deadline<=?", (now,))


def offer(db, slot, now, ttl):
    if not 1 <= ttl <= 120:
        raise ValueError("Offer window must be 1–120 minutes.")
    with write(db):
        expire(db, now)
        existing = db.execute("SELECT id, request, deadline FROM offers WHERE slot=? AND state IN ('Offered','Booked')", (slot,)).fetchone()
        if existing:
            return existing
        candidate = db.execute("""
            SELECT requests.id, slots.starts FROM slots JOIN requests ON slots.kind=requests.kind
            WHERE slots.id=? AND slots.starts>? AND slots.starts BETWEEN requests.earliest AND requests.latest
              AND requests.arrived<=?
              AND NOT EXISTS (SELECT 1 FROM offers WHERE request=requests.id AND
                              (state IN ('Offered','Booked') OR slot=slots.id))
            ORDER BY requests.arrived, requests.id LIMIT 1
        """, (slot, now, now)).fetchone()
        if candidate is None:
            return None
        request, starts = candidate
        deadline = min(now+ttl, starts)
        cursor = db.execute("INSERT INTO offers(slot,request,deadline,state) VALUES (?,?,?,'Offered')", (slot,request,deadline))
        return cursor.lastrowid, request, deadline


def reply(db, offer_id, request, now, accept):
    with write(db):
        expire(db, now)
        record = db.execute("SELECT state FROM offers WHERE id=? AND request=?", (offer_id,request)).fetchone()
        if record is None:
            return "Unknown offer"
        state, = record
        if state == "Offered":
            state = "Booked" if accept else "Declined"
            db.execute("UPDATE offers SET state=? WHERE id=?", (state,offer_id))
        return state
