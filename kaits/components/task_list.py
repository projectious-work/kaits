"""Task list component — unified task panel with source/target/review (DEC-026)."""

import reflex as rx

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
    """A single task row in the unified task panel."""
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
                rx.select(
                    list(VALID_STATUSES),
                    value=task["status"],
                    on_change=lambda val: TaskState.update_status([task["id"], val]),
                    size="1",
                ),
                spacing="3",
                align="center",
            ),
            direction="column",
            spacing="2",
        ),
        width="100%",
    )


def _filter_tabs() -> rx.Component:
    """Status filter tabs."""
    counts = TaskState.task_counts
    return rx.flex(
        rx.button(
            "All ", counts.get("all", "0"),
            variant=rx.cond(TaskState.status_filter == "all", "solid", "soft"),
            size="2",
            on_click=TaskState.set_status_filter("all"),
        ),
        rx.button(
            "Draft ", counts.get("draft", "0"),
            variant=rx.cond(TaskState.status_filter == "draft", "solid", "soft"),
            color_scheme="gray",
            size="2",
            on_click=TaskState.set_status_filter("draft"),
        ),
        rx.button(
            "Executing ", counts.get("executing", "0"),
            variant=rx.cond(TaskState.status_filter == "executing", "solid", "soft"),
            color_scheme="yellow",
            size="2",
            on_click=TaskState.set_status_filter("executing"),
        ),
        rx.button(
            "Review ", TaskState.review_count,
            variant=rx.cond(TaskState.status_filter == "in_review", "solid", "soft"),
            color_scheme="purple",
            size="2",
            on_click=TaskState.set_status_filter("in_review"),
        ),
        rx.button(
            "Completed ", counts.get("completed", "0"),
            variant=rx.cond(TaskState.status_filter == "completed", "solid", "soft"),
            color_scheme="green",
            size="2",
            on_click=TaskState.set_status_filter("completed"),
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
        # Create dialog
        _create_dialog(),
        direction="column",
        height="100%",
        width="100%",
    )
