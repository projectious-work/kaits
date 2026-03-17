"""Project list component — project overview with filtering and creation (BACK-052)."""

import reflex as rx

from kaits.projects import VALID_PROJECT_STATUSES
from kaits.state.projects import ProjectState


def _status_color(status: rx.Var[str]) -> rx.Var[str]:
    """Map project status to a Radix color scheme."""
    return rx.match(
        status,
        ("active", "green"),
        ("paused", "orange"),
        ("completed", "blue"),
        ("archived", "gray"),
        "gray",
    )


def _project_row(project: dict[str, str]) -> rx.Component:
    """A single project row in the project overview."""
    return rx.card(
        rx.flex(
            rx.flex(
                rx.text(project["name"], size="3", weight="medium"),
                rx.badge(project["status"], color_scheme=_status_color(project["status"])),
                rx.cond(
                    project["repo_url"] != "",
                    rx.link(
                        rx.icon("external-link", size=12),
                        href=project["repo_url"],
                        is_external=True,
                        color_scheme="gray",
                    ),
                ),
                spacing="2",
                align="center",
                wrap="wrap",
            ),
            rx.text(project["goal"], size="2", color_scheme="gray"),
            rx.flex(
                rx.cond(
                    project["owner"] != "(unassigned)",
                    rx.text(
                        rx.icon("user", size=12),
                        " ",
                        project["owner"],
                        size="1",
                        color_scheme="gray",
                    ),
                ),
                rx.text(project["created_at"], size="1", color_scheme="gray"),
                rx.flex(
                    rx.select(
                        list(VALID_PROJECT_STATUSES),
                        value=project["status"],
                        on_change=lambda val: ProjectState.update_project_status([project["id"], val]),
                        size="1",
                    ),
                    rx.button(
                        rx.icon("chevron-right", size=12),
                        variant="ghost",
                        size="1",
                        on_click=ProjectState.select_project(project["id"]),
                    ),
                    spacing="1",
                    align="center",
                ),
                spacing="3",
                align="center",
                justify="between",
                width="100%",
            ),
            direction="column",
            spacing="2",
        ),
        width="100%",
        cursor="pointer",
        on_click=ProjectState.select_project(project["id"]),
    )


def _project_detail_panel() -> rx.Component:
    """Detail panel showing the selected project info and its tasks."""
    return rx.cond(
        ProjectState.has_selected_project,
        rx.flex(
            # Detail header
            rx.flex(
                rx.heading(ProjectState.selected_project.get("name", ""), size="4"),
                rx.spacer(),
                rx.icon_button(
                    rx.icon("x", size=14),
                    variant="ghost",
                    size="1",
                    on_click=ProjectState.deselect_project,
                    aria_label="Close detail panel",
                ),
                align="center",
                padding="16px",
                border_bottom="1px solid var(--gray-5)",
            ),
            # Project metadata
            rx.flex(
                rx.badge(
                    ProjectState.selected_project.get("status", ""),
                    color_scheme=_status_color(ProjectState.selected_project.get("status", "")),
                ),
                rx.text(ProjectState.selected_project.get("goal", ""), size="2", color_scheme="gray"),
                rx.cond(
                    ProjectState.selected_project.get("description", "") != "",
                    rx.text(ProjectState.selected_project.get("description", ""), size="2"),
                ),
                rx.cond(
                    ProjectState.selected_project.get("repo_url", "") != "",
                    rx.link(
                        rx.icon("external-link", size=12),
                        " ",
                        ProjectState.selected_project.get("repo_url", ""),
                        href=ProjectState.selected_project.get("repo_url", ""),
                        is_external=True,
                        size="2",
                    ),
                ),
                rx.text(
                    rx.icon("user", size=12),
                    " ",
                    ProjectState.selected_project.get("owner", ""),
                    size="1",
                    color_scheme="gray",
                ),
                direction="column",
                spacing="2",
                padding="16px",
                border_bottom="1px solid var(--gray-5)",
            ),
            # Project tasks
            rx.flex(
                rx.text("Tasks", size="2", weight="medium", padding_x="16px", padding_top="12px"),
                rx.cond(
                    ProjectState.selected_project_tasks.length() > 0,
                    rx.flex(
                        rx.foreach(
                            ProjectState.selected_project_tasks,
                            lambda t: rx.flex(
                                rx.text(t["title"], size="2"),
                                rx.badge(t["status"], size="1", variant="outline"),
                                spacing="2",
                                align="center",
                                justify="between",
                                padding_x="16px",
                                padding_y="6px",
                                border_bottom="1px solid var(--gray-4)",
                            ),
                        ),
                        direction="column",
                        width="100%",
                    ),
                    rx.text(
                        "No tasks in this project.",
                        size="2",
                        color_scheme="gray",
                        padding="16px",
                    ),
                ),
                direction="column",
                width="100%",
            ),
            direction="column",
            width="320px",
            min_width="320px",
            height="100%",
            border_left="1px solid var(--gray-5)",
            bg="var(--gray-2)",
            overflow_y="auto",
        ),
    )


