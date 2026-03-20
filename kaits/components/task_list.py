"""Task list component — unified task panel with source/target/review (DEC-026)."""

import reflex as rx

from kaits.components.assignment_panel import assignment_panel
from kaits.state.assignment import AssignmentState
from kaits.state.tasks import TaskState
from kaits.tasks import VALID_STATUSES


def _status_color(status: rx.Var[str]) -> rx.Var[str]:
    """Map task status to a Radix color scheme."""
    return rx.match(
        status,
        ("draft", "gray"),
        ("ready", "cyan"),
        ("assigned", "blue"),
        ("in_review", "purple"),
        ("executing", "yellow"),
        ("paused", "orange"),
        ("completed", "green"),
        ("failed", "red"),
        "gray",
    )


def _priority_color(priority: rx.Var[str]) -> rx.Var[str]:
    """Map priority to a Radix color scheme."""
    return rx.match(
        priority,
        ("low", "gray"),
        ("medium", "blue"),
        ("high", "orange"),
        ("critical", "red"),
        "gray",
    )


def _task_row(task: dict[str, str]) -> rx.Component:
    """A single clickable task row in the unified task panel."""
    return rx.card(
        rx.flex(
            rx.flex(
                rx.text(task["title"], size="3", weight="medium"),
                rx.badge(task["status"], color_scheme=_status_color(task["status"])),
                rx.badge(task["priority"], variant="outline", color_scheme=_priority_color(task["priority"])),
                rx.cond(
                    task["requires_human_review"] == "yes",
                    rx.badge(rx.icon("eye", size=10), "review", color_scheme="purple", variant="outline"),
                ),
                rx.cond(
                    task["triggers"] != "",
                    rx.badge(rx.icon("zap", size=10), task["triggers"], color_scheme="amber", variant="outline"),
                ),
                rx.cond(
                    task["project_id"] != "",
                    rx.badge(rx.icon("folder-kanban", size=10), "project", variant="outline", color_scheme="blue"),
                ),
                spacing="2",
                align="center",
                wrap="wrap",
            ),
            rx.text(task["goal"], size="2", color_scheme="gray"),
            rx.flex(
                rx.text(
                    rx.icon("arrow-right-from-line", size=12),
                    " ",
                    task["source"],
                    size="1",
                    color_scheme="gray",
                ),
                rx.text(
                    rx.icon("arrow-right-to-line", size=12),
                    " ",
                    task["target"],
                    size="1",
                    color_scheme="gray",
                ),
                rx.text(task["created_at"], size="1", color_scheme="gray"),
                spacing="3",
                align="center",
            ),
            direction="column",
            spacing="2",
        ),
        width="100%",
        cursor="pointer",
        on_click=TaskState.select_task(task["id"]),
        border=rx.cond(
            TaskState.selected_task_id == task["id"],
            "2px solid var(--accent-9)",
            "1px solid var(--gray-5)",
        ),
    )


def _event_row(event: dict[str, str]) -> rx.Component:
    """A single event in the timeline."""
    return rx.flex(
        rx.text(event["timestamp"], size="1", color_scheme="gray", white_space="nowrap"),
        rx.badge(event["event_type"], size="1"),
        rx.text(event["source"], size="1", color_scheme="gray"),
        rx.cond(
            event["summary"] != "",
            rx.text(event["summary"], size="1", color_scheme="gray", trim="both"),
        ),
        spacing="2",
        align="center",
        wrap="wrap",
        padding_y="4px",
        border_bottom="1px solid var(--gray-3)",
    )


