/**
 * OfficeViewport — PixiJS WebGL canvas wrapped as a React component
 * for use inside Reflex via rx.NoSSRComponent.
 *
 * Props (passed from Reflex Python state):
 *   agents: [{name, initials, status, color, cx, cy, task}, ...]
 *   rooms:  [{id, label, x, y, w, h}, ...]
 */

import React, { useEffect, useRef } from "react";
import { Application, Graphics, Text, TextStyle, Container } from "pixi.js";

const ROOM_LABEL_STYLE = new TextStyle({
  fontFamily: "monospace",
  fontSize: 10,
  fill: 0x506878,
  letterSpacing: 1.5,
});

const INITIALS_STYLE = new TextStyle({
  fontFamily: "sans-serif",
  fontSize: 9,
  fill: 0xffffff,
  fontWeight: "700",
});

const NAME_STYLE = new TextStyle({
  fontFamily: "sans-serif",
  fontSize: 8,
  fill: 0x506878,
});

const DEFAULT_ROOMS = [
  { id: "dev", label: "DEV OFFICE", x: 60, y: 50, w: 280, h: 180 },
  { id: "qa", label: "QA LAB", x: 360, y: 50, w: 200, h: 180 },
  { id: "pm", label: "PM WAR ROOM", x: 580, y: 50, w: 200, h: 180 },
  { id: "meeting", label: "MEETING ROOM", x: 60, y: 250, w: 320, h: 140 },
  { id: "library", label: "RESEARCH LIBRARY", x: 400, y: 250, w: 200, h: 140 },
  { id: "server", label: "SERVER ROOM", x: 620, y: 250, w: 160, h: 140 },
  { id: "break", label: "BREAK ROOM", x: 60, y: 410, w: 320, h: 120 },
  { id: "manager", label: "MANAGER'S OFFICE", x: 400, y: 410, w: 200, h: 120 },
];

const DEFAULT_AGENTS = [
  { name: "developer", initials: "DE", status: "executing", color: "0x2f9e44", cx: 160, cy: 140, task: "BACK-060" },
  { name: "pm-agent", initials: "PM", status: "planning", color: "0x4080c0", cx: 670, cy: 140, task: "briefings" },
  { name: "watchdog", initials: "WD", status: "reviewing", color: "0xd08030", cx: 450, cy: 140, task: "/release" },
  { name: "researcher", initials: "RE", status: "idle", color: "0x8060c0", cx: 490, cy: 315, task: "" },
  { name: "assistant", initials: "AS", status: "idle", color: "0x607080", cx: 200, cy: 470, task: "" },
];

export function OfficeViewport({ agents, rooms, width, height }) {
  const canvasRef = useRef(null);
  const appRef = useRef(null);

  const agentData = agents && agents.length > 0 ? agents : DEFAULT_AGENTS;
  const roomData = rooms && rooms.length > 0 ? rooms : DEFAULT_ROOMS;

  useEffect(() => {
    if (!canvasRef.current) return;

    let app;
    const init = async () => {
      app = new Application();
      await app.init({
        canvas: canvasRef.current,
        width: width || canvasRef.current.parentElement.clientWidth,
        height: height || canvasRef.current.parentElement.clientHeight,
        background: 0x0a0e17,
        antialias: true,
        resolution: window.devicePixelRatio || 1,
        autoDensity: true,
      });
      appRef.current = app;

      const world = new Container();
      app.stage.addChild(world);

      // Scale to fit
      const sw = app.screen.width;
      const sh = app.screen.height;
      const scale = Math.min(sw / 860, sh / 580) * 0.9;
      world.scale.set(scale);
      world.x = (sw - 860 * scale) / 2;
      world.y = (sh - 580 * scale) / 2;

      // Grid
      const grid = new Graphics();
      grid.setStrokeStyle({ width: 0.5, color: 0x1a2535, alpha: 0.4 });
      for (let x = 0; x < 900; x += 40) grid.moveTo(x, 0).lineTo(x, 600);
      for (let y = 0; y < 600; y += 40) grid.moveTo(0, y).lineTo(900, y);
      grid.stroke();
      world.addChild(grid);

      // Rooms
      for (const room of roomData) {
        const g = new Graphics();
        g.roundRect(room.x, room.y, room.w, room.h, 4);
        g.fill({ color: 0x0f1826, alpha: 0.8 });
        g.roundRect(room.x, room.y, room.w, room.h, 4);
        g.stroke({ width: 1, color: 0x253040, alpha: 0.8 });
        world.addChild(g);

        const label = new Text({ text: room.label, style: ROOM_LABEL_STYLE });
        label.x = room.x + 10;
        label.y = room.y + 10;
        world.addChild(label);
      }

      // Agents
      const agentContainers = [];
      for (const agent of agentData) {
        const c = new Container();
        c.x = agent.cx;
        c.y = agent.cy;

        const colorNum = typeof agent.color === "string" ? parseInt(agent.color) : agent.color;

        const glow = new Graphics();
        glow.circle(0, 0, 16);
        glow.fill({ color: colorNum, alpha: 0.12 });
        glow.name = "glow";
        c.addChild(glow);

        const dot = new Graphics();
        dot.circle(0, 0, 11);
        dot.fill({ color: colorNum });
        dot.circle(0, 0, 11);
        dot.stroke({ width: 1.5, color: 0x0a0e17 });
        c.addChild(dot);

        const initText = new Text({ text: agent.initials, style: INITIALS_STYLE });
        initText.anchor.set(0.5);
        c.addChild(initText);

        const nameText = new Text({ text: agent.name, style: NAME_STYLE });
        nameText.anchor.set(0.5, 0);
        nameText.y = 18;
        c.addChild(nameText);

        c._status = agent.status;
        world.addChild(c);
        agentContainers.push(c);
      }

      // Animate
      let elapsed = 0;
      app.ticker.add((ticker) => {
        elapsed += ticker.deltaTime * 0.03;
        for (const c of agentContainers) {
          const glow = c.getChildByName("glow");
          if (!glow) continue;
          if (c._status !== "idle") {
            glow.alpha = Math.sin(elapsed * 2) * 0.15 + 0.2;
            glow.scale.set(1 + Math.sin(elapsed * 2) * 0.08);
          } else {
            glow.alpha = 0.05;
          }
        }
      });
    };

    init();
    return () => { if (appRef.current) appRef.current.destroy(true); };
  }, [agentData, roomData]);

  return (
    <canvas
      ref={canvasRef}
      style={{
        width: "100%",
        height: "100%",
        position: "absolute",
        top: 0,
        left: 0,
      }}
    />
  );
}
