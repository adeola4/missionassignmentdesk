#!/usr/bin/env python3
"""
post_deploy_hook — auto-run after mission-scroll-generator signs/deploys a mission.

Usage:
  python3 mission_hook.py "<mission_title>" "<doc_id>" "<metadata_text>" [db_path]

Reads mission metadata, syncs active missions to tracker for each assigned staff
member, and prints JSON result to stdout for the agent to consume.

Part of mission-scroll-generator post-deploy automation chain.
"""
from __future__ import annotations

import json
import os
import sys
from typing import Any

# Ensure skill-local imports work when run standalone
_HOME = os.path.expanduser("~")
_SKILL_DIR = os.path.join(_HOME, ".hermes", "skills", "daily-status-tracker")
_GENESIS_SKILL_DIR = os.path.join(_HOME, ".hermes", "genesis", "skills", "daily-status-tracker")
for _d in [_SKILL_DIR, _GENESIS_SKILL_DIR, os.path.join(_HOME, ".hermes", "genesis", "gateway")]:
    if _d not in sys.path:
        sys.path.insert(0, _d)

try:
    from daily_status_tracker.mission_tracker_sync import post_deploy_hook  # type: ignore[import]
except ImportError:
    from mission_tracker_sync import post_deploy_hook  # type: ignore[import]


def main(argv: list[str] | None = None) -> int:
    argv = argv or sys.argv[1:]
    if len(argv) < 3:
        print(json.dumps({
            "ok": False,
            "error": "usage: python3 mission_hook.py <mission_title> <doc_id> <metadata_text> [db_path]",
        }))
        return 1
    mission_title = argv[0]
    doc_id = argv[1]
    metadata_text = argv[2]
    db_path = argv[3] if len(argv) > 3 else os.path.expanduser("~/.hermes/genesis/tracker.db")
    try:
        result = post_deploy_hook(mission_title, doc_id, metadata_text, db_path=db_path)
        print(json.dumps({"ok": True, "data": result}, ensure_ascii=True))
        return 0
    except Exception as e:
        print(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=True))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