def _filter_tabs() -> rx.Component:
    """Status filter tabs."""
    counts = ProjectState.project_counts
    return rx.flex(
        rx.button(
            "All ",
            counts.get("all", "0"),
            variant=rx.cond(ProjectState.status_filter == "all", "solid", "soft"),
            size="2",
            on_click=ProjectState.set_status_filter("all"),
        ),
        rx.button(
            "Active ",
            counts.get("active", "0"),
            variant=rx.cond(ProjectState.status_filter == "active", "solid", "soft"),
            color_scheme="green",
            size="2",
            on_click=ProjectState.set_status_filter("active"),
        ),
        rx.button(
            "Paused ",
            counts.get("paused", "0"),
            variant=rx.cond(ProjectState.status_filter == "paused", "solid", "soft"),
            color_scheme="orange",
            size="2",
            on_click=ProjectState.set_status_filter("paused"),
        ),
        rx.button(
            "Completed ",
            counts.get("completed", "0"),
            variant=rx.cond(ProjectState.status_filter == "completed", "solid", "soft"),
            color_scheme="blue",
            size="2",
            on_click=ProjectState.set_status_filter("completed"),
        ),
        rx.button(
            "Archived ",
            counts.get("archived", "0"),
            variant=rx.cond(ProjectState.status_filter == "archived", "solid", "soft"),
            color_scheme="gray",
            size="2",
            on_click=ProjectState.set_status_filter("archived"),
        ),
        spacing="2",
        wrap="wrap",
    )


def _create_dialog() -> rx.Component:
    """Project creation dialog."""
    return rx.dialog.root(
        rx.dialog.content(
            rx.flex(
                rx.dialog.title("New Project"),
                rx.separator(),
                rx.flex(
                    rx.text("Name", size="2", weight="medium"),
                    rx.input(
                        value=ProjectState.new_name,
                        placeholder="Unique project identifier",
                        on_change=ProjectState.set_new_name,
                        size="3",
                    ),
                    direction="column",
                    spacing="1",
                ),
                rx.flex(
                    rx.text("Goal", size="2", weight="medium"),
                    rx.text_area(
                        value=ProjectState.new_goal,
                        placeholder="What does success look like?",
                        on_change=ProjectState.set_new_goal,
                        size="3",
                        rows="2",
                    ),
                    direction="column",
                    spacing="1",
                ),
                rx.flex(
                    rx.text("Description", size="2", weight="medium"),
                    rx.text_area(
                        value=ProjectState.new_description,
                        placeholder="Scope, context, constraints...",
                        on_change=ProjectState.set_new_description,
                        size="3",
                        rows="3",
                    ),
                    direction="column",
                    spacing="1",
                ),
                rx.flex(
                    rx.text("Repository URL", size="2", weight="medium"),
                    rx.input(
                        value=ProjectState.new_repo_url,
                        placeholder="https://github.com/org/repo",
                        on_change=ProjectState.set_new_repo_url,
                        size="3",
                    ),
                    direction="column",
                    spacing="1",
                ),
                rx.flex(
                    rx.text("Owner", size="2", weight="medium"),
                    rx.input(
                        value=ProjectState.new_owner,
                        placeholder="Agent name or 'human'",
                        on_change=ProjectState.set_new_owner,
                        size="3",
                    ),
                    direction="column",
                    spacing="1",
                ),
                # Errors
                rx.cond(
                    ProjectState.create_errors.length() > 0,
                    rx.callout(
                        rx.foreach(ProjectState.create_errors, lambda e: rx.text(e, size="2")),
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
                    rx.button("Create Project", color_scheme="green", on_click=ProjectState.create_project, size="3"),
                    width="100%",
                    align="center",
                ),
                direction="column",
                spacing="3",
            ),
            max_width="500px",
        ),
        open=ProjectState.show_create,
        on_open_change=lambda open: rx.cond(open, ProjectState.open_create, ProjectState.close_create),
    )


def project_overview() -> rx.Component:
    """Full project overview page content (BACK-052)."""
    return rx.flex(
        # Main content area
        rx.flex(
            # Header
            rx.flex(
                rx.heading("Projects", size="5"),
                rx.spacer(),
                rx.button(
                    rx.icon("plus", size=16),
                    "New Project",
                    on_click=ProjectState.open_create,
                    size="3",
                ),
                align="center",
                padding="16px",
                border_bottom="1px solid var(--gray-5)",
                width="100%",
            ),
            # Filters
            rx.box(_filter_tabs(), padding="16px"),
            # Project list
            rx.scroll_area(
                rx.flex(
                    rx.cond(
                        ProjectState.projects_list.length() > 0,
                        rx.foreach(ProjectState.projects_list, _project_row),
                        rx.flex(
                            rx.text("No projects yet.", size="3", color_scheme="gray"),
                            rx.text("Click 'New Project' to create one.", size="2", color_scheme="gray"),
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
            direction="column",
            flex="1",
            height="100%",
            overflow="hidden",
        ),
        # Detail panel (right side)
        _project_detail_panel(),
        # Create dialog
        _create_dialog(),
        direction="row",
        height="100%",
        width="100%",
    )
