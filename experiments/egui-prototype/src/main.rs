//! kaits-egui — egui prototype for the game-like company simulation UI.
//!
//! Cities:Skylines pattern: central office viewport (custom painted)
//! with egui overlay panels (KPIs, nav, activity feed, status bar).

use eframe::egui;

fn main() -> eframe::Result {
    let options = eframe::NativeOptions {
        viewport: egui::ViewportBuilder::default()
            .with_inner_size([1200.0, 800.0])
            .with_title("kaits — Virtual Company HQ"),
        ..Default::default()
    };
    eframe::run_native("kaits", options, Box::new(|cc| {
        configure_style(&cc.egui_ctx);
        Ok(Box::new(KaitsApp::default()))
    }))
}

fn configure_style(ctx: &egui::Context) {
    let mut style = (*ctx.style()).clone();
    style.visuals = egui::Visuals::dark();
    // Softer backgrounds
    style.visuals.panel_fill = egui::Color32::from_rgb(26, 27, 38);
    style.visuals.window_fill = egui::Color32::from_rgb(36, 40, 59);
    style.visuals.extreme_bg_color = egui::Color32::from_rgb(20, 21, 30);
    // Rounded widgets
    style.visuals.widgets.noninteractive.corner_radius = egui::CornerRadius::same(4);
    style.visuals.widgets.inactive.corner_radius = egui::CornerRadius::same(4);
    style.visuals.widgets.hovered.corner_radius = egui::CornerRadius::same(4);
    style.visuals.widgets.active.corner_radius = egui::CornerRadius::same(4);
    // Spacing
    style.spacing.item_spacing = egui::vec2(8.0, 6.0);
    ctx.set_style(style);
}

// ---------------------------------------------------------------------------
// Colors
// ---------------------------------------------------------------------------

const COL_BG: egui::Color32 = egui::Color32::from_rgb(26, 27, 38);
const COL_PANEL: egui::Color32 = egui::Color32::from_rgb(36, 40, 59);
const COL_BORDER: egui::Color32 = egui::Color32::from_rgb(73, 80, 87);
const COL_MUTED: egui::Color32 = egui::Color32::from_rgb(86, 95, 137);
const COL_TEXT: egui::Color32 = egui::Color32::from_rgb(192, 202, 245);
const COL_ACCENT: egui::Color32 = egui::Color32::from_rgb(122, 162, 247);
const COL_GREEN: egui::Color32 = egui::Color32::from_rgb(47, 158, 68);
const COL_ORANGE: egui::Color32 = egui::Color32::from_rgb(232, 89, 12);
const COL_PURPLE: egui::Color32 = egui::Color32::from_rgb(103, 65, 217);
const COL_RED: egui::Color32 = egui::Color32::from_rgb(224, 49, 49);
const COL_VIOLET: egui::Color32 = egui::Color32::from_rgb(124, 58, 237);

// ---------------------------------------------------------------------------
// Mock data
// ---------------------------------------------------------------------------

struct AgentData {
    name: &'static str,
    initials: &'static str,
    role: &'static str,
    status: &'static str,
    color: egui::Color32,
    cx: f32,
    cy: f32,
}

struct RoomData {
    label: &'static str,
    rect: egui::Rect,
}

struct EventData {
    time: &'static str,
    agent: &'static str,
    summary: &'static str,
    color: egui::Color32,
}

fn mock_rooms() -> Vec<RoomData> {
    vec![
        RoomData { label: "DEV OFFICE", rect: egui::Rect::from_min_size(egui::pos2(40.0, 40.0), egui::vec2(220.0, 150.0)) },
        RoomData { label: "QA LAB", rect: egui::Rect::from_min_size(egui::pos2(280.0, 40.0), egui::vec2(160.0, 150.0)) },
        RoomData { label: "PM WAR ROOM", rect: egui::Rect::from_min_size(egui::pos2(460.0, 40.0), egui::vec2(160.0, 150.0)) },
        RoomData { label: "MEETING ROOM", rect: egui::Rect::from_min_size(egui::pos2(40.0, 210.0), egui::vec2(260.0, 120.0)) },
        RoomData { label: "RESEARCH LIBRARY", rect: egui::Rect::from_min_size(egui::pos2(320.0, 210.0), egui::vec2(160.0, 120.0)) },
        RoomData { label: "SERVER ROOM", rect: egui::Rect::from_min_size(egui::pos2(500.0, 210.0), egui::vec2(120.0, 120.0)) },
        RoomData { label: "BREAK ROOM", rect: egui::Rect::from_min_size(egui::pos2(40.0, 350.0), egui::vec2(260.0, 100.0)) },
        RoomData { label: "MANAGER'S OFFICE", rect: egui::Rect::from_min_size(egui::pos2(320.0, 350.0), egui::vec2(160.0, 100.0)) },
    ]
}

