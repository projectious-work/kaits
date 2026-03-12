# Configuration (rxconfig)

kaits uses the standard Reflex configuration file, `rxconfig.py`, at the project root. It is a plain Python file that calls `rx.Config(...)`.

## Current Configuration

```python
import reflex as rx

config = rx.Config(
    app_name="kaits",
    db_url="sqlite:///kaits.db",
    disable_plugins=["reflex.plugins.sitemap.SitemapPlugin"],
)
```

## Fields

### `app_name`

**Type:** string

The application name. Used by Reflex to name the compiled frontend assets and to identify the app internally. Must match the directory name of the main app package (`kaits/`). Do not change this unless you are renaming the project.

### `db_url`

**Type:** string (SQLAlchemy connection URL)

The database connection string for Reflex's built-in ORM. The default `sqlite:///kaits.db` creates a local SQLite file (`kaits.db`) in the project root. This database stores Reflex-internal session state. Conversation history is currently held in server-side memory only and is not persisted to this database; that is planned for Phase 1.

For production or multi-instance deployments, replace this with a PostgreSQL URL:

```python
db_url="postgresql://user:password@host:5432/kaits"
```

!!! info
    The PostgreSQL migration is planned for Phase 2. For now, SQLite is sufficient for single-user local deployments.

### `disable_plugins`

**Type:** list of strings

Reflex plugins to disable. The sitemap plugin is disabled because kaits is a private dashboard application and does not need a public sitemap.

## Full Reference

`rxconfig.py` supports many additional configuration options — frontend port, backend port, CORS settings, telemetry opt-out, and more. See the [Reflex configuration documentation](https://reflex.dev/docs/getting-started/configuration/) for the complete list.

Commonly useful options for local development:

```python
config = rx.Config(
    app_name="kaits",
    db_url="sqlite:///kaits.db",
    frontend_port=3000,   # default; change if port is in use
    backend_port=8000,    # default; change if port is in use
    disable_plugins=["reflex.plugins.sitemap.SitemapPlugin"],
)
```

## Environment vs. Config

kaits deliberately keeps `rxconfig.py` minimal. Secrets and deployment-specific values (API keys, database credentials) belong in environment variables, not in this file. See [Environment Variables](environment-variables.md) for details.

The `db_url` in `rxconfig.py` is an exception — it is not a secret and is safe to check in. For production deployments where the database password must not appear in source control, override it via the `DATABASE_URL` environment variable (planned for Phase 1).
