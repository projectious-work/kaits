# Development Standards

Technical standards for building and maintaining software at projectious.work. Covers the tech stack (Python 3.13, Reflex, Anthropic SDK, uv, Playwright, MkDocs), dev container rules, project structure, code style and formatting (ruff, line length 120), Python-specific and Reflex-specific conventions, dependency management (uv only, lock file committed), error handling strategy, logging and observability standards, configuration and secrets management, testing standards (unit and E2E with poe task runner), the Reflex dev loop (implement-run-view-debug cycle), AI/LLM integration patterns, design patterns, technical debt tracking, and CI/CD practices. This is the authoritative source for all development-related work instructions. For process and governance, see GENERAL.md. For team and collaboration, see TEAM.md.

---

## Tech Stack

| Layer | Technology | Notes |
|---|---|---|
| **Language** | Python 3.13 | Not upgrading to 3.14 until ecosystem catches up |
| **Web framework** | Reflex 0.8.x | Python-only full-stack; compiles to React |
| **AI SDK** | Anthropic SDK | Primary; multi-model support planned (DEC-003) |
| **Package manager** | uv | Fast, deterministic; replaces pip/poetry |
| **Task runner** | Poe the Poet | `poe <task>` or `uv run poe <task>` |
| **Linter/formatter** | Ruff | Replaces flake8, isort, black |
| **Testing** | pytest + pytest-asyncio + pytest-playwright | Unit + E2E |
| **Visual testing** | Playwright + headless Chromium | Screenshot verification |
| **Documentation** | MkDocs Material | User-facing and developer docs |
| **Container** | Debian Trixie-slim (devcontainer) | `.devcontainer/Dockerfile` |

## Dev Container

The dev container (`.devcontainer/Dockerfile`) is the canonical development environment.

**Rule:** When installing system packages, runtimes, or tools that must survive a container rebuild, always update the Dockerfile. A manual `apt-get install` or `curl | sh` inside a running container is ephemeral — the next rebuild loses it. If you install something, make it persistent in the Dockerfile.

## Project Structure

```
kaits/                  # Reflex application
  components/           # Reusable UI components
  state/                # Reflex state classes
  kaits.py              # Main app and page definitions
agents/                 # YAML agent definitions
context/                # Operational context (backlog, decisions, etc.)
  work-instructions/    # This directory — process and technical standards
docs/                   # MkDocs documentation
  assets/               # Diagrams, images, videos
scripts/                # Dev utilities (screenshot.py, etc.)
tests/                  # Test suites
  e2e/                  # End-to-end browser tests
.devcontainer/          # Dev container configuration
```

- New Python modules go under `kaits/`. Components in `components/`, state in `state/`.
- Split a file when it exceeds ~300 lines or handles multiple concerns.
- Avoid circular imports — state modules must not import components.

## Code Style & Formatting

### Ruff Configuration

Configured in `pyproject.toml`:
- **Target:** Python 3.13
- **Line length:** 120 characters
- **Rules:** E, F, W (pyflakes/pycodestyle), I (isort), UP (pyupgrade), B (bugbear), SIM (simplify), RUF (Ruff-specific)
- **Exception:** `RUF012` suppressed for `kaits/state/*.py` (Reflex requires mutable class-level defaults)

### Style Rules

- **Type hints:** Required for all function parameters and return types, and all variable declarations where the type is not obvious from the assignment. This applies to production code, test helpers, fixtures, and scripts. The only exception is Reflex event handlers that are async generators (return type is managed by the framework).
- **Docstrings:** Google style. Required for public functions and classes. Not required for private helpers or test functions.
- **Imports:** Sorted by ruff (isort rules). Standard library, third-party, local — separated by blank lines.
- **f-strings:** Preferred over `.format()` or `%` — except in Reflex templates where reactive Vars forbid them.

## Python Guidelines

- **No bare `except:`** — always catch specific exceptions.
- **Use `pathlib.Path`** over `os.path` for file operations.
- **Prefer dataclasses** for plain data structures. Use Pydantic only when validation is needed.
- **Async-first for I/O:** Never block the event loop. Use `async`/`await` for network calls, file I/O in handlers.
- **Context managers** for resource management (files, network connections, API clients).

## Reflex-Specific Conventions

### Reactive Var Constraints

Reflex compiles Python to JavaScript. These Python constructs do NOT work with reactive Vars:
- `if/else` → use `rx.cond(condition, true_val, false_val)`
- `.upper()`, `.capitalize()`, string methods → use `rx.text()` composition
- `f"..."` f-strings → use `rx.text()` or string concatenation in templates
- `.get()` on dicts → access keys directly with `dict["key"]`
- `auto_complete=` expects `bool`, not string `"off"`

### State Mutation

- Nested dict/list mutation does not trigger re-render. Use the self-assignment trick:
  ```python
  self.histories[key].append(item)
  self.histories = self.histories  # triggers re-render
  ```
