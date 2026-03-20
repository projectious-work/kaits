"""Virtual office floor plan — PixiJS WebGL canvas with agent dots in rooms (BACK-069)."""

import reflex as rx

from kaits.state.dashboard import DashboardState

# ---------------------------------------------------------------------------
# PixiJS v8 inline JavaScript
# ---------------------------------------------------------------------------

_PIXI_INIT = """
// Define the office-floorplan init as a global function (called by observer below)
window._initOfficeFloorplan = async function () {
  // Wait for PIXI v8 to be available
  for (let i = 0; i < 50; i++) {
    if (typeof PIXI !== 'undefined') break;
    await new Promise(function (r) { return setTimeout(r, 100); });
  }
  if (typeof PIXI === 'undefined') {
    console.error('[office-floorplan] PIXI not loaded after 5s');
    return;
  }

  var canvas = document.getElementById('office-canvas');
  if (!canvas) return;
  // Guard against double-init on the *same* canvas element
  if (window._officePixiCanvas === canvas) return;
  // Destroy previous app if canvas was re-mounted (React unmount/remount cycle)
  if (window._officePixiApp) {
    try { window._officePixiApp.destroy(true); } catch(e) {}
    window._officePixiApp = null;
    window._officePixiCanvas = null;
  }

  var app = new PIXI.Application();
  await app.init({
    canvas: canvas,
    width: canvas.clientWidth || 720,
    height: canvas.clientHeight || 480,
    background: 0x0a0e17,
    antialias: true,
    resolution: window.devicePixelRatio || 1,
    autoDensity: true,
  });
  window._officePixiApp = app;
  window._officePixiCanvas = canvas;

  var world = new PIXI.Container();
  app.stage.addChild(world);

  // -------------------------------------------------------------------------
  // Layout — scale world coords (860x580) to fit canvas
  // -------------------------------------------------------------------------

  function updateLayout() {
    var sw = app.screen.width;
    var sh = app.screen.height;
    var scale = Math.min(sw / 860, sh / 580) * 0.85;
    world.scale.set(scale);
    world.x = (sw - 860 * scale) / 2;
    world.y = (sh - 580 * scale) / 2;
  }

  // -------------------------------------------------------------------------
  // Static grid (drawn once)
  // -------------------------------------------------------------------------

  var grid = new PIXI.Graphics();
  grid.setStrokeStyle({ width: 0.5, color: 0x1a2535, alpha: 0.4 });
  for (var gx = 0; gx < 900; gx += 40) { grid.moveTo(gx, 0); grid.lineTo(gx, 600); }
  for (var gy = 0; gy < 600; gy += 40) { grid.moveTo(0, gy); grid.lineTo(900, gy); }
  grid.stroke();
  world.addChild(grid);

  updateLayout();

  // -------------------------------------------------------------------------
  // Data bridge — read JSON from hidden div attributes
  // -------------------------------------------------------------------------

  function readData() {
    var el = document.getElementById('pixi-data');
    if (!el) return { rooms: [], agents: [] };
    try {
      return {
        rooms: JSON.parse(el.getAttribute('data-rooms') || '[]'),
        agents: JSON.parse(el.getAttribute('data-agents') || '[]'),
      };
    } catch (e) {
      console.error('[office-floorplan] data parse error', e);
      return { rooms: [], agents: [] };
    }
  }

  // -------------------------------------------------------------------------
  // Render — rooms + agents (re-runs on data change)
  // -------------------------------------------------------------------------

  var agentContainers = [];

  var roomLabelStyle = new PIXI.TextStyle({
    fontFamily: 'monospace',
    fontSize: 10,
    fill: 0x506878,
    letterSpacing: 1.5,
  });
  var initialsStyle = new PIXI.TextStyle({
    fontFamily: 'sans-serif',
    fontSize: 9,
    fill: 0xffffff,
    fontWeight: '700',
  });
  var nameStyle = new PIXI.TextStyle({
    fontFamily: 'sans-serif',
    fontSize: 8,
    fill: 0x506878,
  });

  function parseColor(hex) {
    // Accepts "#2f9e44" or "0x2f9e44" or integer
    if (typeof hex === 'number') return hex;
    if (typeof hex === 'string') {
      var cleaned = hex.replace('#', '').replace('0x', '').replace('0X', '');
      return parseInt(cleaned, 16);
    }
    return 0x495057;
  }

  function render() {
    // Remove all world children except grid (index 0)
    while (world.children.length > 1) {
      world.removeChildAt(world.children.length - 1);
    }
    agentContainers = [];

    var data = readData();

    // --- Draw rooms ---
    for (var ri = 0; ri < data.rooms.length; ri++) {
      var room = data.rooms[ri];
      var rx_ = parseInt(room.x, 10);
      var ry_ = parseInt(room.y, 10);
      var rw  = parseInt(room.w, 10);
      var rh  = parseInt(room.h, 10);

      var rg = new PIXI.Graphics();
      rg.roundRect(rx_, ry_, rw, rh, 4).fill({ color: 0x0f1826, alpha: 0.8 });
      rg.roundRect(rx_, ry_, rw, rh, 4).stroke({ width: 1, color: 0x253040, alpha: 0.8 });
      world.addChild(rg);

      var label = new PIXI.Text({ text: room.label, style: roomLabelStyle });
      label.x = rx_ + 10;
      label.y = ry_ + 10;
      world.addChild(label);
    }

    // --- Draw agents ---
    for (var ai = 0; ai < data.agents.length; ai++) {
      var agent = data.agents[ai];
      var ax = parseInt(agent.x, 10);
      var ay = parseInt(agent.y, 10);
      var colorNum = parseColor(agent.color);
      var status = agent.status || 'idle';
      var availability = agent.availability || 'available';
      var cooldownPct = parseFloat(agent.cooldown_pct || '0');

      var c = new PIXI.Container();
      c.x = ax;
      c.y = ay;
      c._status = status;
      c._availability = availability;

      // Multi-layer glow — dim for resting, normal for others
      var glowAlphaScale = (availability === 'resting') ? 0.4 : 1.0;
      var glowCont = new PIXI.Container();
      glowCont._isGlow = true;

      var g3 = new PIXI.Graphics();
      g3.circle(0, 0, 28).fill({ color: colorNum, alpha: 0.04 * glowAlphaScale });
      glowCont.addChild(g3);

      var g2 = new PIXI.Graphics();
      g2.circle(0, 0, 20).fill({ color: colorNum, alpha: 0.08 * glowAlphaScale });
      glowCont.addChild(g2);

      var g1 = new PIXI.Graphics();
      g1.circle(0, 0, 15).fill({ color: colorNum, alpha: 0.15 * glowAlphaScale });
      glowCont.addChild(g1);

      c.addChild(glowCont);

      // Main dot with border — reduced alpha for resting/returning
      var dotAlpha = (availability === 'resting') ? 0.45 : (availability === 'returning') ? 0.7 : 1.0;
      var dot = new PIXI.Graphics();
      dot.circle(0, 0, 11).fill({ color: colorNum, alpha: dotAlpha });
      dot.circle(0, 0, 11).stroke({ width: 1.5, color: 0x0a0e17 });
      c.addChild(dot);

      // Cooldown arc for returning/resting states — Dispatch-style draining green ring
      if ((availability === 'returning' || availability === 'resting') && cooldownPct > 0) {
        var arcG = new PIXI.Graphics();
        var arcColor = 0x2f9e44; // green — matches Dispatch cooldown meter
        var arcRadius = 15;
        var startAngle = -Math.PI / 2; // top of circle
        var endAngle = startAngle + (2 * Math.PI * cooldownPct);
        arcG.setStrokeStyle({ width: 2, color: arcColor, alpha: 0.85 });
        arcG.arc(0, 0, arcRadius, startAngle, endAngle);
        arcG.stroke();
        c.addChild(arcG);
        c._arcGraphics = arcG;
        c._cooldownPct = cooldownPct;
      }

      // Initials
      var initText = new PIXI.Text({ text: agent.initials || '??', style: initialsStyle });
      initText.anchor.set(0.5);
      c.addChild(initText);

      // Name label below dot
      var nameText = new PIXI.Text({ text: agent.name || '', style: nameStyle });
      nameText.anchor.set(0.5, 0);
      nameText.y = 18;
      c.addChild(nameText);

      world.addChild(c);
      agentContainers.push(c);
    }
  }

  render();

  // -------------------------------------------------------------------------
  // MutationObserver — re-render when Reflex updates data attributes
  // -------------------------------------------------------------------------

  var dataEl = document.getElementById('pixi-data');
  if (dataEl) {
    new MutationObserver(function () { render(); }).observe(dataEl, { attributes: true });
  }

  // -------------------------------------------------------------------------
  // Pulse animation ticker
  // -------------------------------------------------------------------------

  var elapsed = 0;
  app.ticker.add(function (ticker) {
    elapsed += ticker.deltaTime * 0.03;
    for (var ci = 0; ci < agentContainers.length; ci++) {
      var cont = agentContainers[ci];
      var glowC = null;
      for (var gi = 0; gi < cont.children.length; gi++) {
        if (cont.children[gi]._isGlow) { glowC = cont.children[gi]; break; }
      }
      if (!glowC) continue;
      var av = cont._availability || 'available';
      if (av === 'busy') {
        // Pulsing glow — active work
        glowC.alpha = Math.sin(elapsed * 2) * 0.15 + 0.2;
        glowC.scale.set(1 + Math.sin(elapsed * 2) * 0.08);
      } else if (av === 'returning') {
        // Fading / slow fade animation
        glowC.alpha = Math.sin(elapsed * 0.8) * 0.06 + 0.08;
        glowC.scale.set(1.0);
      } else if (av === 'resting') {
        // Dim static — cooldown
        glowC.alpha = 0.03;
        glowC.scale.set(1.0);
      } else {
        // available — subtle static glow
        glowC.alpha = 0.05;
        glowC.scale.set(1.0);
      }
    }
  });

  // Refit on window resize
  window.addEventListener('resize', function () {
    var w = canvas.clientWidth || 720;
    var h = canvas.clientHeight || 480;
    app.renderer.resize(w, h);
    updateLayout();
  });
};

// Run now if canvas already exists
window._initOfficeFloorplan();

// Observe DOM for canvas appearing (handles React remount after view toggle)
if (!window._officeFloorplanObserver) {
  window._officeFloorplanObserver = new MutationObserver(function () {
    var canvas = document.getElementById('office-canvas');
    if (canvas && window._officePixiCanvas !== canvas) {
      window._initOfficeFloorplan();
    }
  });
  window._officeFloorplanObserver.observe(document.body, { childList: true, subtree: true });
}
"""

