"""Tests for the database / data-access layer (Hamiz's module)."""
import os
import sqlite3
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import init_db, models  # noqa: E402


@pytest.fixture()
def conn(tmp_path):
    db_path = tmp_path / "test.sqlite3"
    init_db(str(db_path))
    connection = sqlite3.connect(str(db_path))
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON;")
    yield connection
    connection.close()


def test_add_company_is_idempotent(conn):
    first = models.add_company(conn, "Acme", "https://acme.test/pricing")
    second = models.add_company(conn, "Acme Renamed", "https://acme.test/pricing")
    assert first == second
    assert len(models.list_companies(conn)) == 1


def test_snapshot_hash_and_word_count(conn):
    cid = models.add_company(conn, "Acme", "https://acme.test/pricing")
    sid = models.add_snapshot(conn, cid, "one two three", source="live", source_url="x")
    snap = models.latest_snapshot(conn, cid)
    assert snap["id"] == sid
    assert snap["word_count"] == 3
    assert len(snap["content_hash"]) == 64  # sha256 hex digest


def test_previous_snapshot_lookup(conn):
    cid = models.add_company(conn, "Acme", "https://acme.test/pricing")
    first = models.add_snapshot(conn, cid, "v1", source_url="x")
    second = models.add_snapshot(conn, cid, "v2", source_url="x")
    prev = models.latest_snapshot(conn, cid, before_id=second)
    assert prev["id"] == first


def test_changes_join_company_name(conn):
    cid = models.add_company(conn, "Acme", "https://acme.test/pricing")
    sid = models.add_snapshot(conn, cid, "v1", source_url="x")
    models.add_change(conn, cid, sid, summary="changed", has_changes=True, severity="major")
    rows = models.list_changes(conn)
    assert rows[0]["company_name"] == "Acme"
    assert rows[0]["severity"] == "major"


def test_dashboard_stats(conn):
    cid = models.add_company(conn, "Acme", "https://acme.test/pricing")
    sid = models.add_snapshot(conn, cid, "v1", source_url="x")
    models.add_change(conn, cid, sid, summary="c", has_changes=True)
    stats = models.dashboard_stats(conn)
    assert stats["companies"] == 1
    assert stats["snapshots"] == 1
    assert stats["changes"] == 1


def test_cascade_delete_removes_snapshots(conn):
    cid = models.add_company(conn, "Acme", "https://acme.test/pricing")
    models.add_snapshot(conn, cid, "v1", source_url="x")
    conn.execute("DELETE FROM companies WHERE id = ?", (cid,))
    conn.commit()
    assert models.latest_snapshot(conn, cid) is None