- Mutable class-level defaults are required by Reflex (hence `RUF012` suppression).

### Streaming

LLM streaming uses async generators with `yield` in event handlers:
```python
async def send_message(self, message: str):
    # ... setup ...
    async with client.messages.stream(...) as stream:
        async for text in stream.text_stream:
            self.response += text
            yield  # pushes state delta over WebSocket
```

### Component vs. Page

- **Components** (`kaits/components/`): Reusable UI building blocks. Pure functions returning `rx.Component`.
- **Pages** (registered in `kaits/kaits.py`): Top-level routes. Compose components.

### Hot Reload

- Template-only changes: hot-reload works.
- State class changes, new state vars, schema changes: full restart required.

## Dependency Management

**See GENERAL.md "Core Engineering Philosophy"** for the company-wide minimal-dependencies stance. Every new dependency must justify itself against the "can we build it with stdlib + a dataclass?" test.

- **uv is the only package manager.** Never use `pip install` directly.
- **`pyproject.toml`** is the single source of truth for dependencies.
- **`uv.lock`** is always committed. Run `uv lock` after changing dependencies.
- **Adding a dependency:** `uv add <package>` (runtime) or `uv add --dev <package>` (dev-only). Document the rationale in the commit message.
- **Dockerfile update:** If a dependency requires system packages (C libraries, CLI tools), add them to the Dockerfile.
- **Upgrade policy:** `poe bump` upgrades all locked deps. Review the diff before committing.

## Error Handling

- **Catch specific exceptions.** `except anthropic.APIError`, not `except Exception`.
- **Log before re-raising** when the error crosses a boundary (e.g., API call → state handler).
- **Graceful degradation for LLM failures:** Show a user-friendly error message in the chat, not a stack trace. Include the error type but not sensitive details.
- **Retry policy:** Use exponential backoff for transient API errors (rate limits, timeouts). Max 3 retries. Do not retry on authentication errors or invalid requests.

## Logging & Observability

### Setup

```python
import logging
logger = logging.getLogger(__name__)
```

One logger per module. Never use `print()` for operational output.

### Log Levels

| Level | Use for |
|---|---|
| `DEBUG` | Detailed diagnostic info (dev only) |
| `INFO` | Normal operations — app startup, request handling, task completion |
| `WARNING` | Recoverable issues — degraded performance, fallback triggered |
| `ERROR` | Failures — API errors, unhandled exceptions, data corruption |
| `CRITICAL` | System-level failures requiring immediate attention |

### Rules

- **Never log secrets** — API keys, tokens, credentials, `.env` values.
- **Log LLM call metadata** — model name, token counts, latency. Do not log full prompt content unless `DEBUG` level.
- **Include context** — BACK-NNN reference, agent name, session ID where available.
- **Structured format** in production (JSON). Human-readable in development.

## Configuration & Secrets

### Environment Variables

- All configuration uses environment variables, loaded from `.env` (gitignored).
- Reflex configuration in `rxconfig.py`.
- **Required env vars:**
  - `ANTHROPIC_API_KEY` — for LLM calls
- **Optional env vars:**
  - `REFLEX_ENV` — `dev` (default) or `prod`
  - `LOG_LEVEL` — `DEBUG`, `INFO` (default), `WARNING`, `ERROR`

### Per-Environment Differences

| Setting | Dev | Prod |
|---|---|---|
| Log level | DEBUG | INFO |
| Reflex debug UI | Enabled | Disabled |
| Model tier | As configured per agent | As configured per agent |
| Hot reload | Enabled | Disabled |

### Secrets

- Never hardcode secrets. Always read from environment.
- `.env` is gitignored. Never commit it.
- If a secret is accidentally committed: rotate immediately, notify principal.
- See Security Practices in GENERAL.md for full policy.

## Testing

### Task Runner Commands

| Command | What it runs |
|---|---|
| `poe test` | Unit tests only (fast, no server needed) |
| `poe test-ui` | E2E browser tests (starts Reflex server automatically) |
| `poe test-all` | Everything (unit + E2E) |
| `poe check` | Lint + format check (ruff) |

### Unit Tests (`tests/test_*.py`)

- Never import `reflex` in `test_agents.py` — it's pure Python, keep it fast.
- For `ChatState` tests, use `_make_state()` helper. Set `state._agents = {...}` directly instead of triggering YAML loading.
- `send_message` is **always** an async generator (because of `yield`). Even for early-return cases, drain it: `async for _ in state.send_message(data): pass`.
- Mock Anthropic with `mock_anthropic_stream` fixture from `conftest.py`. Three levels: `AsyncAnthropic() → client`, `client.messages.stream() → async_cm`, `async_cm.text_stream → async_iter[str]`.

### E2E Tests (`tests/e2e/test_*.py`)

