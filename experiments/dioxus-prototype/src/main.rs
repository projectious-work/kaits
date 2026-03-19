//! kaits-ui — Dioxus prototype for the game-like company simulation UI.
//!
//! Layout: Cities:Skylines pattern — full-screen office viewport (SVG)
//! with overlay panels (KPIs, activity feed, agent status) at the edges.

use dioxus::prelude::*;

fn main() {
    dioxus::launch(app);
}

// ---------------------------------------------------------------------------
// Mock data (no backend, just static state for look & feel)
// ---------------------------------------------------------------------------

#[derive(Clone, PartialEq)]
struct Agent {
    name: &'static str,
    initials: &'static str,
    role: &'static str,
    department: &'static str,
    status: &'static str, // "executing", "idle", "reviewing"
    room: &'static str,
    cx: f32,
    cy: f32,
    color: &'static str,
}

#[derive(Clone, PartialEq)]
struct Room {
    id: &'static str,
    label: &'static str,
    x: f32,
    y: f32,
    w: f32,
    h: f32,
}

#[derive(Clone, PartialEq)]
struct ActivityEvent {
    time: &'static str,
    agent: &'static str,
    summary: &'static str,
    color: &'static str,
}

fn mock_rooms() -> Vec<Room> {
    vec![
        Room { id: "dev", label: "DEV OFFICE", x: 40.0, y: 40.0, w: 220.0, h: 150.0 },
        Room { id: "qa", label: "QA LAB", x: 280.0, y: 40.0, w: 160.0, h: 150.0 },
        Room { id: "pm", label: "PM WAR ROOM", x: 460.0, y: 40.0, w: 160.0, h: 150.0 },
        Room { id: "meeting", label: "MEETING ROOM", x: 40.0, y: 210.0, w: 260.0, h: 120.0 },
        Room { id: "library", label: "RESEARCH LIBRARY", x: 320.0, y: 210.0, w: 160.0, h: 120.0 },
        Room { id: "server", label: "SERVER ROOM", x: 500.0, y: 210.0, w: 120.0, h: 120.0 },
        Room { id: "break", label: "BREAK ROOM", x: 40.0, y: 350.0, w: 260.0, h: 100.0 },
        Room { id: "manager", label: "MANAGER'S OFFICE", x: 320.0, y: 350.0, w: 160.0, h: 100.0 },
    ]
}

fn mock_agents() -> Vec<Agent> {
    vec![
        Agent { name: "developer", initials: "DE", role: "Software Engineer", department: "engineering", status: "executing", room: "dev", cx: 100.0, cy: 100.0, color: "#2f9e44" },
        Agent { name: "pm-agent", initials: "PM", role: "Product Manager", department: "product", status: "executing", room: "pm", cx: 530.0, cy: 100.0, color: "#1971c2" },
        Agent { name: "watchdog", initials: "WD", role: "Process Watchdog", department: "operations", status: "reviewing", room: "qa", cx: 350.0, cy: 100.0, color: "#e8590c" },
        Agent { name: "researcher", initials: "RE", role: "Research Analyst", department: "research", status: "idle", room: "library", cx: 390.0, cy: 260.0, color: "#6741d9" },
        Agent { name: "assistant", initials: "AS", role: "Personal Assistant", department: "executive", status: "idle", room: "break", cx: 150.0, cy: 395.0, color: "#495057" },
    ]
}

fn mock_events() -> Vec<ActivityEvent> {
    vec![
        ActivityEvent { time: "22:15", agent: "Developer", summary: "completed BACK-068 research", color: "#2f9e44" },
        ActivityEvent { time: "22:13", agent: "Watchdog", summary: "fired /release trigger", color: "#e8590c" },
        ActivityEvent { time: "22:10", agent: "PM", summary: "created 3 task briefings", color: "#1971c2" },
        ActivityEvent { time: "22:08", agent: "Developer", summary: "handed off BACK-065 to QA", color: "#6741d9" },
        ActivityEvent { time: "22:05", agent: "Heartbeat", summary: "tick #47 — all agents OK", color: "#495057" },
    ]
}

// ---------------------------------------------------------------------------
// App root
// ---------------------------------------------------------------------------

fn app() -> Element {
    rsx! {
        // Global styles
        style { {include_str!("../assets/style.css")} }

        div { class: "app",
            // Full-screen office viewport (SVG)
            office_viewport {}

            // Overlay panels
            kpi_bar {}
            left_panel {}
            right_panel {}
            bottom_bar {}
        }
    }
}

// ---------------------------------------------------------------------------
// Office viewport — the "game world"
// ---------------------------------------------------------------------------

