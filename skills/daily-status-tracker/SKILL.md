---
name: daily-status-tracker
description: "Mid-day status tracker for TAN staff. Log current task state, active missions, blockers, and hours. Staff use /tracker to see what they are doing and log checkins. 00 Genesis uses tracker data to rotate missions and compute completion rates. Integrates with genesis-staff-reporting and mission-scroll-generator. Permission layer: Admin -> Division Leader -> Staff. Single consolidated command surface. No new one-off staff commands."
version: 1.0.0
author: TAN / Genesis
tags: [mission, tracker, status, daily, ops, genesis, staff]
---

# Daily Status Tracker

Mid-day operational visibility for TAN staff. Lets staff log current progress against assigned missions without waiting for end-of-day reporting. Lets 00 Genesis rotate priorities based on real-time state.

## Relationship to Other Systems

- **Mission Generator** (`mission-scroll-generator`): creates missions -> stored as active missions in tracker
- **Daily Reports** (`genesis-staff-reporting`): references tracker data at EOD -> missions_completed >= 50% rule
- **This Tracker**: mid-day check-ins, active mission state, `/tracker` quick view

## Data Model

**SQLite table: `daily_tracker`**

```sql
CREATE TABLE IF NOT EXISTS daily_tracker (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  staff_id TEXT NOT NULL,
  date TEXT NOT NULL,               -- YYYY-MM-DD in staff tz
  checkin_count INTEGER DEFAULT 0,  -- how many times today
  last_checkin TEXT,                -- ISO timestamp
  current_task TEXT DEFAULT '',      -- what they're working on now
  active_missions_json TEXT DEFAULT '[]',  -- [{mission_id, title, status, pct_complete}]
  blockers TEXT DEFAULT '',
  hours_office REAL DEFAULT 0,       -- cumulative deep-work hours today
  hours_value REAL DEFAULT 0,        -- cumulative reachable hours today
  notes TEXT DEFAULT '',
  UNIQUE(staff_id, date)
);
```

**Status transitions for a mission entry:**
- `not_started` -> `in_progress` -> `completed` -> `archived`
- Staff can also mark `blocked` with reason

**Derived metrics (computed, not stored):**
- `pct_complete` = completed_missions / active_missions * 100
- `mission_velocity` = completed_missions / hours_worked
- `focus_time_remaining` = office_hours_remaining before end of workday

## Command Surface

**Staff (consolidated — NO new one-off commands):**
- `/tracker` — view missions, hours, blockers
- `/tracker checkin` — mid-day check-in
- `/tracker done <mission_id>` — mark complete
- `/tracker block <mission_id> <reason>` — mark blocked

**Admin/Lead:**
- `/tracker_rollup` — scoped mission completion rollup
- `/tracker_staff <id>` — one staff member's tracker history

## Permission Layer (3 Tiers)

- **Admin**: all tracker data
- **Division Leader**: scoped subtree only
- **Staff**: self only
Enforced in `tracker_cli.py` via `schema.can_view()` / `schema.scoped_staff()` from the Genesis staff-reporting runtime.

## Check-in Flow

1. Staff sends `/tracker checkin`
2. Bot returns fixed prompt requesting current task, active mission IDs + statuses, blockers, hours office/value
3. Staff replies in chat
4. System parses deterministically
5. Upserts today's tracker row
6. Replies with confirmation

## /tracker Default View

Shows:
- Active missions with status and pct_complete
- Hours today: office / value
- Blocker count with reason
- Check-in count

## Mission Rotation Logic

At 10am and 2pm staff-local tz:
- If `current_task` empty -> push check-in reminder
- If blockers present -> flag AJ via `/tracker_rollup`
- If `pct_complete >= 75%` -> offer next mission
- If `pct_complete <= 25%` after 4pm -> escalate to AJ

## Integration with Daily Report

End-of-day daily report auto-populates:
- Missions required / completed <- from `active_missions_json`
- Hours office / value
- OOO ahead <- from availability tables

## Post-Deploy Automation

After a mission is deployed to `02_ACTIVE/`, call `mission_tracker_sync.post_deploy_hook()` to:
1. Extract assigned staff from mission metadata
2. Write missions into each staff member's `active_missions_json`
3. Return EOD report defaults snapshot

See `mission_tracker_sync.py` in the skill directory.

## Zero-LLM Requirements

- All prompts fixed templates
- All parsing regex/dict
- Storage SQLite only
- No embeddings, no API calls, no generation