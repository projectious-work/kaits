# Project Registry

Central registry of all projects at projectious.work. Each project has a unique PROJ-NNN identifier used to link backlog items, decisions, and documentation. The PM agent owns this file and is responsible for creating new project entries, updating statuses, and archiving completed projects. The Coach agent has shared write access for status updates during weekly health checks. All other agents read this file to understand the project landscape. Status values: Discovery, Active, On Hold, Completed, Archived. Backlog items reference projects via the Project field in BACKLOG.md.

---

| ID | Name | Status | Owner | Description | Started |
|---|---|---|---|---|---|
| PROJ-001 | kaits | Discovery | Bernhard | AI agent orchestrator — web dashboard, K8s-native, multi-model, enterprise-grade | 2026-03-10 |