fn office_viewport() -> Element {
    let rooms = mock_rooms();
    let agents = mock_agents();

    rsx! {
        div { class: "viewport",
            svg {
                view_box: "0 0 660 480",
                width: "100%",
                height: "100%",

                // Background
                rect { x: "0", y: "0", width: "660", height: "480", fill: "#1a1b26", rx: "8" }

                // Rooms
                for room in rooms.iter() {
                    {
                        let tx = room.x + 8.0;
                        let ty = room.y + 16.0;
                        rsx! {
                            g {
                                rect {
                                    x: "{room.x}", y: "{room.y}",
                                    width: "{room.w}", height: "{room.h}",
                                    fill: "#24283b", stroke: "#495057", stroke_width: "1.5", rx: "4"
                                }
                                text {
                                    x: "{tx}", y: "{ty}",
                                    fill: "#565f89", font_size: "10", font_family: "monospace",
                                    "{room.label}"
                                }
                            }
                        }
                    }
                }

                // Agent dots
                for agent in agents.iter() {
                    {
                        let label_y = agent.cy + 20.0;
                        rsx! {
                            g { class: "agent-dot",
                                circle {
                                    cx: "{agent.cx}", cy: "{agent.cy}", r: "14",
                                    fill: "transparent", stroke: "{agent.color}",
                                    stroke_width: "1", opacity: "0.3"
                                }
                                circle {
                                    cx: "{agent.cx}", cy: "{agent.cy}", r: "10",
                                    fill: "{agent.color}", stroke: "#1a1b26", stroke_width: "1.5"
                                }
                                text {
                                    x: "{agent.cx}", y: "{agent.cy}",
                                    fill: "white", font_size: "8", font_family: "sans-serif",
                                    text_anchor: "middle", dominant_baseline: "central",
                                    font_weight: "bold",
                                    "{agent.initials}"
                                }
                                text {
                                    x: "{agent.cx}", y: "{label_y}",
                                    fill: "#565f89", font_size: "8", font_family: "sans-serif",
                                    text_anchor: "middle",
                                    "{agent.name}"
                                }
                            }
                        }
                    }
                }

                // Legend
                text { x: "40", y: "470", fill: "#565f89", font_size: "9", font_family: "sans-serif",
                    "● Executing  ● Planning  ● Reviewing  ● Research  ● Idle"
                }
            }
        }
    }
}

// ---------------------------------------------------------------------------
// KPI bar — top overlay
// ---------------------------------------------------------------------------

fn kpi_bar() -> Element {
    rsx! {
        div { class: "overlay-top",
            div { class: "kpi-bar",
                div { class: "logo", "kaits" }
                div { class: "logo-sub", "Virtual Company HQ" }
                div { class: "kpi-spacer" }
                kpi_card { label: "Agents", value: "5", color: "#1971c2" }
                kpi_card { label: "Active", value: "3", color: "#1971c2" }
                kpi_card { label: "Done", value: "12", color: "#2f9e44" }
                kpi_card { label: "Review", value: "1", color: "#e8590c" }
                kpi_card { label: "Health", value: "OK", color: "#2f9e44" }
                kpi_card { label: "Cost", value: "$0.42", color: "#7c3aed" }
            }
        }
    }
}

#[component]
fn kpi_card(label: String, value: String, color: String) -> Element {
    rsx! {
        div { class: "kpi-card",
            div { class: "kpi-label", {label} }
            div {
                class: "kpi-value",
                style: "color: {color}",
                {value}
            }
        }
    }
}

// ---------------------------------------------------------------------------
// Left panel — navigation + agent status
// ---------------------------------------------------------------------------

fn left_panel() -> Element {
    let agents = mock_agents();

    rsx! {
        div { class: "overlay-left",
            div { class: "panel",
                div { class: "panel-header", "NAVIGATION" }
                nav_item { label: "Dashboard", icon: "◉", active: true }
                nav_item { label: "Chat", icon: "💬", active: false }
                nav_item { label: "Tasks", icon: "☰", active: false }
                nav_item { label: "Projects", icon: "▦", active: false }
                nav_item { label: "Settings", icon: "⚙", active: false }

                div { class: "panel-divider" }
                div { class: "panel-header", "AGENT STATUS" }

                for agent in agents.iter() {
                    div { class: "agent-row",
                        span {
                            class: "status-dot",
                            style: "background: {agent.color}",
                        }
                        div { class: "agent-info",
                            div { class: "agent-name", {agent.name} }
                            div { class: "agent-status-text", {agent.status} }
                        }
                    }
                }
            }
        }
    }
}

#[component]
fn nav_item(label: String, icon: String, active: bool) -> Element {
    let class = if active { "nav-item active" } else { "nav-item" };
    rsx! {
        div { class: "{class}",
            span { class: "nav-icon", {icon} }
            span { {label} }
        }
    }
}

// ---------------------------------------------------------------------------
// Right panel — activity feed + triggers
// ---------------------------------------------------------------------------

fn right_panel() -> Element {
    let events = mock_events();

    rsx! {
        div { class: "overlay-right",
            div { class: "panel",
                div { class: "panel-header", "LIVE ACTIVITY" }
                for event in events.iter() {
                    div { class: "feed-row",
                        div {
                            class: "feed-bar",
                            style: "background: {event.color}",
                        }
                        span { class: "feed-time", {event.time} }
                        span { class: "feed-agent", {event.agent} }
                        span { class: "feed-summary", {event.summary} }
                    }
                }

                div { class: "panel-divider" }
                div { class: "panel-header", "TRIGGERS" }
                div { class: "trigger-row",
                    span { class: "trigger-name", "/release" }
                    span { class: "trigger-badge running", "3/5" }
                }
                div { class: "trigger-row",
                    span { class: "trigger-name", "/quality-gate" }
                    span { class: "trigger-badge pass", "PASS" }
                }
            }
        }
    }
}

// ---------------------------------------------------------------------------
// Bottom bar — status
// ---------------------------------------------------------------------------

fn bottom_bar() -> Element {
    rsx! {
        div { class: "overlay-bottom",
            div { class: "status-bar",
                span { class: "status-item accent", "▶ 1x  |  Tick #47" }
                span { class: "status-item", "Queue: 3  |  Avg wait: 45s" }
                span { class: "status-item", "Cost: $0.42/session" }
                span { class: "status-item good", "All agents OK" }
            }
        }
    }
}
