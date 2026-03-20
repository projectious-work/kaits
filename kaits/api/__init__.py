"""kaits REST API package.

Provides a FastAPI application factory for the decoupled REST + WebSocket API layer (BACK-070).
"""

from kaits.api.app import create_api_app

__all__ = ["create_api_app"]
