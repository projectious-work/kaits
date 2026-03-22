# Standup Records

Daily standup records for all projectious.work agents, led by the Coach agent at 7:00 AM. Each standup follows a structured format: Yesterday (what was completed, referencing BACK-NNN), Today (what is planned), and Blockers (anything preventing progress). All agents participate. The Coach agent owns this file and is responsible for documenting each standup. Retrospective notes are also recorded here at the end of each release cycle. See `work-instructions/TEAM.md` for the full standup and health check process.

---

## 2026-03-22 (session 8)

### Researcher
- **Yesterday:** BACK-080 completed — four-stream competitive landscape research (Claude Skills ecosystem, vibe coding platforms, AIUC-1 standard, Lovable business ops). 11 sources analyzed. Research at `context/research/competitive-landscape-2026-03.md`.

### PM
- **Yesterday:** DEC-031 recorded — kaits positioned as enterprise agent governance layer. 13 new backlog items (BACK-081–092) created covering SKILL.md adoption, skill gameplay, team templates, kaits↔dev-box boundary, AIUC-1 compliance, marketplace safety, file-to-agent, dev-box 0.4.0 upgrade. Priority order established. BACK-084 (dev-box boundary) updated with v0.4.0 findings (migration docs, backup, env management, shared folder).

### Developer
- **Yesterday:** UI redesign experiment — 7 competing wireframe concepts created in `experiments/ui-redesign-2026-03/`:
  - Round 1: 4 concepts (A: Mission Control, B: Living World, C: Commander's Desk, D: Game Board)
  - Round 2: Cross-critique pairs + v2 revisions of all 4
  - Round 3: 3 game-inspired concepts (E: Stellaris, F: Cities Skylines 2, G: Dispatch)
  - Round 4: Round-robin critique + v2 revisions of all 3
  - Total: 14 wireframes (28 files), multi-agent design process with competing philosophies
- **Today:** Awaiting user's UI direction decision. Next implementation: BACK-092 (dev-box 0.4.0 upgrade).
- **Blockers:** UI direction decision pending — user needs time to evaluate wireframe concepts.

---

## 2026-03-21 (session 7 update)

### Developer
- **Yesterday:** Workspace reorganization — moved agents/, templates/, triggers/, company.yaml into kaits/data/ (decluttered root). Fixed Reflex 0.8.28 deprecation warning (disable_plugins), fixed invalid icon names (check-circle → circle-check, alert-circle → circle-alert). Fixed PixiJS office floor plan re-render after view toggle (MutationObserver approach).
- **Today:** Completed BACK-075 (agent capability profile — CapabilityProfile dataclass, scoring engine, fit_score(), DB migration, 63 tests). BACK-076 (radar chart component — SVG pentagon, single/overlay/thumbnail modes, 22 tests). BACK-077 (task-agent fit overlay — assignment UI, ranked candidates, API endpoints, 29 tests). BACK-078 (availability states — state machine, cooldown timers, PixiJS cooldown arcs, 45 tests). BACK-079 (cascading degradation — failure accumulation, degradation levels, auto-recovery, radar shrinkage, 35 tests). Added 4 user journey docs with Excalidraw wireframes to MkDocs. Two runtime fixes (Reflex ObjectItemOperation type casting in assignment_panel.py). Test count: 964 → 1158 (+194 new tests). All merged to main.
- **Blockers:** None.

### PM (acting)
- **Yesterday:** BACK-075/076/077/078/079 added to backlog and prioritized (DEC-031, Dispatch-inspired capability profile feature set).
- **Today:** Backlog statuses verified — BACK-075/076/077/078/079 all marked Done. 1 item remains Todo (BACK-049, deprioritized). Dispatch game research spike completed and saved to context/research/dispatch-game-research.md — informed the full BACK-075–079 feature set.
- **Blockers:** None.

### Researcher
- **Today:** Dispatch game research spike completed — saved to context/research/dispatch-game-research.md. Identified pentagon pattern (quality/speed/reliability/breadth/efficiency), hero state machine, injury/recovery degradation model, and fit overlay mechanics. All findings directly implemented in BACK-075–079.
- **Blockers:** None.

### Coach
- **Yesterday:** Session 6 wrap — 4 features shipped (BACK-070/071/072/073), 149 new tests, test count 815 → 964. Standup documented.
- **Today:** Facilitating standup. Session 7 velocity is exceptional — 5 features shipped (BACK-075–079), +194 tests, total now 1158 passing. Root cleanup (kaits/data/ reorganization) and runtime bug fixes completed alongside feature work — good discipline. User journey docs added proactively. App is running and undergoing live end-to-end testing by the principal. Devil's advocate note: 1158 tests is a large suite — confirm poe test runtime remains acceptable for the dev feedback loop. BACK-049 (Telegram) remains the only open item; deprioritized status is appropriate given current strategic direction (own interface first, DEC-030). Recommend PM confirm whether BACK-049 should remain in backlog or be formally deferred/removed to keep the backlog clean.
- **Blockers:** None. Backlog housekeeping item: PM to confirm BACK-049 disposition (keep deprioritized vs. formally defer).

---

## 2026-03-20 (session update)

### Developer
- **Yesterday:** Completed BACK-070 (API layer — FastAPI REST + WebSocket, 53 tests), BACK-071 (voice channel — LiveKit + Web Speech fallback, 32 tests), BACK-072 (PWA support — manifest, service worker, offline, 17 tests), BACK-073 (security sandbox — SecurityPolicy, SandboxedExecutor, audit logging, 47 tests). Dev-box upgrade BACK-074 (v0.3.4 → v0.3.7). PixiJS viewport BACK-069. Tool-use trace BACK-063.
- **Today:** Completed BACK-078 (availability states — state machine available/busy/returning/resting, cooldown timers, PixiJS arcs, 45 tests; 1072 total passing). BACK-075 (capability profile data model) in progress — implementation complete, fixing lint. Workspace reorganization: seed data moved to `kaits/data/`, Reflex warnings fixed, PixiJS office plan re-render bug fixed. Dispatch game research saved to `context/research/dispatch-game-research.md`. Backlog statuses corrected: BACK-070/071/072/073 updated from stale Todo → Done.
- **Blockers:** None — lint on BACK-075 nearing resolution.

### PM (acting)
- **Yesterday:** Added BACK-075–079 to backlog (Dispatch-inspired capability profile feature set, DEC-031).
- **Today:** Backlog housekeeping — BACK-070/071/072/073 statuses corrected (were stale Todo, now Done). BACK-078 moves to Done pending final backlog update. BACK-075 In Progress. Priority order: BACK-075 (complete) → BACK-076 (radar chart) → BACK-077 (fit overlay) → BACK-079 (cascading degradation).
- **Blockers:** None.

### Researcher
- **Today:** Dispatch game research spike completed — saved to `context/research/dispatch-game-research.md`. Informs BACK-075 through BACK-079 (capability profile, radar chart, fit overlay, availability states, cascading degradation — the Dispatch pentagon pattern).
- **Blockers:** None.

### Coach
- **Yesterday:** Session 6 completed — 4 features shipped (BACK-070/071/072/073), 149 new tests, test count 815 → 964. All on main.
- **Today:** Facilitating standup. Observations: strong velocity continues into session 7. Five items in flight or recently completed (BACK-075/076/077/078/079) — healthy pipeline depth. Backlog stale-status cleanup done promptly (BACK-070/071/072/073 corrected). No blockers surfaced. Devil's advocate note: BACK-075 lint delays are minor — confirm completion criteria are met (poe check clean, poe test passing) before closing and handing to BACK-076.
- **Blockers:** None. Backlog update required: BACK-078 → Done, BACK-075 status confirm on completion.

---

## 2026-03-17 (session update)

### Developer
- **Today:** Completed BACK-042 (unified task model — source/target/review/description, DB migration, 61 tests), BACK-043 (event log — append-only SQLite, 23 tests), BACK-044 (dual-path provider routing — ClaudeCodeProvider + agent_class, 117 tests total), BACK-045 (dev-box migration — dev-box.toml, gitignored generated files), BACK-046 (heartbeat scheduler — cron-driven tick, autonomy knob, TTL, 21 tests), BACK-047 (personal assistant — task intake/delegation/heartbeat eval, 26 tests). Installed dev-box CLI v0.2.1→v0.2.2. Filed and resolved dev-box#1 (GHCR image path).
- **Blockers:** None

### PM (acting)
- **Today:** Recorded DEC-024 (task-centered UI), DEC-025 (provider independence), DEC-026 (dual-path execution, unified task model). Added BACK-040–051 to backlog. Restructured priority order for DEC-026. Completed BACK-040/041 research spikes (§13 heartbeat loops, §14 always-on agents).
- **Blockers:** None

### Coach
- **Today:** Massive session — 9 backlog items completed (BACK-040–047, BACK-045). 3 major decisions recorded (DEC-024–026). Research §13-14 published. Backlog now at 42 Done, 9 Todo. Key architecture established: unified task model, event sourcing, dual-path subscription/automation split, heartbeat scheduler, personal assistant. All merged and pushed to main. Next: BACK-048 (unified task panel UI), then BACK-050/051 (event log sync, standing tasks).
- **Blockers:** None

---

## 2026-03-16 (session update)

### Developer
- **Yesterday (2026-03-15):** Completed BACK-034/035/036 (config + logging, v0.3.0), BACK-029 (frontend polish), BACK-032 (RPG UI), BACK-037 (agent editing). Fixed deprecation warnings (Reflex 0.8.9 auto-setters), log file hot-reload loop, str+Var concatenation error.
- **Today:** Completed BACK-030 (MkDocs — 12 pages updated, 6 new), BACK-033 (voice UX — orb, speaking indicator), BACK-020 (autonomy enforcement — system prompt augmentation + gate blocking), BACK-021 (task data model + CRUD), BACK-022 (hierarchical task tree), BACK-038 (task overview UI — /tasks page). BACK-031 confirmed done by principal (live testing).
- **Blockers:** None

### PM (acting)
- **Today:** Recorded DEC-023 (config/logging patterns from yaafc-pt). Added BACK-034–039 to backlog. Updated priority order. Marked 11 items Done this session.
- **Blockers:** None

### Coach
- **Today:** High-velocity session — 11 backlog items completed across two days. Backlog now at 33 Done, 0 In Progress, 6 Todo. Feature branch workflow adopted after feedback (BACK-030 onwards). Key accomplishments: task system fully operational (model + tree + UI), autonomy enforcement active, voice UX improved, all docs updated. 242 tests passing. Next: BACK-039 (human input notifications), BACK-023 (handoffs), BACK-026 (skill tree viz), BACK-027 (company sim spike).
- **Blockers:** None

---

## 2026-03-13 (evening update)

### Developer
- **Today (continued):** Completed BACK-019 (character creator), BACK-024 (agent data model), BACK-025 (XP engine). All merged to main. Ran full review cycle: security hardening (select_agent whitelist, name regex validation, URL validation, narrowed exceptions), code simplification (extracted helpers, consolidated test fixtures, removed dead code, rx.match refactor). 139 tests pass, lint clean. Frontend design review completed — 3 alternatives drafted (Clean Dashboard / RPG Command Center / Voice-First Conversational).
- **Blockers:** None

### PM (acting)
- **Today (continued):** Recorded DEC-022 (frontend design direction). Added BACK-029 through BACK-033 (frontend polish, MkDocs, live testing, RPG UI, voice UX). Reprioritized backlog: frontend polish → MkDocs → live testing → RPG UI → voice UX → autonomy → tasks → handoffs → skill tree → company sim.
- **Blockers:** None

### Coach
- **Today (continued):** Strong session — 5 backlog items completed (BACK-018, BACK-019, BACK-024, BACK-025, BACK-028), security + code quality review done, frontend design alternatives drafted. Backlog now at 22 Done, 0 In Progress, 11 Todo. Key risk: RPG gamification must stay enterprise-acceptable (DEC-022). Next session: BACK-029 (frontend polish), BACK-030 (MkDocs), BACK-031 (live testing).
- **Blockers:** None

---

## 2026-03-13

### Developer
- **Yesterday:** Completed BACK-017 (conversation persistence via SQLite — db module, write-through cache, tests, DEC-018). Started BACK-018 (multi-model support) — created provider abstraction (`kaits/providers.py`), Anthropic + OpenAI-compatible implementations via httpx, updated ChatState and AgentDefinition.
- **Today:** BACK-018 moved to feature branch `back-018/multi-model-support` (2 commits). Fixed lint errors (SIM117 nested async-with, unused imports, import ordering) and test mock setup (httpx.AsyncClient as nested async context manager). All 64 tests pass, lint clean. Devcontainer audio passthrough committed to main.
- **Blockers:** None

### PM (acting)
- **Yesterday:** Recorded DEC-018, marked BACK-017 Done, added Phase 1 backlog items (BACK-017 to BACK-023).
- **Today:** Recorded DEC-019 (character creator + free-text personality), DEC-020 (company simulation vision), DEC-021 (voice interaction). Added BACK-024 through BACK-028. Redefined BACK-019 from YAML editor to guided character creator. Updated priority order.
- **Blockers:** None

### Researcher
- **Today:** Completed three research spikes: (1) RPG game design patterns for agent management UX, (2) competitive landscape — confirmed no direct competitor in RPG + agent orchestration + company sim, (3) serious games and agile transformation simulations. Results saved to RESEARCH.md §10-12. Key finding: kaits occupies genuinely uncharted territory.
- **Blockers:** None

### Coach
- **Yesterday:** —
- **Today:** Morning standup. Flagged uncommitted work on main — resolved by moving BACK-018 to feature branch. Clarified branching strategy in GENERAL.md (explicit worktree workflow). Flagged research bias toward training sims — corrected with explicit framing (kaits is a real production system, not a training tool). Velocity strong. Significant product direction decisions made (DEC-019/020/021). Backlog expanded to 28 items (17 Done, 1 In Progress, 10 Todo).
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
