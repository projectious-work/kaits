"""OfficeViewport — PixiJS office rendered via rx.el.canvas + rx.script."""

import reflex as rx


def office_viewport() -> rx.Component:
    """Full-screen PixiJS office viewport rendered via inline script."""
    return rx.fragment(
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
        rx.script(src="https://cdnjs.cloudflare.com/ajax/libs/pixi.js/7.4.2/pixi.min.js"),
        rx.script("""
(async function() {
  for (let i = 0; i < 30; i++) {
    if (typeof PIXI !== 'undefined') break;
    await new Promise(r => setTimeout(r, 200));
  }
  if (typeof PIXI === 'undefined') { console.error('PIXI not loaded'); return; }
  const canvas = document.getElementById('office-canvas');
  if (!canvas || canvas._pixiApp) return;

  const app = new PIXI.Application({
    view: canvas,
    resizeTo: canvas.parentElement,
    backgroundColor: 0x0a0e17,
    antialias: true,
    resolution: window.devicePixelRatio || 1,
    autoDensity: true,
  });
  canvas._pixiApp = app;

  const world = new PIXI.Container();
  app.stage.addChild(world);

  function updateLayout() {
    const sw = app.screen.width, sh = app.screen.height;
    const scale = Math.min(sw / 860, sh / 580) * 0.85;
    world.scale.set(scale);
    world.x = (sw - 860 * scale) / 2;
    world.y = (sh - 580 * scale) / 2;
  }
  updateLayout();
  window.addEventListener('resize', updateLayout);

  // Grid
  const grid = new PIXI.Graphics();
  grid.lineStyle(0.5, 0x1a2535, 0.4);
  for (let x = 0; x < 900; x += 40) { grid.moveTo(x, 0); grid.lineTo(x, 600); }
  for (let y = 0; y < 600; y += 40) { grid.moveTo(0, y); grid.lineTo(900, y); }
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
    g.beginFill(0x0f1826, 0.8);
    g.lineStyle(1, 0x253040, 0.8);
    g.drawRoundedRect(room.x, room.y, room.w, room.h, 4);
    g.endFill();
    world.addChild(g);
    const label = new PIXI.Text(room.label, roomStyle);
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
  const agentCs = [];

  for (const a of AGENTS) {
    const c = new PIXI.Container();
    c.x = a.cx; c.y = a.cy;
    // Multi-layer glow for richer effect
    const glow = new PIXI.Container();
    glow._isGlow = true;
    const g3 = new PIXI.Graphics();
    g3.beginFill(a.c, 0.04); g3.drawCircle(0, 0, 28); g3.endFill();
    glow.addChild(g3);
    const g2 = new PIXI.Graphics();
    g2.beginFill(a.c, 0.08); g2.drawCircle(0, 0, 20); g2.endFill();
    glow.addChild(g2);
    const g1 = new PIXI.Graphics();
    g1.beginFill(a.c, 0.15); g1.drawCircle(0, 0, 15); g1.endFill();
    glow.addChild(g1);
    c.addChild(glow);
    const dot = new PIXI.Graphics();
    dot.beginFill(a.c); dot.drawCircle(0, 0, 11); dot.endFill();
    dot.lineStyle(1.5, 0x0a0e17); dot.drawCircle(0, 0, 11);
    c.addChild(dot);
    const it = new PIXI.Text(a.i, iStyle); it.anchor.set(0.5); c.addChild(it);
    const nt = new PIXI.Text(a.name, nStyle); nt.anchor.set(0.5, 0); nt.y = 18; c.addChild(nt);
    c._status = a.s;
    world.addChild(c);
    agentCs.push(c);
  }

  // Pulse animation
  let elapsed = 0;
  app.ticker.add((delta) => {
    elapsed += delta * 0.03;
    for (const c of agentCs) {
      const glow = c.children.find(ch => ch._isGlow);
      if (!glow) continue;
      if (c._status !== 'idle') {
        glow.alpha = Math.sin(elapsed * 2) * 0.15 + 0.2;
        glow.scale.set(1 + Math.sin(elapsed * 2) * 0.08);
      } else { glow.alpha = 0.05; }
    }
  });
})();
"""),
    )
