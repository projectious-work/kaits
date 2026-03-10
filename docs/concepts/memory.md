# Memory

Agents need to remember things — who you are, what you told them last week, and the details of a research session from two months ago. kaits uses a three-tier memory model that mirrors how humans actually manage information: some things you always keep in mind, some you can look up quickly, and some you archive for deep retrieval.

## The Three Tiers

### Core Memory

**Always in context. Never paged out.**

Core memory is what the agent always knows. It is loaded at the start of every conversation and included in every prompt. Think of it as the agent's working identity and your relationship with it.

Core memory holds:

- Agent identity (name, role, goal, personality)
- User preferences and communication style
- Key facts that must never be forgotten ("always respond in English", "the production database is read-only")

**Storage:** YAML and Markdown files. Human-readable, version-controllable, editable directly.

Because core memory is always in context, it has a size constraint — keep it concise. The agent's system prompt is the primary core memory file.

### Recall Memory

**Recent history, quickly searchable.**

Recall memory is the agent's short-to-medium-term working memory. It holds recent conversation turns and task outputs — the kind of thing you might remember from a meeting last week without needing to look it up.

Recall memory holds:

- Recent conversation history
- Recent task summaries
- Intermediate outputs from ongoing work

**Storage:** SQLite. Fast to query, automatically managed. Older entries age out as recall memory fills.

### Archival Memory

**Long-term knowledge, retrieved on demand.**

Archival memory is the agent's library. It holds large documents, completed research, past session summaries, and anything too large to keep in context all the time. The agent retrieves from archival memory when it needs to.

Archival memory holds:

- Completed research reports
- Long documents (PDFs, specs, guides)
- Historical task outputs
- Past conversation summaries

**Storage:** Currently file-based. Future evolution: vector database with semantic search, enabling the agent to retrieve not just exact matches but conceptually related content.

## Summary

| Tier | Always in context? | Storage | Typical contents |
|---|---|---|---|
| Core | Yes | YAML / Markdown files | Identity, user prefs, key facts |
| Recall | No (recent window) | SQLite | Conversation history, recent task outputs |
| Archival | No (retrieved) | Files → vector DB | Research, large docs, historical sessions |

## Implicit Memory via History

Beyond the three tiers, agents in kaits accumulate a form of implicit memory through the git history and event log. Every task completed, every decision recorded, every handoff sent — these are durable facts that an agent can be pointed to for context.

This is particularly useful in the autonomous iteration pattern: the agent's evaluation of its own past attempts becomes part of the context for its next attempt, without explicitly managing memory writes.

!!! info "MVP scope"
    In the current version, only core memory (files) and basic recall memory (conversation history) are implemented. Archival memory and vector-database retrieval are planned for Phase 2.