def _detail_panel() -> rx.Component:
    """Task detail panel — shows briefing, status controls, and event timeline."""
    task = TaskState.selected_task
    return rx.box(
        rx.flex(
            # Header with close button
            rx.flex(
                rx.heading(task.get("title", ""), size="4"),
                rx.spacer(),
                rx.icon_button(
                    rx.icon("x", size=16),
                    variant="ghost",
                    size="1",
                    on_click=TaskState.deselect_task,
                ),
                align="center",
                width="100%",
            ),
            # Status and priority badges
            rx.flex(
                rx.badge(task.get("status", ""), color_scheme=_status_color(task.get("status", "draft"))),
                rx.badge(
                    task.get("priority", ""),
                    variant="outline",
                    color_scheme=_priority_color(task.get("priority", "medium")),
                ),
                rx.cond(
                    task.get("requires_human_review", "no") == "yes",
                    rx.badge(rx.icon("eye", size=10), "review required", color_scheme="purple", variant="outline"),
                ),
                spacing="2",
                align="center",
            ),
            rx.separator(),
            # Source / Target
            rx.flex(
                rx.flex(
                    rx.text("Source:", size="2", weight="medium"),
                    rx.text(task.get("source", ""), size="2"),
                    spacing="1",
                    align="center",
                ),
                rx.flex(
                    rx.text("Target:", size="2", weight="medium"),
                    rx.text(task.get("target", ""), size="2"),
                    spacing="1",
                    align="center",
                ),
                spacing="3",
                wrap="wrap",
            ),
            # Briefing sections
            rx.cond(
                task.get("description", "") != "",
                rx.flex(
                    rx.text("Description", size="2", weight="medium"),
                    rx.text(task.get("description", ""), size="2"),
                    direction="column",
                    spacing="1",
                ),
            ),
            rx.cond(
                task.get("acceptance_criteria", "") != "",
                rx.flex(
                    rx.text("Acceptance Criteria", size="2", weight="medium"),
                    rx.text(task.get("acceptance_criteria", ""), size="2"),
                    direction="column",
                    spacing="1",
                ),
            ),
            rx.cond(
                task.get("context", "") != "",
                rx.flex(
                    rx.text("Context", size="2", weight="medium"),
                    rx.text(task.get("context", ""), size="2"),
                    direction="column",
                    spacing="1",
                ),
            ),
            rx.separator(),
            # Status transition
            rx.flex(
                rx.text("Change status:", size="2", weight="medium"),
                rx.select(
                    list(VALID_STATUSES),
                    value=task.get("status", "draft"),
                    on_change=lambda val: TaskState.update_status([task.get("id", "0"), val]),
                    size="2",
                ),
                spacing="2",
                align="center",
            ),
            # Find Best Fit (BACK-077) — assignment fit overlay trigger
            rx.button(
                rx.icon("users", size=14),
                "Find Best Fit",
                variant="soft",
                color_scheme="blue",
                size="2",
                on_click=AssignmentState.select_task_for_assignment(task.get("id", "0")),
                width="100%",
            ),
            # Feedback (BACK-064) — shown for completed/failed tasks
            rx.cond(
                (task.get("status", "") == "completed") | (task.get("status", "") == "failed"),
                rx.flex(
                    rx.separator(),
                    rx.flex(
                        rx.text("How did this go?", size="2", weight="medium"),
                        rx.flex(
                            rx.button(
                                rx.icon("thumbs-up", size=14),
                                "Good",
                                variant="soft",
                                color_scheme="green",
                                size="1",
                                on_click=TaskState.submit_feedback([task.get("id", "0"), "positive"]),
                            ),
                            rx.button(
                                rx.icon("thumbs-down", size=14),
                                "Needs work",
                                variant="soft",
                                color_scheme="red",
                                size="1",
                                on_click=TaskState.submit_feedback([task.get("id", "0"), "negative"]),
                            ),
                            spacing="2",
                        ),
                        direction="column",
                        spacing="1",
                    ),
                    direction="column",
                    spacing="2",
                ),
            ),
            rx.separator(),
            # Event timeline
            rx.flex(
                rx.text("Event Timeline", size="3", weight="medium"),
                rx.cond(
                    TaskState.selected_task_events.length() > 0,
                    rx.flex(
                        rx.foreach(TaskState.selected_task_events, _event_row),
                        direction="column",
                        width="100%",
                    ),
                    rx.text("No events recorded yet.", size="2", color_scheme="gray"),
                ),
                direction="column",
                spacing="2",
            ),
            direction="column",
            spacing="3",
            padding="16px",
        ),
        border_left="1px solid var(--gray-5)",
        min_width="350px",
        max_width="450px",
        overflow_y="auto",
        height="100%",
    )


