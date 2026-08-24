"""
mission_tracker_sync — post-deploy automation hooks.

Wired into mission-scroll-generator skill. After a mission is deployed to 02_ACTIVE/,
this module fires automatically:
1. Extract assigned staff from mission metadata
2. Write missions into each staff member's daily_tracker.active_missions_json
3. Prepare EOD report defaults from tracker state

Zero-LLM. Deterministic. Runs in-process.
"""
from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from typing import Any

try:
    from daily_status_tracker import upsert_checkin, get_today  # type: ignore[import]
except ImportError:
    from tracker import upsert_checkin, get_today  # type: ignore[import]

try:
    from pathlib import Path
    DEFAULT_DB_PATH = str(Path.home() / ".hermes" / "genesis" / "tracker.db")
except Exception:
    DEFAULT_DB_PATH = os.path.expanduser("~/.hermes/genesis/tracker.db")


def _safe(s: str) -> str:
    return s.replace("'", "`").replace("\n", " ")


def parse_staff_from_metadata(metadata_text: str) -> list[str]:
    """Extract staff names/IDs from a mission doc's METADATA block."""
    staff_line = ""
    for line in metadata_text.splitlines():
        if "**Staff:**" in line:
            staff_line = line.split("**Staff:**", 1)[1].strip()
            break
    if not staff_line:
        return []
    names = []
    for chunk in staff_line.split(","):
        chunk = chunk.strip().strip("@").strip()
        if chunk:
            names.append(chunk.strip())
    return names

def extract_mission_id(title: str, doc_id: str) -> str:
    """Derive a short mission ID from title + doc suffix."""
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    suffix = doc_id[-6:] if doc_id else "000000"
    return f"m-{slug[:20]}-{suffix}"


def sync_mission_to_tracker(
    mission_id: str,
    mission_title: str,
    staff_names: list[str],
    db_path: str = DEFAULT_DB_PATH,
) -> list[dict[str, Any]]:
    """For each assigned staff member, upsert tracker row and append the mission."""
    results = []
    for name in staff_names:
        staff_id = _resolve_staff_id(name)
        if not staff_id:
            continue
        row = get_today(staff_id, db_path=db_path)
        missions = []
        if row:
            try:
                missions = json.loads(row.get("active_missions_json") or "[]")
            except Exception:
                missions = []
        if not any(m.get("mission_id") == mission_id for m in missions):
            missions.append({
                "mission_id": mission_id,
                "title": mission_title,
                "status": "not_started",
                "pct_complete": 0,
            })
        updated = upsert_checkin(
            staff_id,
            active_missions=missions,
            notes=f"synced mission {mission_id}",
            db_path=db_path,
        )
        results.append(updated)
    return results


def _resolve_staff_id(name: str) -> str | None:
    """Map a staff display name to staff_id."""
    try:
        import sys
        sys.path.insert(0, os.path.expanduser("~/.hermes/genesis/gateway"))
        from staff_reporting.schema import get_staff  # type: ignore[import]
        row = get_staff(name)
        if row:
            return str(row.get("staff_id", name))
    except Exception:
        pass
    return name


def build_daily_report_defaults(staff_id: str, db_path: str = DEFAULT_DB_PATH) -> dict[str, Any]:
    """Build default field values for the EOD daily report from tracker state."""
    row = get_today(staff_id, db_path=db_path)
    if not row:
        return {
            "missions_required": 0,
            "missions_completed": 0,
            "hours_office": 0,
            "hours_value": 0,
            "ooo_ahead": "none",
        }
    try:
        missions = json.loads(row.get("active_missions_json") or "[]")
    except Exception:
        missions = []
    completed = sum(1 for m in missions if m.get("status") == "completed")
    total = len(missions)
    return {
        "missions_required": total,
        "missions_completed": completed,
        "hours_office": float(row.get("hours_office", 0)),
        "hours_value": float(row.get("hours_value", 0)),
        "ooo_ahead": _get_ooo_ahead(staff_id),
    }


def _get_ooo_ahead(staff_id: str) -> str:
    """Return upcoming OOO window or 'none'."""
    try:
        import sys
        sys.path.insert(0, os.path.expanduser("~/.hermes/genesis/gateway"))
        from staff_reporting.schema import active_ooo  # type: ignore[import]
        ooo = active_ooo(staff_id)
        if ooo:
            return f"{ooo['start_date']} {ooo['end_date']} {ooo.get('reason','')}".strip()
    except Exception:
        pass
    return "none"


def post_deploy_hook(
    mission_title: str,
    doc_id: str,
    metadata_text: str,
    db_path: str = DEFAULT_DB_PATH,
) -> dict[str, Any]:
    """Full post-deploy automation."""
    mission_id = extract_mission_id(mission_title, doc_id)
    staff_names = parse_staff_from_metadata(metadata_text)
    tracker_rows = sync_mission_to_tracker(mission_id, mission_title, staff_names, db_path=db_path)
    return {
        "mission_id": mission_id,
        "assigned_staff": staff_names,
        "tracker_synced": len(tracker_rows),
        "next_step": "Staff update via /tracker; EOD report auto-reads tracker fields 5-8.",
    }


if __name__ == "__main__":
    print(json.dumps({
        "ok": True,
        "message": "Loaded. Use post_deploy_hook() after mission deploy.",
    }))
