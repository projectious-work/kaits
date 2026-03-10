# Phase 2-4 — Future

**Status:** Planned

---

## Phase 2 — Progression and Production

Phase 2 turns the RPG leveling system from decoration into enforcement, and makes kaits production-ready for single-user and small-team deployments.

**Progression system:** XP is earned from task completion, quality ratings, and efficiency metrics. Reaching level thresholds (Junior → Mid → Senior → Principal) unlocks higher-quality models, larger context budgets, additional tool slots, and increased autonomy defaults. Character sheets in the dashboard show each agent's progression, skill tree, and task history. Gating is enforced at the API call level — a Junior agent cannot make calls above its permitted tier.

**Auth and secrets:** User authentication secures the dashboard against unauthorised access. API keys and credentials are managed with SOPS + age encryption, making it safe to store secrets in version control in encrypted form. Agents access secrets through a secrets API rather than raw environment variables.

**PostgreSQL:** The SQLite database is replaced with PostgreSQL for production-grade durability, concurrency, and backup support. Conversation history, task records, XP logs, and agent state are all stored relationally with proper migration tooling.

**Execution engine:** LangGraph or a custom kaits-native graph is adopted as the execution backbone, replacing the direct async handler approach from Phase 0. The evaluation criterion is whether the chosen engine handles multi-agent task trees, checkpointing, and human-in-the-loop approval cleanly without excessive abstraction overhead.

**MCP support:** Agents gain access to structured tools via the Model Context Protocol (MCP). Tool results are injected into the message context. Phase 2 tools include file read/write, web search, and code execution in a sandboxed environment.

---

## Phase 3 — Kubernetes Native

Phase 3 makes kaits deployable at scale in cloud-native environments.

**Packaging:** A Docker Compose file covers self-hosted local production deployment (web app + PostgreSQL + Redis). A Helm chart packages kaits for Kubernetes, including agent worker pools and autoscaling configuration.

**AgentSession CRD:** A Kubernetes Custom Resource Definition models an agent session as a first-class Kubernetes resource. The Kubernetes control loop manages agent lifecycle — creation, scaling, health checks, and cleanup — using standard `kubectl` tooling. Agent sessions become observable with native Kubernetes observability tooling.

**Redis checkpointing:** Long-running agent tasks checkpoint their state to Redis on each execution step. If a pod is evicted or crashes, the task resumes from the last checkpoint on a new pod. No work is lost across infrastructure events.

**Agent sandbox:** Agent execution is isolated in a container sandbox. Agents cannot access the host filesystem or network beyond their declared tool permissions. The sandbox enforces resource limits (CPU, memory, execution time) per autonomy level.

**Warm pool:** A pool of pre-initialised agent containers reduces cold-start latency. Agents are assigned from the pool on task creation and returned on completion, keeping response times low even under bursty load.

---

## Phase 4 — Enterprise and Ecosystem

Phase 4 is the long-term vision: kaits as a platform for teams, organisations, and a community of agent builders (DEC-016).

**RBAC and multi-tenancy:** Role-based access control lets organisations define who can create, modify, and execute agents. Multi-tenant support isolates data and compute between organisations on a shared deployment, enabling SaaS-style operation.

**Cost tracking and observability:** Every API call, token consumed, and task execution is logged with cost attribution. Dashboards show spending by agent, project, and time period. Distributed tracing (OpenTelemetry) and metrics (Prometheus) are built in from the start, with pre-built Grafana dashboards for operational visibility.

**Agent marketplace:** Agents and skill packs can be published to a community marketplace. Users browse, install, and rate community-built agents. A curated set of official agents is maintained by the kaits project. Revenue sharing for marketplace contributors is explored as part of the ecosystem model.

**UI builder:** A fully visual, no-code agent builder. Drag-and-drop skill assignment, prompt editing with live preview, model selection with cost estimates. Produces the same YAML schema as hand-authored definitions — the file format remains the single source of truth.

**MMORPG-inspired ecosystem:** The long-term vision is an agent ecosystem where agents have portable identities, accumulate reputations, form teams, and participate in a shared economy of skills and tasks. Users bring their leveled agents to new projects the way MMORPG players bring their characters to new guilds. The architecture decisions made in Phases 0–3 — portable YAML definitions, serialisable XP, auditable skill acquisition — are designed to make this possible without a rewrite.