# ---------------------------------------------------------------------------
# Status legend colors (rendered as Reflex elements — simpler than PixiJS text)
# ---------------------------------------------------------------------------

_LEGEND = [
    ("available", "#495057", "Available"),
    ("busy", "#2f9e44", "Busy"),
    ("returning", "#e8590c", "Returning"),
    ("resting", "#495057", "Resting"),
]


def _legend_item(color: str, label: str) -> rx.Component:
    """Single colored dot + label for the legend."""
    return rx.flex(
        rx.box(
            width="8px",
            height="8px",
            border_radius="50%",
            background_color=color,
            flex_shrink="0",
        ),
        rx.text(label, size="1", color="var(--gray-10)"),
        align="center",
        gap="4px",
    )


def office_floorplan_view() -> rx.Component:
    """PixiJS WebGL floor plan with named rooms, agent dots, and pulse animation."""
    return rx.box(
        # Hidden data bridge div — Reflex keeps data-rooms / data-agents in sync
        rx.el.div(
            id="pixi-data",
            data_rooms=DashboardState.floor_rooms_json,
            data_agents=DashboardState.agent_floor_positions_json,
            style={"display": "none"},
        ),
        # WebGL canvas
        rx.el.canvas(
            id="office-canvas",
            style={"width": "100%", "height": "480px", "display": "block"},
        ),
        # PixiJS v8 library — loaded once globally
        rx.script(src="/pixi.min.js"),
        rx.script(_PIXI_INIT),
        # Legend overlay
        rx.flex(
            *[_legend_item(color, label) for _, color, label in _LEGEND],
            gap="16px",
            padding="8px 12px",
            background="rgba(10, 14, 23, 0.7)",
            border_radius="4px",
            margin_top="8px",
        ),
        width="100%",
    )
