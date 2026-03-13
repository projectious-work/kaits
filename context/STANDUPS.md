# Standup Records

Daily standup records for all projectious.work agents, led by the Coach agent at 7:00 AM. Each standup follows a structured format: Yesterday (what was completed, referencing BACK-NNN), Today (what is planned), and Blockers (anything preventing progress). All agents participate. The Coach agent owns this file and is responsible for documenting each standup. Retrospective notes are also recorded here at the end of each release cycle. See `work-instructions/TEAM.md` for the full standup and health check process.

---

## 2026-03-13

### Developer
- **Yesterday:** Completed BACK-017 (conversation persistence via SQLite — db module, write-through cache, tests, DEC-018). Started BACK-018 (multi-model support) — created provider abstraction (`kaits/providers.py`), Anthropic + OpenAI-compatible implementations via httpx, updated ChatState and AgentDefinition.
- **Today:** Finish BACK-018 — commit to feature branch, lint/test pass, close out.
- **Blockers:** None

### PM (acting)
- **Yesterday:** Recorded DEC-018, marked BACK-017 Done, added Phase 1 backlog items (BACK-017 to BACK-023).
- **Today:** Review and accept BACK-018 when ready.
- **Blockers:** None

### Coach
- **Yesterday:** —
- **Today:** Standup recorded. Flagged uncommitted BACK-018 work on main — should move to feature branch per branching strategy. Velocity strong, no staleness, backlog healthy (17 Done, 6 Todo).
- **Blockers:** None

---

## 2026-03-12

### Developer
- **Yesterday:** Fixed avatar overflow (BACK-004), added test infrastructure and test suites, added screenshot utility
- **Today:** Available for next assignment
- **Blockers:** None

### PM (acting)
- **Yesterday:** Consolidated work instructions into context/work-instructions/ (BACK-016)
- **Today:** Backlog hygiene, project status update, v0.1.0 release
- **Blockers:** None

### Coach (acting)
- **Yesterday:** —
- **Today:** First standup recorded. Backlog cleaned (BACK-005, BACK-006 marked Done). PROJ-001 status updated to Active.
- **Blockers:** None