- Mark all E2E tests: `pytestmark = pytest.mark.e2e` at module level.
- Use the `app_page` fixture (navigates to app, waits for Reflex hydration).
- Wait 3s+ after `page.goto()` for WebSocket state sync.
- Use **text and role selectors**, not CSS classes (Reflex generates opaque class names that change between builds).
- Session-scoped `reflex_server` fixture auto-starts server or reuses a running one.

### Test Naming

- Test files: `test_<module>.py`
- Test functions: `test_<what_it_tests>` — descriptive, not `test_1`, `test_2`.
- E2E test files: `test_<user_flow>.py`

## Reflex Dev Loop

When working on the kaits Reflex application, use this cycle to verify UI changes:

1. **Edit** code in `kaits/` (components, state, pages)
2. **Kill** any running Reflex:
   ```bash
   pkill -f "reflex run"; pkill -f "uvicorn"; sleep 2; pkill -9 -f "reflex"; pkill -9 -f "node"
   ```
3. **Start** Reflex:
   ```bash
   nohup uv run reflex run --env dev --loglevel info > /tmp/reflex.log 2>&1 &
   ```
4. **Wait** for compilation:
   ```bash
   for i in $(seq 1 60); do grep -q "Compiling:.*100%" /tmp/reflex.log && break; sleep 2; done && sleep 15
   ```
5. **Screenshot**:
   ```bash
   uv run python scripts/screenshot.py http://localhost:3000 /workspace/screenshot.png
   ```
6. **View** the PNG with the Read tool to visually verify
7. **Clean up** screenshots before committing (`rm /workspace/screenshot*.png`)

### Ports

| Service | Port | Notes |
|---|---|---|
| Frontend (Vite) | 3000 | Returns 200, serves the React app |
| Backend (FastAPI) | 8000 | Returns 404 on `/` (API only) |

### Key Points

- `reflex init` only needed once (generates `.web/`)
- Hot-reload works for template changes; state/schema changes need full restart
- Playwright + headless Chromium available in the Dockerfile
- Screenshot script: `scripts/screenshot.py` — uses Playwright, waits 3s for hydration

## AI/LLM Integration

### Anthropic SDK Usage

- Use `anthropic.AsyncAnthropic()` for async contexts (Reflex event handlers).
- Always use streaming (`client.messages.stream()`) for chat — non-streaming blocks the UI.
- System prompts: defined per agent in YAML (`agents/*.yaml`), loaded by `kaits/agents.py`.
- Never hardcode model names — read from agent config.

### Model Selection

- Model quality is tied to the RPG leveling system (DEC-015): higher-level agents unlock better models.
- In MVP, model selection is informational only (all agents use the configured model).
- Future: functional gating in Phase 2.

### Token Budget Awareness

- Log token usage per request (input + output tokens).
- Alert (via log WARNING) when a single request exceeds a configurable threshold.
- Design prompts to be concise — avoid unnecessary context stuffing.

## Design Patterns

### Preferred Patterns

- **Async generators** for streaming responses (Reflex event handler pattern).
- **Dataclasses** for plain data (e.g., `AgentDef` in `kaits/agents.py`).
- **YAML for configuration** — agent definitions, not code.
- **Lazy loading** — load agent YAML on first access, cache in state.
- **Single responsibility** — each module handles one concern.

### Anti-Patterns to Avoid

- **Premature abstraction** — three similar lines are better than a premature helper.
- **God state** — split large state classes into substates when they exceed ~200 lines.
- **Blocking I/O in handlers** — always async for network/file operations.
- **CSS class selectors in tests** — Reflex generates opaque classes that change between builds.

## Technical Debt

- Tag debt with `# TODO(BACK-NNN): description` referencing a backlog item.
- If the debt is significant (>1 hour to fix), create a BACK-NNN entry. If trivial, fix it inline.
- Debt items should be mentioned in standup when they block current work.
- Coach flags tech debt accumulation during weekly health checks.

## CI/CD

- **Pre-merge checks:** `poe check` (lint + format) and `poe test` (unit tests) must pass.
- **E2E tests** (`poe test-ui`) run before releases, not on every commit (they're slow).
- **Branch protection:** Main requires passing CI checks before merge.
- **No merge without green tests.** If tests fail, fix the issue — do not skip or disable tests.

## Available Poe Tasks

| Task | Command | Description |
|---|---|---|
| `poe run` | `uv run reflex run --env dev` | Start Reflex dev server |
| `poe check` | ruff check + format check | Lint and format verification |
| `poe test` | pytest (excluding e2e) | Unit tests |
| `poe test-ui` | pytest (e2e only) | E2E browser tests |
| `poe test-all` | pytest (all) | All tests |
| `poe build` | pyproject-build | Build distribution packages |
| `poe docs-serve` | mkdocs serve :8800 | Local docs with live reload |
| `poe docs-build` | mkdocs build | Static docs site |
| `poe bump` | uv lock --upgrade | Upgrade all dependencies |
