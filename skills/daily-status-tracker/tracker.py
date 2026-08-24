"""
daily_status_tracker — SQLite schema + helpers.
Dual-runtime: Hermes + 00 Genesis.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_DB_PATH = str(Path.home() / ".hermes" / "genesis" / "tracker.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS daily_tracker (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  staff_id TEXT NOT NULL,
  date TEXT NOT NULL,               -- YYYY-MM-DD in staff tz
  checkin_count INTEGER DEFAULT 0,
  last_checkin TEXT,                -- ISO timestamp
  current_task TEXT DEFAULT '',
  active_missions_json TEXT DEFAULT '[]',
  blockers TEXT DEFAULT '',
  hours_office REAL DEFAULT 0,
  hours_value REAL DEFAULT 0,
  notes TEXT DEFAULT '',
  UNIQUE(staff_id, date)
);
CREATE INDEX IF NOT EXISTS idx_tracker_staff_date ON daily_tracker(staff_id, date);
"""


def _conn(db_path: str) -> sqlite3.Connection:
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


def init_db(db_path: str = DEFAULT_DB_PATH) -> None:
    _conn(db_path).close()


def get_today(staff_id: str, db_path: str = DEFAULT_DB_PATH) -> dict[str, Any] | None:
    con = _conn(db_path)
    try:
        row = con.execute(
            "SELECT * FROM daily_tracker WHERE staff_id=? AND date=?",
            (staff_id, datetime.now(timezone.utc).strftime("%Y-%m-%d")),
        ).fetchone()
        return dict(row) if row else None
    finally:
        con.close()


def upsert_checkin(
    staff_id: str,
    current_task: str = "",
    active_missions: list[dict[str, Any]] | None = None,
    blockers: str = "",
    hours_office: float = 0,
    hours_value: float = 0,
    notes: str = "",
    db_path: str = DEFAULT_DB_PATH,
) -> dict[str, Any]:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    now = datetime.now(timezone.utc).isoformat()
    con = _conn(db_path)
    try:
        row = con.execute(
            "SELECT * FROM daily_tracker WHERE staff_id=? AND date=?",
            (staff_id, today),
        ).fetchone()
        if row:
            current = dict(row)
            current["checkin_count"] = int(current.get("checkin_count", 0)) + 1
            current["last_checkin"] = now
            if current_task:
                current["current_task"] = current_task
            if active_missions is not None:
                current["active_missions_json"] = __import__("json").dumps(active_missions)
            if blockers:
                current["blockers"] = blockers
            current["hours_office"] = float(current.get("hours_office", 0)) + float(hours_office)
            current["hours_value"] = float(current.get("hours_value", 0)) + float(hours_value)
            if notes:
                current["notes"] = notes
            con.execute(
                """UPDATE daily_tracker
                   SET checkin_count=?, last_checkin=?, current_task=?,
                       active_missions_json=?, blockers=?, hours_office=?,
                       hours_value=?, notes=?
                   WHERE id=?""",
                (
                    current["checkin_count"],
                    current["last_checkin"],
                    current["current_task"],
                    current["active_missions_json"],
                    current["blockers"],
                    current["hours_office"],
                    current["hours_value"],
                    current["notes"],
                    current["id"],
                ),
            )
        else:
            checkin_count = 1
            active_json = __import__("json").dumps(active_missions or [])
            cur = con.execute(
                """INSERT INTO daily_tracker
                   (staff_id, date, checkin_count, last_checkin, current_task,
                    active_missions_json, blockers, hours_office, hours_value, notes)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    staff_id,
                    today,
                    checkin_count,
                    now,
                    current_task,
                    active_json,
                    blockers,
                    float(hours_office),
                    float(hours_value),
                    notes,
                ),
            )
            current = {
                "id": cur.lastrowid,
                "staff_id": staff_id,
                "date": today,
                "checkin_count": checkin_count,
                "last_checkin": now,
                "current_task": current_task,
                "active_missions_json": active_json,
                "blockers": blockers,
                "hours_office": float(hours_office),
                "hours_value": float(hours_value),
                "notes": notes,
            }
        con.commit()
        return current
    finally:
        con.close()


def mission_done(
    staff_id: str, mission_id: str, db_path: str = DEFAULT_DB_PATH
) -> dict[str, Any] | None:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    con = _conn(db_path)
    try:
        row = con.execute(
            "SELECT * FROM daily_tracker WHERE staff_id=? AND date=?",
            (staff_id, today),
        ).fetchone()
        if not row:
            return None
        current = dict(row)
        missions = __import__("json").loads(current.get("active_missions_json") or "[]")
        changed = False
        for m in missions:
            if m.get("mission_id") == mission_id:
                m["status"] = "completed"
                m["pct_complete"] = 100
                changed = True
        if changed:
            current["active_missions_json"] = __import__("json").dumps(missions)
            con.execute(
                "UPDATE daily_tracker SET active_missions_json=? WHERE id=?",
                (current["active_missions_json"], current["id"]),
            )
            con.commit()
        return current
    finally:
        con.close()


def mission_block(
    staff_id: str, mission_id: str, reason: str, db_path: str = DEFAULT_DB_PATH
) -> dict[str, Any] | None:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    con = _conn(db_path)
    try:
        row = con.execute(
            "SELECT * FROM daily_tracker WHERE staff_id=? AND date=?",
            (staff_id, today),
        ).fetchone()
        if not row:
            return None
        current = dict(row)
        missions = __import__("json").loads(current.get("active_missions_json") or "[]")
        changed = False
        for m in missions:
            if m.get("mission_id") == mission_id:
                m["status"] = "blocked"
                m["block_reason"] = reason
                m["pct_complete"] = int(m.get("pct_complete", 0) or 0)
                changed = True
        if changed:
            current["active_missions_json"] = __import__("json").dumps(missions)
            con.execute(
                "UPDATE daily_tracker SET active_missions_json=? WHERE id=?",
                (current["active_missions_json"], current["id"]),
            )
            con.commit()
        return current
    finally:
        con.close()


def rollup_for_scope(
    viewer_id: str,
    is_admin: bool = False,
    db_path: str = DEFAULT_DB_PATH,
) -> dict[str, Any]:
    con = _conn(db_path)
    try:
        if is_admin:
            rows = con.execute(
                "SELECT * FROM daily_tracker WHERE date=?",
                (datetime.now(timezone.utc).strftime("%Y-%m-%d"),),
            ).fetchall()
        else:
            rows = con.execute(
                "SELECT * FROM daily_tracker WHERE staff_id=? AND date=?",
                (viewer_id, datetime.now(timezone.utc).strftime("%Y-%m-%d")),
            ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            try:
                missions = __import__("json").loads(d.get("active_missions_json") or "[]")
            except Exception:
                missions = []
            total = len(missions)
            completed = sum(1 for m in missions if m.get("status") == "completed")
            blocked = sum(1 for m in missions if m.get("status") == "blocked")
            d["mission_total"] = total
            d["mission_completed"] = completed
            d["mission_blocked"] = blocked
            d["pct_complete"] = round((completed / total) * 100, 1) if total else 0
            out.append(d)
        return {
            "date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            "count": len(out),
            "items": out,
        }
    finally:
        con.close()


def staff_history(staff_id: str, db_path: str = DEFAULT_DB_PATH) -> list[dict[str, Any]]:
    con = _conn(db_path)
    try:
        rows = con.execute(
            "SELECT date, checkin_count, current_task, blockers, hours_office, hours_value "
            "FROM daily_tracker WHERE staff_id=? ORDER BY date DESC LIMIT 30",
            (staff_id,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        con.close()
