# Agent Feedback & XP System Research — BACK-060 Supplement

**Status:** Research spike — informs XP system design and feedback UX
**Date:** 2026-03-18
**Author:** Researcher agent

---

## 1. Current AI Agent Benchmarks (2026)

| Benchmark | Domain | Top Score | Scoring |
|-----------|--------|-----------|---------|
| SWE-bench Verified | Software engineering | Claude Opus 4.5: 80.9% | Binary pass/fail |
| SWE-bench Pro | SE (harder) | 46% | Binary pass/fail |
| HumanEval | Code generation | Kimi K2: 94.5% | pass@k |
| WebArena | Web tasks | ~70% (was 14%) | Binary |
| GAIA | General AI | ~75% (was 15%) | Binary |

**Key insight:** All major benchmarks use binary pass/fail. No partial completion scoring exists. kaits can innovate here.

## 2. Feedback → XP Mapping

### Explicit Signals

| Signal | XP Effect |
|--------|-----------|
| Thumbs up | +25% bonus XP |
| Thumbs down | No penalty; triggers learning event |
| Task fulfillment (0-100%) | XP multiplier (0.0x–1.0x) |
| "Was task fulfilled?" (binary) | Gate: if No, base XP only |

### Implicit Signals (more reliable per 2025 research)

| Signal | XP Effect |
|--------|-----------|
| Accept without edits | Full XP (1.0x) |
| Minor edits | 0.7–0.9x |
| Rewrite from scratch | 0.2–0.3x |
| Abandon task | 0.0x + learning event |
| Under time estimate | +10% speed bonus |

### Design Principles
- **Never use XP penalties (negative XP)** — demotivates; use learning events instead
- **Habitica model:** Gain XP for success, lose HP (not XP) for failure → kaits equivalent: failed tasks affect "reliability rating" separately
- **Adaptive difficulty:** Higher-level agents get harder tasks with more XP

## 3. Feedback UX Best Practices

- **After task completion, never during**
- **Thumbs up/down** (1 click) — not 5-star ratings
- **Inline, not modal** — within task card/panel
- **Dismissable + auto-dismiss after timeout**
- **Smart frequency capping:** ask on meaningful tasks, not every one
- Optional follow-up: completion slider (only on thumbs down)
- Optional free-text (always optional)

## 4. Sources

SWE-bench, HumanEval, WebArena, GAIA leaderboards; IBM RLHF; Google PAIR guidelines; Habitica gamification study; 2025 implicit feedback study (10,000+ users)
