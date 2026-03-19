import React, { useEffect, useRef, useState } from 'react';
import { Application, Graphics, Text, TextStyle, Container } from 'pixi.js';

// ---------------------------------------------------------------------------
// Mock data
// ---------------------------------------------------------------------------

const ROOMS = [
  { id: 'dev', label: 'DEV OFFICE', x: 60, y: 50, w: 280, h: 180 },
  { id: 'qa', label: 'QA LAB', x: 360, y: 50, w: 200, h: 180 },
  { id: 'pm', label: 'PM WAR ROOM', x: 580, y: 50, w: 200, h: 180 },
  { id: 'meeting', label: 'MEETING ROOM', x: 60, y: 250, w: 320, h: 140 },
  { id: 'library', label: 'RESEARCH LIBRARY', x: 400, y: 250, w: 200, h: 140 },
  { id: 'server', label: 'SERVER ROOM', x: 620, y: 250, w: 160, h: 140 },
  { id: 'break', label: 'BREAK ROOM', x: 60, y: 410, w: 320, h: 120 },
  { id: 'manager', label: "MANAGER'S OFFICE", x: 400, y: 410, w: 200, h: 120 },
];

const AGENTS = [
  { name: 'developer', initials: 'DE', status: 'executing', color: 0x2f9e44, cx: 160, cy: 140, task: 'BACK-060' },
  { name: 'dev-junior', initials: 'DJ', status: 'executing', color: 0x2f9e44, cx: 260, cy: 140, task: 'BACK-063' },
  { name: 'pm-agent', initials: 'PM', status: 'planning', color: 0x4080c0, cx: 670, cy: 140, task: 'briefings' },
  { name: 'watchdog', initials: 'WD', status: 'reviewing', color: 0xd08030, cx: 450, cy: 140, task: '/release' },
  { name: 'researcher', initials: 'RE', status: 'researching', color: 0x8060c0, cx: 490, cy: 315, task: 'BACK-068' },
  { name: 'qa-lead', initials: 'QA', status: 'idle', color: 0x607080, cx: 450, cy: 140, task: '' },
  { name: 'assistant', initials: 'AS', status: 'idle', color: 0x607080, cx: 200, cy: 470, task: '' },
];

const EVENTS = [
  { time: '22:15', agent: 'Developer', summary: 'completed BACK-068 channel research', color: '#40a060' },
  { time: '22:13', agent: 'Watchdog', summary: 'fired /release trigger — step 3/5', color: '#d08030' },
  { time: '22:10', agent: 'PM', summary: 'created 3 task briefings for v0.6', color: '#4080c0' },
  { time: '22:08', agent: 'Developer', summary: 'handed off BACK-065 to QA review', color: '#8060c0' },
  { time: '22:05', agent: 'Heartbeat', summary: 'tick #47 — all agents OK', color: '#607080' },
  { time: '22:02', agent: 'Researcher', summary: 'started BACK-068 security spike', color: '#8060c0' },
  { time: '21:58', agent: 'Assistant', summary: 'assigned BACK-063 to dev-junior', color: '#4080c0' },
];

// ---------------------------------------------------------------------------
// PixiJS Office Viewport
// ---------------------------------------------------------------------------

