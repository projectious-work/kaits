"""OfficeViewport — Reflex wrapper for the PixiJS office floor plan canvas.

Wraps the React OfficeViewport component (OfficeViewport.js) as a Reflex
NoSSRComponent. PixiJS requires browser APIs, so it cannot be server-rendered.

Usage in a Reflex page:
    office_viewport(
        agents=DashboardState.agent_floor_positions,
        rooms=DashboardState.floor_rooms,
    )
"""

import reflex as rx


class OfficeViewport(rx.NoSSRComponent):
    """PixiJS WebGL office viewport wrapped for Reflex."""

    # Path to the JS module (relative to the component file)
    library = "./OfficeViewport.js"
    tag = "OfficeViewport"

    # Props passed from Reflex state → React component
    agents: rx.Var[list[dict[str, str]]]
    rooms: rx.Var[list[dict[str, str]]]
    width: rx.Var[str] = "100%"
    height: rx.Var[str] = "100%"

    # npm dependencies to install
    lib_dependencies = ["pixi.js@^8"]


# Convenience function matching Reflex component conventions
office_viewport = OfficeViewport.create
