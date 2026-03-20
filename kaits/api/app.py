"""FastAPI application factory for the kaits REST API (BACK-070).

Creates a fully configured FastAPI app with CORS, all route routers, and
the WebSocket endpoint mounted under the ``/api`` prefix.
"""

import logging
from importlib.metadata import PackageNotFoundError, version

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from kaits.api import routes_agents, routes_budget, routes_events, routes_projects, routes_tasks
from kaits.api.ws import router as ws_router

logger = logging.getLogger(__name__)

try:
    _app_version = version("kaits")
except PackageNotFoundError:
    _app_version = "0.0.0"


def create_api_app(db_path: str = "kaits.db") -> FastAPI:
    """Create and configure the kaits FastAPI application.

    Args:
        db_path: Path to the SQLite database used by all route handlers.

    Returns:
        Configured FastAPI instance ready to serve.
    """
    app = FastAPI(
        title="kaits API",
        version=_app_version,
        description="REST API for the kaits AI agent orchestrator (BACK-070).",
    )

    # CORS — allow all origins in dev; tighten in production via environment config
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Store db_path on app.state so route handlers can access it via request.app.state.db_path
    app.state.db_path = db_path

    # Register REST routers under /api
    api_prefix = "/api"
    app.include_router(routes_agents.router, prefix=api_prefix)
    app.include_router(routes_tasks.router, prefix=api_prefix)
    app.include_router(routes_projects.router, prefix=api_prefix)
    app.include_router(routes_events.router, prefix=api_prefix)
    app.include_router(routes_budget.router, prefix=api_prefix)

    # WebSocket endpoint (no /api prefix — standard WS path)
    app.include_router(ws_router)

    logger.info("kaits API app created (db_path=%s)", db_path)
    return app
