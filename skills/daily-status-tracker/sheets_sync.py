"""
sheets_sync — append daily tracker rows to Google Sheets.
Zero-cost path: uses existing google_token.json with current scopes.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

# Matches the tracker skill's DB schema
# Columns: Timestamp | Staff ID | Staff Name | Date | Check-in Count | Current Task |
#          Mission ID | Mission Title | Mission Status | Pct Complete | Blockers |
#          Hours Office | Hours Value | Notes | Edit Type

TRACKER_SHEET_ID = "1_EOInYcdb4KiuoYseWpmeqd5k555eExxmmLZNWIjveE"
TRACKER_SHEET_TAB = "Daily Tracker"
TOKEN_PATH = os.path.expanduser("~/.hermes/google_token.json")


def _load_creds() -> Credentials:
    with open(TOKEN_PATH) as f:
        tok = json.load(f)
    creds = Credentials(
        token=tok["token"],
        refresh_token=tok["refresh_token"],
        token_uri=tok["token_uri"],
        client_id=tok["client_id"],
        client_secret=tok["client_secret"],
    )
    if creds.expired and creds.refresh_token:
        from google.auth.transport.requests import Request
        creds.refresh(Request())
    return creds


def append_tracker_row(
    staff_id: str,
    staff_name: str = "",
    current_task: str = "",
    mission_id: str = "",
    mission_title: str = "",
    mission_status: str = "",
    pct_complete: int = 0,
    blockers: str = "",
    hours_office: float = 0,
    hours_value: float = 0,
    notes: str = "",
    edit_type: str = "checkin",
    checkin_count: int = 1,
) -> dict[str, Any]:
    creds = _load_creds()
    sheets = build("sheets", "v4", credentials=creds)

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    row = [[
        now,
        staff_id,
        staff_name,
        today,
        checkin_count,
        current_task,
        mission_id,
        mission_title,
        mission_status,
        pct_complete,
        blockers,
        hours_office,
        hours_value,
        notes,
        edit_type,
    ]]

    result = sheets.spreadsheets().values().append(
        spreadsheetId=TRACKER_SHEET_ID,
        range=f"'{TRACKER_SHEET_TAB}'!A1",
        valueInputOption="USER_ENTERED",
        body={"values": row},
    ).execute()

    return {
        "status": "ok",
        "updated_rows": result.get("updates", {}).get("updatedRows", 0),
        "sheet_id": TRACKER_SHEET_ID,
        "url": f"https://docs.google.com/spreadsheets/d/{TRACKER_SHEET_ID}/edit",
    }


def append_mission_done(staff_id: str, mission_id: str, mission_title: str = "", staff_name: str = "") -> dict[str, Any]:
    return append_tracker_row(
        staff_id=staff_id,
        staff_name=staff_name,
        mission_id=mission_id,
        mission_title=mission_title,
        mission_status="completed",
        pct_complete=100,
        edit_type="mission_done",
    )


def append_mission_block(staff_id: str, mission_id: str, reason: str, staff_name: str = "") -> dict[str, Any]:
    return append_tracker_row(
        staff_id=staff_id,
        staff_name=staff_name,
        mission_id=mission_id,
        blockers=reason,
        edit_type="mission_block",
    )