function OfficeViewport() {
  const canvasRef = useRef(null);
  const appRef = useRef(null);

  useEffect(() => {
    if (!canvasRef.current) return;

    let app;
    const init = async () => {
      app = new Application();
      await app.init({
        canvas: canvasRef.current,
        resizeTo: canvasRef.current.parentElement,
        background: 0x0a0e17,
        antialias: true,
        resolution: window.devicePixelRatio || 1,
        autoDensity: true,
      });
      appRef.current = app;

      const world = new Container();
      app.stage.addChild(world);

      // Center and scale the office
      const updateLayout = () => {
        const sw = app.screen.width;
        const sh = app.screen.height;
        const scale = Math.min(sw / 860, sh / 580) * 0.85;
        world.scale.set(scale);
        world.x = (sw - 860 * scale) / 2;
        world.y = (sh - 580 * scale) / 2;
      };
      updateLayout();
      window.addEventListener('resize', updateLayout);

      // Draw grid lines (subtle background texture)
      const grid = new Graphics();
      grid.setStrokeStyle({ width: 0.5, color: 0x1a2535, alpha: 0.5 });
      for (let x = 0; x < 900; x += 40) {
        grid.moveTo(x, 0).lineTo(x, 600);
      }
      for (let y = 0; y < 600; y += 40) {
        grid.moveTo(0, y).lineTo(900, y);
      }
      grid.stroke();
      world.addChild(grid);

      // Draw rooms
      const roomLabelStyle = new TextStyle({
        fontFamily: 'JetBrains Mono, monospace',
        fontSize: 10,
        fill: 0x506878,
        letterSpacing: 1.5,
      });

      for (const room of ROOMS) {
        const g = new Graphics();
        // Room fill
        g.roundRect(room.x, room.y, room.w, room.h, 4);
        g.fill({ color: 0x0f1826, alpha: 0.8 });
        // Room border
        g.roundRect(room.x, room.y, room.w, room.h, 4);
        g.stroke({ width: 1, color: 0x253040, alpha: 0.8 });
        world.addChild(g);

        // Room label
        const label = new Text({ text: room.label, style: roomLabelStyle });
        label.x = room.x + 10;
        label.y = room.y + 10;
        world.addChild(label);

        // Desk shapes (subtle furniture)
        const desks = new Graphics();
        const deskCount = Math.floor(room.w / 80);
        for (let i = 0; i < deskCount && i < 3; i++) {
          const dx = room.x + 30 + i * 80;
          const dy = room.y + room.h - 50;
          desks.roundRect(dx, dy, 40, 20, 2);
          desks.fill({ color: 0x182030, alpha: 0.6 });
          desks.roundRect(dx, dy, 40, 20, 2);
          desks.stroke({ width: 0.5, color: 0x253545 });
        }
        world.addChild(desks);
      }

      // Draw agents
      const initialsStyle = new TextStyle({
        fontFamily: 'Inter, sans-serif',
        fontSize: 9,
        fill: 0xffffff,
        fontWeight: '700',
      });
      const nameStyle = new TextStyle({
        fontFamily: 'Inter, sans-serif',
        fontSize: 8,
        fill: 0x506878,
      });
      const taskStyle = new TextStyle({
        fontFamily: 'JetBrains Mono, monospace',
        fontSize: 7,
        fill: 0x405060,
      });

      const agentContainers = [];

      for (const agent of AGENTS) {
        const container = new Container();
        container.x = agent.cx;
        container.y = agent.cy;

        // Outer glow ring
        const glow = new Graphics();
        glow.circle(0, 0, 16);
        glow.fill({ color: agent.color, alpha: 0.12 });
        glow.name = 'glow';
        container.addChild(glow);

        // Main dot
        const dot = new Graphics();
        dot.circle(0, 0, 11);
        dot.fill({ color: agent.color });
        dot.circle(0, 0, 11);
        dot.stroke({ width: 1.5, color: 0x0a0e17 });
        container.addChild(dot);

        // Initials
        const initText = new Text({ text: agent.initials, style: initialsStyle });
        initText.anchor.set(0.5);
        container.addChild(initText);

        // Name below
        const nameText = new Text({ text: agent.name, style: nameStyle });
        nameText.anchor.set(0.5, 0);
        nameText.y = 18;
        container.addChild(nameText);

        // Task label
        if (agent.task) {
          const taskText = new Text({ text: agent.task, style: taskStyle });
          taskText.anchor.set(0.5, 0);
          taskText.y = 30;
          container.addChild(taskText);
        }

        container._agentData = agent;
        world.addChild(container);
        agentContainers.push(container);
      }

      // Animation: pulse glow on active agents
      let elapsed = 0;
      app.ticker.add((ticker) => {
        elapsed += ticker.deltaTime * 0.03;
        for (const c of agentContainers) {
          const glow = c.getChildByName('glow');
          if (!glow) continue;
          const status = c._agentData.status;
          if (status === 'executing' || status === 'reviewing' || status === 'planning' || status === 'researching') {
            const pulse = Math.sin(elapsed * 2) * 0.15 + 0.2;
            glow.alpha = pulse;
            glow.scale.set(1 + Math.sin(elapsed * 2) * 0.08);
          } else {
            glow.alpha = 0.05;
          }
        }
      });

      // Legend
      const legendY = 555;
      const legends = [
        { color: 0x2f9e44, label: 'Executing' },
        { color: 0x4080c0, label: 'Planning' },
        { color: 0xd08030, label: 'Reviewing' },
        { color: 0x8060c0, label: 'Research' },
        { color: 0x607080, label: 'Idle' },
      ];
      let lx = 60;
      const legendStyle = new TextStyle({ fontFamily: 'Inter, sans-serif', fontSize: 9, fill: 0x506878 });
      for (const l of legends) {
        const dot = new Graphics();
        dot.circle(lx, legendY, 4);
        dot.fill({ color: l.color });
        world.addChild(dot);
        const t = new Text({ text: l.label, style: legendStyle });
        t.x = lx + 8;
        t.y = legendY - 5;
        world.addChild(t);
        lx += 80;
      }
    };

    init();
    return () => {
      if (appRef.current) appRef.current.destroy(true);
    };
  }, []);

  return <canvas ref={canvasRef} className="viewport-canvas" />;
}