fn mock_agents() -> Vec<AgentData> {
    vec![
        AgentData { name: "developer", initials: "DE", role: "Software Engineer", status: "executing", color: COL_GREEN, cx: 120.0, cy: 110.0 },
        AgentData { name: "pm-agent", initials: "PM", role: "Product Manager", status: "executing", color: COL_ACCENT, cx: 530.0, cy: 110.0 },
        AgentData { name: "watchdog", initials: "WD", role: "Process Watchdog", status: "reviewing", color: COL_ORANGE, cx: 350.0, cy: 110.0 },
        AgentData { name: "researcher", initials: "RE", role: "Research Analyst", status: "idle", color: COL_PURPLE, cx: 390.0, cy: 265.0 },
        AgentData { name: "assistant", initials: "AS", role: "Personal Assistant", status: "idle", color: COL_BORDER, cx: 150.0, cy: 395.0 },
    ]
}

fn mock_events() -> Vec<EventData> {
    vec![
        EventData { time: "22:15", agent: "Developer", summary: "completed BACK-068 research", color: COL_GREEN },
        EventData { time: "22:13", agent: "Watchdog", summary: "fired /release trigger", color: COL_ORANGE },
        EventData { time: "22:10", agent: "PM", summary: "created 3 task briefings", color: COL_ACCENT },
        EventData { time: "22:08", agent: "Developer", summary: "handed off BACK-065 to QA", color: COL_PURPLE },
        EventData { time: "22:05", agent: "Heartbeat", summary: "tick #47 — all agents OK", color: COL_BORDER },
    ]
}

// ---------------------------------------------------------------------------
// App
// ---------------------------------------------------------------------------

struct KaitsApp {
    selected_nav: usize,
}

impl Default for KaitsApp {
    fn default() -> Self {
        Self {
            selected_nav: 0,
        }
    }
}

impl eframe::App for KaitsApp {
    fn update(&mut self, ctx: &egui::Context, _frame: &mut eframe::Frame) {
        // Top panel — KPI bar
        self.draw_top_panel(ctx);

        // Bottom panel — status bar
        self.draw_bottom_panel(ctx);

        // Left panel — navigation + agent status
        self.draw_left_panel(ctx);

        // Right panel — activity feed + triggers
        self.draw_right_panel(ctx);

        // Central panel — office viewport
        self.draw_viewport(ctx);
    }
}

impl KaitsApp {
    fn draw_top_panel(&self, ctx: &egui::Context) {
        egui::TopBottomPanel::top("kpi_bar")
            .frame(egui::Frame::new().fill(COL_BG).inner_margin(8.0).stroke(egui::Stroke::new(1.0, COL_BORDER)))
            .show(ctx, |ui| {
                ui.horizontal(|ui| {
                    // Logo
                    ui.label(egui::RichText::new("kaits").size(22.0).color(COL_ACCENT).strong());
                    ui.label(egui::RichText::new("Virtual Company HQ").size(11.0).color(COL_MUTED));
                    ui.add_space(20.0);

                    // KPI cards
                    self.kpi_card(ui, "Agents", "5", COL_ACCENT);
                    self.kpi_card(ui, "Active", "3", COL_ACCENT);
                    self.kpi_card(ui, "Done", "12", COL_GREEN);
                    self.kpi_card(ui, "Review", "1", COL_ORANGE);
                    self.kpi_card(ui, "Health", "OK", COL_GREEN);
                    self.kpi_card(ui, "Cost", "$0.42", COL_VIOLET);
                });
            });
    }

    fn kpi_card(&self, ui: &mut egui::Ui, label: &str, value: &str, color: egui::Color32) {
        let (rect, response) = ui.allocate_exact_size(egui::vec2(75.0, 40.0), egui::Sense::hover());
        let painter = ui.painter_at(rect);

        // Background
        let bg = if response.hovered() { COL_PANEL.gamma_multiply(1.3) } else { COL_PANEL };
        painter.rect(rect, 5.0, bg, egui::Stroke::new(1.0, COL_BORDER), egui::StrokeKind::Outside);

        // Label
        painter.text(
            rect.center_top() + egui::vec2(0.0, 10.0),
            egui::Align2::CENTER_CENTER,
            label,
            egui::FontId::proportional(9.0),
            COL_MUTED,
        );
        // Value
        painter.text(
            rect.center_top() + egui::vec2(0.0, 28.0),
            egui::Align2::CENTER_CENTER,
            value,
            egui::FontId::proportional(16.0),
            color,
        );
    }

