"""Centralized configuration — Settings dataclass with .env + env var layering.

Implements DEC-023: hierarchical configuration (defaults → .env → env vars)
using only stdlib + python-dotenv. Replaces scattered hardcoded defaults.
"""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Load .env file before anything reads os.environ.
# Variables already set in the environment take precedence (override=False).
load_dotenv(override=False)


@dataclass
class Settings:
    """Application settings with sensible defaults.

    All values can be overridden via environment variables.
    """

    # Application
    app_name: str = "kaits"
    db_path: str = "kaits.db"

    # Logging
    log_level: str = "INFO"
    log_dir: str = "logs"
    log_file_enabled: str = ""  # set to "1" or "true" to enable file logging
    log_max_bytes: int = 1_048_576  # 1 MB
    log_backup_count: int = 3

    # Default model (used by character creator)
    default_model_provider: str = "anthropic"
    default_model_name: str = "claude-haiku-4-5-20251001"

    # Budget (BACK-061)
    token_prices_json: str = ""  # JSON override for model price table; empty = use defaults
    budget_alert_pct: int = 80  # global threshold for budget warnings

    # API keys (loaded from env, never set defaults)
    anthropic_api_key: str = ""
    openai_api_key: str = ""

    # LiveKit voice (BACK-071)
    livekit_url: str = ""
    livekit_api_key: str = ""
    livekit_api_secret: str = ""

    # Agent availability state machine (BACK-078)
    agent_returning_duration_seconds: int = 30  # how long "returning" state lasts
    agent_rest_duration_seconds: int = 300  # how long "resting" state lasts (5 min)
    agent_rest_threshold: int = 3  # tasks completed in last hour that trigger resting

    # Cascading degradation (BACK-079)
    degradation_failure_threshold: int = 3  # failures in 24h to trigger DEGRADED
    degradation_recovery_hours: int = 6  # hours without failure for auto-recovery

    @classmethod
    def from_env(cls) -> "Settings":
        """Create settings from environment variables.

        Environment variable names are uppercase versions of the field names.
        For example, ``db_path`` reads ``DB_PATH``, ``log_level`` reads ``LOG_LEVEL``.
        """
        env_overrides: dict[str, str] = {}
        for fld in cls.__dataclass_fields__:
            env_name = fld.upper()
            value = os.environ.get(env_name)
            if value is not None:
                env_overrides[fld] = value
        return cls(**env_overrides)


# Module-level singleton — import this from anywhere.
settings = Settings.from_env()


def setup_logging() -> None:
    """Configure application logging via dictConfig.

    Console handler is always active (human-readable, stderr).
    File handler (rotating JSON lines) is only enabled when LOG_FILE_ENABLED=1.
    This avoids a hot-reload loop in Reflex dev mode where log writes trigger
    filesystem-watcher recompilation.
    """
    import json as _json
    import logging.config

    level = settings.log_level.upper()
    file_enabled = settings.log_file_enabled.lower() in ("1", "true", "yes")

    # ── Custom JSON formatter ──────────────────────────────────────────────
    class JSONFormatter(logging.Formatter):
        """Emit each log record as a single JSON line.

        Inspired by yaafc-pt's YaafcJSONFormatter: maps LogRecord attributes
        to a flat JSON object, includes user-provided ``extra`` fields, and
        handles exceptions gracefully.
        """

        _BUILTIN_ATTRS = frozenset(logging.LogRecord("", 0, "", 0, "", (), None).__dict__.keys())

        def format(self, record: logging.LogRecord) -> str:
            entry: dict[str, object] = {
                "timestamp": self.formatTime(record, self.datefmt),
                "level": record.levelname,
                "logger": record.name,
                "module": record.module,
                "function": record.funcName,
                "line": record.lineno,
                "message": record.getMessage(),
            }
            # Include user-supplied extra attributes (agent name, model, etc.)
            for key, value in record.__dict__.items():
                if key not in self._BUILTIN_ATTRS and key != "message":
                    entry[key] = value
            if record.exc_info and record.exc_info[1] is not None:
                entry["exception"] = self.formatException(record.exc_info)
            return _json.dumps(entry, default=str)

    _module_formatters: dict[str, type] = {"JSONFormatter": JSONFormatter}

    # Build handler config — always console, optionally file.
    handlers: dict[str, dict[str, object]] = {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "console",
            "level": level,
            "stream": "ext://sys.stderr",
        },
    }
    root_handlers = ["console"]

    formatters: dict[str, dict[str, object]] = {
        "console": {
            "format": "[%(levelname)s|%(name)s|L%(lineno)d] %(asctime)s: %(message)s",
            "datefmt": "%Y-%m-%d %H:%M:%S",
        },
    }

    if file_enabled:
        import logging.handlers  # required for dictConfig to resolve RotatingFileHandler

        log_dir = Path(settings.log_dir)
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = str(log_dir / f"{settings.app_name}.jsonl")

        formatters["json"] = {"()": lambda: _module_formatters["JSONFormatter"]()}
        handlers["file_json"] = {
            "class": "logging.handlers.RotatingFileHandler",
            "formatter": "json",
            "level": "DEBUG",
            "filename": log_file,
            "maxBytes": settings.log_max_bytes,
            "backupCount": settings.log_backup_count,
            "encoding": "utf-8",
        }
        root_handlers.append("file_json")

    config: dict[str, object] = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": formatters,
        "handlers": handlers,
        "root": {
            "level": "DEBUG",
            "handlers": root_handlers,
        },
        # Keep noisy third-party loggers quiet unless explicitly set.
        "loggers": {
            "httpx": {"level": "WARNING"},
            "httpcore": {"level": "WARNING"},
            "anthropic": {"level": "WARNING"},
            "reflex": {"level": level},
        },
    }

    logging.config.dictConfig(config)  # type: ignore[arg-type]