// ---------------------------------------------------------------------------
// Overlay panels (pure React/CSS)
// ---------------------------------------------------------------------------

function KpiCard({ label, value, color }) {
  return (
    <div className="kpi-card">
      <div className="kpi-label">{label}</div>
      <div className="kpi-value" style={{ color }}>{value}</div>
    </div>
  );
}

function TopBar() {
  return (
    <div className="overlay top-bar">
      <span className="logo">kaits</span>
      <span className="logo-sub">Virtual Company HQ</span>
      <div className="kpi-row">
        <KpiCard label="Agents" value="7" color="var(--accent-blue)" />
        <KpiCard label="Active" value="4" color="var(--accent-blue)" />
        <KpiCard label="Done" value="12" color="var(--accent-green)" />
        <KpiCard label="Review" value="1" color="var(--accent-orange)" />
        <KpiCard label="Health" value="OK" color="var(--accent-green)" />
        <KpiCard label="Cost" value="$0.42" color="var(--accent-purple)" />
      </div>
    </div>
  );
}

function LeftPanel() {
  const [activeNav, setActiveNav] = useState(0);
  const navItems = [
    { icon: '◉', label: 'Dashboard' },
    { icon: '💬', label: 'Chat' },
    { icon: '☰', label: 'Tasks' },
    { icon: '▦', label: 'Projects' },
    { icon: '⚙', label: 'Settings' },
  ];

  return (
    <div className="overlay left-panel">
      <div className="section-label">Navigation</div>
      {navItems.map((item, i) => (
        <div
          key={i}
          className={`nav-item ${i === activeNav ? 'active' : ''}`}
          onClick={() => setActiveNav(i)}
        >
          <span>{item.icon}</span>
          <span>{item.label}</span>
        </div>
      ))}
      <div className="divider" />
      <div className="section-label">Agent Status</div>
      {AGENTS.map((agent) => (
        <div key={agent.name} className="agent-row">
          <div
            className="status-dot"
            style={{ backgroundColor: `#${agent.color.toString(16).padStart(6, '0')}`, color: `#${agent.color.toString(16).padStart(6, '0')}` }}
          />
          <div>
            <div className="agent-name">{agent.name}</div>
            <div className="agent-detail">{agent.task || agent.status}</div>
          </div>
        </div>
      ))}
    </div>
  );
}

function RightPanel() {
  return (
    <div className="overlay right-panel">
      <div className="section-label">Live Activity</div>
      {EVENTS.map((event, i) => (
        <div key={i} className="feed-row">
          <div className="feed-bar" style={{ backgroundColor: event.color }} />
          <div>
            <div>
              <span className="feed-time">{event.time}</span>{' '}
              <span className="feed-agent">{event.agent}</span>
            </div>
            <div className="feed-summary">{event.summary}</div>
          </div>
        </div>
      ))}
      <div className="divider" style={{ margin: '8px 0' }} />
      <div className="section-label">Triggers</div>
      <div className="trigger-row">
        <span className="trigger-name" style={{ color: 'var(--accent-orange)' }}>/release</span>
        <span className="trigger-badge running">3/5</span>
      </div>
      <div className="trigger-row">
        <span className="trigger-name" style={{ color: 'var(--accent-green)' }}>/quality-gate</span>
        <span className="trigger-badge pass">PASS</span>
      </div>
    </div>
  );
}

function BottomBar() {
  return (
    <div className="overlay bottom-bar">
      <span className="status-item accent">▶ 1x &nbsp;|&nbsp; Tick #47</span>
      <span className="status-item">Queue: 3 &nbsp;|&nbsp; Avg wait: 45s</span>
      <span className="status-item">Cost: $0.42/session</span>
      <span className="status-item good">● All agents OK</span>
    </div>
  );
}

// ---------------------------------------------------------------------------
// App
// ---------------------------------------------------------------------------

export default function App() {
  return (
    <>
      <OfficeViewport />
      <TopBar />
      <LeftPanel />
      <RightPanel />
      <BottomBar />
    </>
  );
}
