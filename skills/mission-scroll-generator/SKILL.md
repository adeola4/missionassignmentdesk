---
name: mission-scroll-generator
description: "Mission scroll/document automation for TAN/Task Force operations. Generates color-coded mission briefings, assigns squads, tracks deadlines, and publishes formatted Google Docs. Use when the user asks for a mission brief, scroll, deployment task, or operational assignment."
version: 1.0.0
author: TAN Agent Ecosystem
tags: [mission, scroll, document, automation, google-docs, operations]
---

# Mission Scroll Generator

Turn chat intents into structured mission briefings and auto-publish them as Google Docs in the correct Drive folder hierarchy.

## Fixed Drive Topology

```
COMPANY_MISSIONS_ROOT/
├── 01_DRAFTS/
├── 02_ACTIVE/
└── 03_ARCHIVE/<Year>/<Q<Quarter>>/
```

Do not invent new root folders. Use this exact hierarchy.

## Zero-Fluff Template

Use the compact mission template only. Do not add conversational filler.

```markdown
# MISSION: [ID-NAME] | [🔴|🟠|🟢]
## METADATA
- **Requester / Squad:** [Client] ➔ [Squad Name]
- **Command (PM):** [Name] | **Staff:** [Name 1], [Name 2]
- **Timeline:** [Start Date] ➔ [Hard Deadline]
- **SLA / Priority:** [Tier 1/2/3] | [Max Hours / Budget]
## SPECIFICATIONS
### Core Objective
> `[One sentence Definition of Done.]`
### Tactical Allocation
- **[Staff 1]:** [Action Verb] + [Measurable Deliverable]
- **[Staff 2]:** [Action Verb] + [Measurable Deliverable]
### Success Gateways
- [ ] **Gate 1:** [Quality / Deliverable check]
- [ ] **Gate 2:** [Handoff / Distribution check]
- [ ] **Gate 3:** [Infrastructure / Deployment check]
## LEDGER
- `[YYYY-MM-DD HH:MM]` | `[User]` ➔ `[Action Taken]`
```

## Input Parsing

Prefer exact extraction from chat or shorthand. Reject vague verbs.

**Micro-syntax form:**
!mission create AppLaunch | Client: Acme | Squad: Dev1 | Lead: @Dave | Staff: @Mike, @Jane | Goal: Launch v1.2 | Deadline: Fri 4PM | Budget: 20hrs

Mapping rules:
- `[...]` placeholders become parsed values
- `@Name` resolves to canonical staff name
- `Fri 4PM` converts to exact timestamp with timezone
- Goal becomes the Core Objective block

## Status Transitions

**Create:** write to `01_DRAFTS/`, Slate-Gray header band, return edit link.
**Modify:** update metadata/fields, append ledger entry with timestamp, requester, and delta.
**Deploy/Sign:**
1. Freeze edits
2. Apply color band:
   - 🔴 Critical: Crimson Red (#990000)
   - 🟠 Standard: Amber Orange (#E69138)
   - 🟢 Routine: Forest Green (#274E13)
3. Move to `02_ACTIVE/`
4. Rename to `[YYYY-MM-DD]_ACTIVE_[Mission-Name]`
5. Export PDF to `02_ACTIVE/`
6. Toggle non-manager viewers to View Only
7. Drop link into chat

## Deploy/Sign Automation Command

After a mission is signed and moved to `02_ACTIVE/`, run this exact command:

```bash
python3 ~/.hermes/skills/mission-scroll-generator/scripts/mission_hook.py \
  "<Mission Title>" "<DOC_ID>" "<METADATA_TEXT>" ["<TRACKER_DB_PATH>"]
```

This auto-extracts assigned staff, writes missions into each staff member's tracker, and returns JSON:
```json
{"ok": true, "data": {"mission_id": "...", "assigned_staff": [...], "tracker_synced": N}}
```

**Do not skip this step.** The mission trigger is incomplete until tracker sync runs.

## Mission-Only Scope (handler-level enforcement)

Mission generation is restricted to AJ/AI use only. Staff do not create missions. If a staff member requests a mission, route it to AJ instead of generating a mission scroll.

**Implementation guard in `run.py`:**
```python
user_id = str(update.effective_user.id)
if not _staff_is_active(user_id):
    # New user — auto-start staff onboarding on first contact
    ...
    return
```

## Document Safety Policy

Never overwrite or delete an existing Google Doc in place. When a doc must be updated:
1. Create a new doc with a date/version suffix
2. Return the new doc ID and link
3. Let the user decide which version to keep

Do not call overwrite/recreate scripts on existing doc IDs.

## Dual-Runtime Installation

When this skill is installed or updated for TAN operations, copy the full skill directory to both:
- `~/.hermes/skills/mission-scroll-generator/` (Hermes Agent)
- `~/.hermes/genesis/skills/mission-scroll-generator/` (00 Genesis bot)

Do not install in only one runtime. Updates must be mirrored.

## Source Specification

See `references/source-spec.md` for the canonical Google Doc and extraction notes.