def _filter_tabs() -> rx.Component:
    """Status filter tabs — all statuses from the lifecycle."""
    counts = TaskState.task_counts
    return rx.flex(
        rx.button(
            "All ",
            counts.get("all", "0"),
            variant=rx.cond(
                (TaskState.status_filter == "all") & ~TaskState.review_filter,
                "solid",
                "soft",
            ),
            size="2",
            on_click=TaskState.set_status_filter("all"),
        ),
        rx.button(
            "Draft ",
            counts.get("draft", "0"),
            variant=rx.cond(TaskState.status_filter == "draft", "solid", "soft"),
            color_scheme="gray",
            size="2",
            on_click=TaskState.set_status_filter("draft"),
        ),
        rx.button(
            "Ready ",
            counts.get("ready", "0"),
            variant=rx.cond(TaskState.status_filter == "ready", "solid", "soft"),
            color_scheme="cyan",
            size="2",
            on_click=TaskState.set_status_filter("ready"),
        ),
        rx.button(
            "Assigned ",
            counts.get("assigned", "0"),
            variant=rx.cond(TaskState.status_filter == "assigned", "solid", "soft"),
            color_scheme="blue",
            size="2",
            on_click=TaskState.set_status_filter("assigned"),
        ),
        rx.button(
            "Executing ",
            counts.get("executing", "0"),
            variant=rx.cond(TaskState.status_filter == "executing", "solid", "soft"),
            color_scheme="yellow",
            size="2",
            on_click=TaskState.set_status_filter("executing"),
        ),
        rx.button(
            "Paused ",
            counts.get("paused", "0"),
            variant=rx.cond(TaskState.status_filter == "paused", "solid", "soft"),
            color_scheme="orange",
            size="2",
            on_click=TaskState.set_status_filter("paused"),
        ),
        rx.button(
            "Review ",
            TaskState.review_count,
            variant=rx.cond(TaskState.review_filter, "solid", "soft"),
            color_scheme="purple",
            size="2",
            on_click=TaskState.set_review_filter,
        ),
        rx.button(
            "Completed ",
            counts.get("completed", "0"),
            variant=rx.cond(TaskState.status_filter == "completed", "solid", "soft"),
            color_scheme="green",
            size="2",
            on_click=TaskState.set_status_filter("completed"),
        ),
        rx.button(
            "Failed ",
            counts.get("failed", "0"),
            variant=rx.cond(TaskState.status_filter == "failed", "solid", "soft"),
            color_scheme="red",
            size="2",
            on_click=TaskState.set_status_filter("failed"),
        ),
        spacing="2",
        wrap="wrap",
    )