    fn draw_bottom_panel(&self, ctx: &egui::Context) {
        egui::TopBottomPanel::bottom("status_bar")
            .frame(egui::Frame::new().fill(COL_BG).inner_margin(6.0).stroke(egui::Stroke::new(1.0, COL_BORDER)))
            .show(ctx, |ui| {
                ui.horizontal(|ui| {
                    ui.label(egui::RichText::new("▶ 1x  |  Tick #47").size(11.0).color(COL_ACCENT).family(egui::FontFamily::Monospace));
                    ui.add_space(40.0);
                    ui.label(egui::RichText::new("Queue: 3  |  Avg wait: 45s").size(11.0).color(COL_MUTED).family(egui::FontFamily::Monospace));
                    ui.add_space(40.0);
                    ui.label(egui::RichText::new("Cost: $0.42/session").size(11.0).color(COL_MUTED).family(egui::FontFamily::Monospace));
                    ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                        ui.label(egui::RichText::new("● All agents OK").size(11.0).color(COL_GREEN));
                    });
                });
            });
    }

    fn draw_left_panel(&mut self, ctx: &egui::Context) {
        egui::SidePanel::left("nav_panel")
            .default_width(160.0)
            .frame(egui::Frame::new().fill(COL_BG).inner_margin(10.0).stroke(egui::Stroke::new(1.0, COL_BORDER)))
            .show(ctx, |ui| {
                // Navigation
                ui.label(egui::RichText::new("NAVIGATION").size(9.0).color(COL_MUTED).strong());
                ui.add_space(4.0);

                let nav_items = ["◉ Dashboard", "💬 Chat", "☰ Tasks", "▦ Projects", "⚙ Settings"];
                for (i, label) in nav_items.iter().enumerate() {
                    let is_active = self.selected_nav == i;
                    let text = if is_active {
                        egui::RichText::new(*label).size(12.0).color(COL_ACCENT).strong()
                    } else {
                        egui::RichText::new(*label).size(12.0).color(COL_TEXT)
                    };
                    let btn = ui.add(egui::Button::new(text).fill(
                        if is_active { egui::Color32::from_rgba_premultiplied(122, 162, 247, 25) } else { egui::Color32::TRANSPARENT }
                    ).frame(false));
                    if btn.clicked() {
                        self.selected_nav = i;
                    }
                }

                ui.add_space(8.0);
                ui.separator();
                ui.add_space(4.0);

                // Agent status
                ui.label(egui::RichText::new("AGENT STATUS").size(9.0).color(COL_MUTED).strong());
                ui.add_space(4.0);

                for agent in mock_agents() {
                    ui.horizontal(|ui| {
                        let (dot_rect, _) = ui.allocate_exact_size(egui::vec2(8.0, 8.0), egui::Sense::hover());
                        ui.painter().circle_filled(dot_rect.center(), 4.0, agent.color);
                        ui.vertical(|ui| {
                            ui.label(egui::RichText::new(agent.name).size(11.0).color(COL_TEXT));
                            ui.label(egui::RichText::new(agent.status).size(9.0).color(COL_MUTED).family(egui::FontFamily::Monospace));
                        });
                    });
                    ui.add_space(2.0);
                }
            });
    }

    fn draw_right_panel(&self, ctx: &egui::Context) {
        egui::SidePanel::right("activity_panel")
            .default_width(200.0)
            .frame(egui::Frame::new().fill(COL_BG).inner_margin(10.0).stroke(egui::Stroke::new(1.0, COL_BORDER)))
            .show(ctx, |ui| {
                // Activity feed
                ui.label(egui::RichText::new("LIVE ACTIVITY").size(9.0).color(COL_MUTED).strong());
                ui.add_space(4.0);

                for event in mock_events() {
                    ui.horizontal(|ui| {
                        // Color bar
                        let (bar_rect, _) = ui.allocate_exact_size(egui::vec2(3.0, 16.0), egui::Sense::hover());
                        ui.painter().rect_filled(bar_rect, 1.0, event.color);

                        ui.label(egui::RichText::new(event.time).size(9.0).color(COL_MUTED).family(egui::FontFamily::Monospace));
                        ui.label(egui::RichText::new(event.agent).size(9.0).color(COL_TEXT).strong());
                    });
                    ui.label(egui::RichText::new(format!("  {}", event.summary)).size(9.0).color(COL_MUTED));
                    ui.add_space(2.0);
                }

                ui.add_space(8.0);
                ui.separator();
                ui.add_space(4.0);

                // Triggers
                ui.label(egui::RichText::new("TRIGGERS").size(9.0).color(COL_MUTED).strong());
                ui.add_space(4.0);

                ui.horizontal(|ui| {
                    ui.label(egui::RichText::new("/release").size(11.0).color(COL_ORANGE).family(egui::FontFamily::Monospace));
                    ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                        ui.label(egui::RichText::new("3/5").size(10.0).color(COL_ACCENT).family(egui::FontFamily::Monospace));
                    });
                });
                ui.horizontal(|ui| {
                    ui.label(egui::RichText::new("/quality-gate").size(11.0).color(COL_GREEN).family(egui::FontFamily::Monospace));
                    ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                        ui.label(egui::RichText::new("PASS").size(10.0).color(COL_GREEN).family(egui::FontFamily::Monospace));
                    });
                });
            });
    }

    fn draw_viewport(&self, ctx: &egui::Context) {
        egui::CentralPanel::default()
            .frame(egui::Frame::new().fill(COL_BG))
            .show(ctx, |ui| {
                let available = ui.available_rect_before_wrap();
                let painter = ui.painter_at(available);

                // Scale to fit
                let viewport_w = 660.0;
                let viewport_h = 480.0;
                let scale_x = available.width() / viewport_w;
                let scale_y = available.height() / viewport_h;
                let scale = scale_x.min(scale_y) * 0.95;
                let offset = available.min + egui::vec2(
                    (available.width() - viewport_w * scale) / 2.0,
                    (available.height() - viewport_h * scale) / 2.0,
                );

                let to_screen = |x: f32, y: f32| -> egui::Pos2 {
                    offset + egui::vec2(x * scale, y * scale)
                };

                // Draw rooms
                for room in mock_rooms() {
                    let min = to_screen(room.rect.min.x, room.rect.min.y);
                    let max = to_screen(room.rect.max.x, room.rect.max.y);
                    let screen_rect = egui::Rect::from_min_max(min, max);

                    painter.rect(screen_rect, 4.0 * scale, COL_PANEL, egui::Stroke::new(1.5, COL_BORDER), egui::StrokeKind::Outside);

                    // Room label
                    painter.text(
                        screen_rect.left_top() + egui::vec2(8.0 * scale, 14.0 * scale),
                        egui::Align2::LEFT_CENTER,
                        room.label,
                        egui::FontId::monospace(9.0 * scale),
                        COL_MUTED,
                    );
                }

                // Draw agents
                let time = ctx.input(|i| i.time);
                for agent in mock_agents() {
                    let center = to_screen(agent.cx, agent.cy);
                    let radius = 10.0 * scale;

                    // Pulse glow for active agents
                    if agent.status == "executing" || agent.status == "reviewing" {
                        let pulse = (time * 2.0).sin() as f32 * 0.3 + 0.3;
                        let glow_color = agent.color.gamma_multiply(pulse);
                        painter.circle_filled(center, radius * 1.6, glow_color);
                    }

                    // Main dot
                    painter.circle_filled(center, radius, agent.color);
                    painter.circle_stroke(center, radius, egui::Stroke::new(1.5, COL_BG));

                    // Initials
                    painter.text(
                        center,
                        egui::Align2::CENTER_CENTER,
                        agent.initials,
                        egui::FontId::proportional(8.0 * scale),
                        egui::Color32::WHITE,
                    );

                    // Name below
                    painter.text(
                        center + egui::vec2(0.0, radius + 8.0 * scale),
                        egui::Align2::CENTER_CENTER,
                        agent.name,
                        egui::FontId::proportional(8.0 * scale),
                        COL_MUTED,
                    );
                }

                // Legend at bottom of viewport
                let legend_y = to_screen(0.0, 465.0).y;
                let legend_x = to_screen(40.0, 0.0).x;
                let legends = [
                    ("●", COL_GREEN, "Executing"),
                    ("●", COL_ACCENT, "Planning"),
                    ("●", COL_ORANGE, "Reviewing"),
                    ("●", COL_PURPLE, "Research"),
                    ("●", COL_BORDER, "Idle"),
                ];
                let mut lx = legend_x;
                for (dot, color, label) in &legends {
                    painter.text(egui::pos2(lx, legend_y), egui::Align2::LEFT_CENTER, *dot, egui::FontId::proportional(10.0), *color);
                    lx += 12.0;
                    painter.text(egui::pos2(lx, legend_y), egui::Align2::LEFT_CENTER, *label, egui::FontId::proportional(9.0 * scale), COL_MUTED);
                    lx += 65.0;
                }

                // Repaint at low rate for pulse animation (4 fps instead of 60)
                ctx.request_repaint_after(std::time::Duration::from_millis(250));
            });
    }
}
