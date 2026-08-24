# Source Specification

Canonical source doc for the mission-scroll-generator skill.

- **Google Doc:** `1ala-iMQY-CpGbKNwGaZr7sYJiLxUTp9U7DxgjDuMOtQ`
- **Title:** Mission Generator Skill Tool
- **Read path:** Use `docs.documents().get(documentId=...)` with googleapiclient and reconstruct paragraphs from `body.content[].paragraph.elements[].textRun.content`. Web export (`/export?format=txt`) may return a Google Sign-in page instead of document text.

## Extraction Notes

The source doc mixes Naruto-themed mission scroll lore with a corporate template proposal. The skill distilled the actionable parts:
- The color-coded priority system.
- The metadata ledger / core directive / success gateways structure.
- The status transitions: draft → active → archive.
- The micro-syntax shorthand for chat-driven creation.

Do not add Naruto lore to the skill output. The user-facing template is strictly the zero-fluff operational format defined in the main SKILL.md.
