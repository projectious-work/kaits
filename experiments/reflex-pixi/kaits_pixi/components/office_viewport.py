"""OfficeViewport — PixiJS office rendered via rx.html + rx.script (BACK-060 experiment).

Since Reflex's NoSSRComponent has path resolution issues with local JS files
and Vite, we use a simpler approach: rx.html renders a canvas element, and
rx.script loads the PixiJS init code inline.
"""

import reflex as rx


def office_viewport() -> rx.Component:
    """Full-screen PixiJS office viewport rendered via inline script."""
    return rx.fragment(
        # Canvas element that PixiJS will render into
        rx.el.canvas(
            id="office-canvas",
            style={
                "position": "absolute",
                "top": "0",
                "left": "0",
                "width": "100%",
                "height": "100%",
                "zIndex": "0",
            },
        ),
        # Load PixiJS from CDN and init the viewport
        rx.script(src="https://cdn.jsdelivr.net/npm/pixi.js@8/dist/pixi.min.js"),
        rx.script(
            """
(async function() {
  // Wait for PIXI to load
  if (typeof PIXI === 'undefined') {
    await new Promise(r => setTimeout(r, 500));
  }
  if (typeof PIXI === 'undefined') return;

  const canvas = document.getElementById('office-canvas');
  if (!canvas || canvas._pixiApp) return;

  const app = new PIXI.Application();
  await app.init({
    canvas: canvas,
    resizeTo: canvas.parentElement,
    background: 0x0a0e17,
    antialias: true,
    resolution: window.devicePixelRatio || 1,
    autoDensity: true,
  });
  canvas._pixiApp = app;

  const world = new PIXI.Container();
  app.stage.addChild(world);

  // Scale to fit
  function updateLayout() {
    const sw = app.screen.width;
    const sh = app.screen.height;
    const scale = Math.min(sw / 860, sh / 580) * 0.85;
    world.scale.set(scale);
    world.x = (sw - 860 * scale) / 2;
    world.y = (sh - 580 * scale) / 2;
  }
  updateLayout();
  window.addEventListener('resize', updateLayout);

  // Grid
  const grid = new PIXI.Graphics();
  grid.setStrokeStyle({ width: 0.5, color: 0x1a2535, alpha: 0.4 });
  for (let x = 0; x < 900; x += 40) grid.moveTo(x, 0).lineTo(x, 600);
  for (let y = 0; y < 600; y += 40) grid.moveTo(0, y).lineTo(900, y);
  grid.stroke();
  world.addChild(grid);

  // Rooms
  const ROOMS = [
    { label: 'DEV OFFICE', x: 60, y: 50, w: 280, h: 180 },
    { label: 'QA LAB', x: 360, y: 50, w: 200, h: 180 },
    { label: 'PM WAR ROOM', x: 580, y: 50, w: 200, h: 180 },
    { label: 'MEETING ROOM', x: 60, y: 250, w: 320, h: 140 },
    { label: 'RESEARCH LIBRARY', x: 400, y: 250, w: 200, h: 140 },
    { label: 'SERVER ROOM', x: 620, y: 250, w: 160, h: 140 },
    { label: 'BREAK ROOM', x: 60, y: 410, w: 320, h: 120 },
    { label: "MANAGER'S OFFICE", x: 400, y: 410, w: 200, h: 120 },
  ];

  const roomStyle = new PIXI.TextStyle({ fontFamily: 'monospace', fontSize: 10, fill: 0x506878, letterSpacing: 1.5 });
  for (const room of ROOMS) {
    const g = new PIXI.Graphics();
    g.roundRect(room.x, room.y, room.w, room.h, 4);
    g.fill({ color: 0x0f1826, alpha: 0.8 });
    g.roundRect(room.x, room.y, room.w, room.h, 4);
    g.stroke({ width: 1, color: 0x253040, alpha: 0.8 });
    world.addChild(g);
    const label = new PIXI.Text({ text: room.label, style: roomStyle });
    label.x = room.x + 10; label.y = room.y + 10;
    world.addChild(label);
  }

  // Agents
  const AGENTS = [
    { name: 'developer', i: 'DE', s: 'executing', c: 0x2f9e44, cx: 160, cy: 140 },
    { name: 'dev-junior', i: 'DJ', s: 'executing', c: 0x2f9e44, cx: 260, cy: 140 },
    { name: 'pm-agent', i: 'PM', s: 'planning', c: 0x4080c0, cx: 670, cy: 140 },
    { name: 'watchdog', i: 'WD', s: 'reviewing', c: 0xd08030, cx: 450, cy: 140 },
    { name: 'researcher', i: 'RE', s: 'idle', c: 0x8060c0, cx: 490, cy: 315 },
    { name: 'assistant', i: 'AS', s: 'idle', c: 0x607080, cx: 200, cy: 470 },
  ];

  const iStyle = new PIXI.TextStyle({ fontFamily: 'sans-serif', fontSize: 9, fill: 0xffffff, fontWeight: '700' });
  const nStyle = new PIXI.TextStyle({ fontFamily: 'sans-serif', fontSize: 8, fill: 0x506878 });
  const agentContainers = [];

  for (const a of AGENTS) {
    const c = new PIXI.Container();
    c.x = a.cx; c.y = a.cy;
    const glow = new PIXI.Graphics();
    glow.circle(0, 0, 16); glow.fill({ color: a.c, alpha: 0.12 });
    glow.label = 'glow';
    c.addChild(glow);
    const dot = new PIXI.Graphics();
    dot.circle(0, 0, 11); dot.fill({ color: a.c });
    dot.circle(0, 0, 11); dot.stroke({ width: 1.5, color: 0x0a0e17 });
    c.addChild(dot);
    const it = new PIXI.Text({ text: a.i, style: iStyle }); it.anchor.set(0.5); c.addChild(it);
    const nt = new PIXI.Text({ text: a.name, style: nStyle }); nt.anchor.set(0.5, 0); nt.y = 18; c.addChild(nt);
    c._status = a.s;
    world.addChild(c);
    agentContainers.push(c);
  }

  // Animate pulse
  let elapsed = 0;
  app.ticker.add((ticker) => {
    elapsed += ticker.deltaTime * 0.03;
    for (const c of agentContainers) {
      const glow = c.children.find(ch => ch.label === 'glow');
      if (!glow) continue;
      if (c._status !== 'idle') {
        glow.alpha = Math.sin(elapsed * 2) * 0.15 + 0.2;
        glow.scale.set(1 + Math.sin(elapsed * 2) * 0.08);
      } else {
        glow.alpha = 0.05;
      }
    }
  });
})();
"""
        ),
    )