def _create_dialog() -> rx.Component:
    """Task creation dialog (DEC-026 unified model)."""
    return rx.dialog.root(
        rx.dialog.content(
            rx.flex(
                rx.dialog.title("New Task"),
                rx.separator(),
                rx.flex(
                    rx.text("Title", size="2", weight="medium"),
                    rx.input(
                        value=TaskState.new_title,
                        placeholder="What needs to be done?",
                        on_change=TaskState.set_new_title,
                        size="3",
                    ),
                    direction="column",
                    spacing="1",
                ),
                rx.flex(
                    rx.text("Goal", size="2", weight="medium"),
                    rx.text_area(
                        value=TaskState.new_goal,
                        placeholder="What does done look like?",
                        on_change=TaskState.set_new_goal,
                        size="3",
                        rows="2",
                    ),
                    direction="column",
                    spacing="1",
                ),
                rx.flex(
                    rx.text("Description / Briefing", size="2", weight="medium"),
                    rx.text_area(
                        value=TaskState.new_description,
                        placeholder="Scope, context, approach...",
                        on_change=TaskState.set_new_description,
                        size="3",
                        rows="3",
                    ),
                    direction="column",
                    spacing="1",
                ),
                rx.flex(
                    rx.text("Acceptance Criteria", size="2", weight="medium"),
                    rx.text_area(
                        value=TaskState.new_acceptance_criteria,
                        placeholder="How to decide if output is good enough...",
                        on_change=TaskState.set_new_acceptance_criteria,
                        size="3",
                        rows="2",
                    ),
                    direction="column",
                    spacing="1",
                ),
                rx.flex(
                    rx.text("Context", size="2", weight="medium"),
                    rx.text_area(
                        value=TaskState.new_context,
                        placeholder="Relevant files, prior outputs, references...",
                        on_change=TaskState.set_new_context,
                        size="3",
                        rows="2",
                    ),
                    direction="column",
                    spacing="1",
                ),
                rx.flex(
                    rx.text("Target Agent", size="2", weight="medium"),
                    rx.select(
                        TaskState.agent_name_options,
                        value=TaskState.new_target,
                        on_change=TaskState.set_new_target,
                        size="3",
                    ),
                    direction="column",
                    spacing="1",
                ),
                rx.flex(
                    rx.text("Priority", size="2", weight="medium"),
                    rx.select(
                        ["low", "medium", "high", "critical"],
                        value=TaskState.new_priority,
                        on_change=TaskState.set_new_priority,
                        size="3",
                    ),
                    direction="column",
                    spacing="1",
                ),
                rx.flex(
                    rx.flex(
                        rx.checkbox(
                            "Requires human review",
                            checked=TaskState.new_requires_review,
                            on_change=TaskState.set_new_requires_review,
                            disabled=TaskState.target_is_subscription,
                        ),
                        rx.cond(
                            TaskState.target_is_subscription,
                            rx.text("(auto: subscription agent)", size="1", color_scheme="gray"),
                        ),
                        spacing="2",
                        align="center",
                    ),
                    direction="column",
                    spacing="1",
                ),
                rx.flex(
                    rx.text("Triggers", size="2", weight="medium"),
                    rx.input(
                        value=TaskState.new_triggers,
                        placeholder="Comma-separated, e.g. /release, /quality-gate",
                        on_change=TaskState.set_new_triggers,
                        size="3",
                    ),
                    direction="column",
                    spacing="1",
                ),
                rx.flex(
                    rx.text("Project", size="2", weight="medium"),
                    rx.select(
                        TaskState.project_options,
                        value=TaskState.new_project_id,
                        on_change=TaskState.set_new_project_id,
                        size="3",
                    ),
                    direction="column",
                    spacing="1",
                ),
                rx.flex(
                    rx.text("Process Template", size="2", weight="medium"),
                    rx.text("Auto-generate child tasks from a workflow template", size="1", color_scheme="gray"),
                    rx.select(
                        TaskState.template_options,
                        value=TaskState.new_template_name,
                        on_change=TaskState.set_new_template_name,
                        size="3",
                    ),
                    rx.cond(
                        (TaskState.new_template_name != "") & (TaskState.new_template_name != "(no template)"),
                        rx.badge("Will generate child tasks", color_scheme="blue", size="1"),
                    ),
                    direction="column",
                    spacing="1",
                ),
                # Errors
                rx.cond(
                    TaskState.create_errors.length() > 0,
                    rx.callout(
                        rx.foreach(TaskState.create_errors, lambda e: rx.text(e, size="2")),
                        icon="triangle_alert",
                        color_scheme="red",
                        width="100%",
                    ),
                ),
                rx.separator(),
                rx.flex(
                    rx.dialog.close(
                        rx.button("Cancel", variant="soft", size="3"),
                    ),
                    rx.spacer(),
                    rx.button("Create Task", color_scheme="green", on_click=TaskState.create_task, size="3"),
                    width="100%",
                    align="center",
                ),
                direction="column",
                spacing="3",
            ),
            max_width="500px",
        ),
        open=TaskState.show_create,
        on_open_change=lambda open: rx.cond(open, TaskState.open_create, TaskState.close_create),
    )


def task_overview() -> rx.Component:
    """Full task overview page content — unified task panel (DEC-026)."""
    return rx.flex(
        # Header
        rx.flex(
            rx.heading("Tasks", size="5"),
            rx.spacer(),
            rx.button(
                rx.icon("plus", size=16),
                "New Task",
                on_click=TaskState.open_create,
                size="3",
            ),
            align="center",
            padding="16px",
            border_bottom="1px solid var(--gray-5)",
            width="100%",
        ),
        # Filters
        rx.box(_filter_tabs(), padding="16px"),
        # Main content — task list + optional detail panel
        rx.flex(
            # Task list
            rx.scroll_area(
                rx.flex(
                    rx.cond(
                        TaskState.tasks_list.length() > 0,
                        rx.foreach(TaskState.tasks_list, _task_row),
                        rx.flex(
                            rx.text("No tasks yet.", size="3", color_scheme="gray"),
                            rx.text("Click 'New Task' to create one.", size="2", color_scheme="gray"),
                            direction="column",
                            align="center",
                            padding="48px",
                        ),
                    ),
                    direction="column",
                    spacing="3",
                    padding="16px",
                    width="100%",
                ),
                flex="1",
                width="100%",
            ),
            # Detail panel (shown when a task is selected)
            rx.cond(
                TaskState.has_selected_task,
                _detail_panel(),
            ),
            # Assignment panel (shown when a task is queued for fit analysis)
            assignment_panel(),
            flex="1",
            width="100%",
            overflow="hidden",
        ),
        # Create dialog
        _create_dialog(),
        direction="column",
        height="100%",
        width="100%",
    )
