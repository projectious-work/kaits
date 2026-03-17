"""Tests for the Project model, DB CRUD operations, and ProjectState (BACK-052)."""

from __future__ import annotations

import pytest

from kaits.db import (
    delete_project,
    init_db,
    load_all_projects,
    load_all_tasks,
    load_project,
    load_tasks_by_project,
    save_project,
    save_task,
    update_project,
)
from kaits.projects import (
    VALID_PROJECT_STATUSES,
    ProjectDefinition,
    project_to_db_row,
    validate_project_data,
)
from kaits.state.projects import ProjectState, _project_ui_dict
from kaits.state.tasks import _task_ui_dict
from kaits.tasks import TaskDefinition

# ---------------------------------------------------------------------------
# ProjectDefinition
# ---------------------------------------------------------------------------


class TestProjectDefinition:
    def test_defaults(self):
        p = ProjectDefinition(name="kaits", goal="Ship the product.")
        assert p.name == "kaits"
        assert p.goal == "Ship the product."
        assert p.description == ""
        assert p.repo_url == ""
        assert p.status == "active"
        assert p.owner == ""
        assert p.triggers == ""
        assert p.id is None
        assert p.created_at == ""
        assert p.updated_at == ""

    def test_all_fields(self):
        p = ProjectDefinition(
            name="backend-api",
            goal="Stable REST API with 99.9% uptime",
            description="Full scope of the API project",
            repo_url="https://github.com/org/backend",
            status="paused",
            owner="developer-agent",
            triggers="deploy,review",
            id=42,
            created_at="2026-01-01T00:00:00.000Z",
            updated_at="2026-01-02T00:00:00.000Z",
        )
        assert p.name == "backend-api"
        assert p.status == "paused"
        assert p.owner == "developer-agent"
        assert p.triggers == "deploy,review"
        assert p.id == 42


class TestProjectToDbRow:
    def test_round_trip_fields(self):
        p = ProjectDefinition(
            name="test-proj",
            goal="Test goal.",
            description="Some description",
            repo_url="https://example.com",
            status="active",
            owner="human",
            triggers="t1,t2",
        )
        row = project_to_db_row(p)
        assert row["name"] == "test-proj"
        assert row["goal"] == "Test goal."
        assert row["description"] == "Some description"
        assert row["repo_url"] == "https://example.com"
        assert row["status"] == "active"
        assert row["owner"] == "human"
        assert row["triggers"] == "t1,t2"
        # id/created_at/updated_at should not be in insert dict
        assert "id" not in row
        assert "created_at" not in row


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


class TestValidateProjectData:
    def test_valid_project(self):
        assert validate_project_data({"name": "p", "goal": "G"}) == []

    def test_missing_name(self):
        errors = validate_project_data({"name": "", "goal": "G"})
        assert any("Name" in e for e in errors)

    def test_missing_goal(self):
        errors = validate_project_data({"name": "p", "goal": ""})
        assert any("Goal" in e for e in errors)

    def test_invalid_status(self):
        errors = validate_project_data({"name": "p", "goal": "G", "status": "in_progress"})
        assert any("status" in e for e in errors)

    def test_valid_statuses_accepted(self):
        for status in VALID_PROJECT_STATUSES:
            assert validate_project_data({"name": "p", "goal": "G", "status": status}) == []

    def test_whitespace_name_rejected(self):
        errors = validate_project_data({"name": "   ", "goal": "G"})
        assert any("Name" in e for e in errors)


# ---------------------------------------------------------------------------
# DB fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def db(tmp_path) -> str:
    path = str(tmp_path / "test.db")
    init_db(path)
    return path


def _make_project(**overrides) -> ProjectDefinition:
    defaults = {"name": "test-project", "goal": "Test goal."}
    defaults.update(overrides)
    return ProjectDefinition(**defaults)


def _make_task(**overrides) -> TaskDefinition:
    defaults = {"title": "Task", "goal": "Do it.", "source": "human"}
    defaults.update(overrides)
    return TaskDefinition(**defaults)


# ---------------------------------------------------------------------------
# DB CRUD
# ---------------------------------------------------------------------------


class TestSaveAndLoadProject:
    def test_save_returns_id(self, db):
        pid = save_project(_make_project(), db)
        assert isinstance(pid, int)
        assert pid > 0

    def test_load_project_by_id(self, db):
        pid = save_project(_make_project(name="my-project", goal="Ship it."), db)
        loaded = load_project(pid, db)
        assert loaded is not None
        assert loaded.name == "my-project"
        assert loaded.goal == "Ship it."
        assert loaded.id == pid
        assert loaded.status == "active"
        assert loaded.created_at != ""

    def test_load_nonexistent_returns_none(self, db):
        assert load_project(9999, db) is None

    def test_load_all_projects(self, db):
        save_project(_make_project(name="alpha"), db)
        save_project(_make_project(name="beta"), db)
        projects = load_all_projects(db)
        assert len(projects) == 2

    def test_load_all_projects_empty(self, db):
        assert load_all_projects(db) == []


class TestUpdateProject:
    def test_update_status(self, db):
        pid = save_project(_make_project(), db)
        assert update_project(pid, {"status": "paused"}, db) is True
        loaded = load_project(pid, db)
        assert loaded is not None
        assert loaded.status == "paused"

    def test_update_multiple_fields(self, db):
        pid = save_project(_make_project(), db)
        update_project(pid, {"goal": "New goal.", "owner": "alice"}, db)
        loaded = load_project(pid, db)
        assert loaded is not None
        assert loaded.goal == "New goal."
        assert loaded.owner == "alice"

    def test_update_nonexistent_returns_false(self, db):
        assert update_project(9999, {"status": "paused"}, db) is False

    def test_update_ignores_invalid_keys(self, db):
        pid = save_project(_make_project(), db)
        assert update_project(pid, {"not_a_field": "x"}, db) is False

    def test_update_sets_updated_at(self, db):
        pid = save_project(_make_project(), db)
        before = load_project(pid, db)
        assert before is not None
        update_project(pid, {"status": "completed"}, db)
        after = load_project(pid, db)
        assert after is not None
        assert after.updated_at >= before.updated_at


class TestDeleteProject:
    def test_delete_existing(self, db):
        pid = save_project(_make_project(), db)
        assert delete_project(pid, db) is True
        assert load_project(pid, db) is None

    def test_delete_nonexistent(self, db):
        assert delete_project(9999, db) is False


class TestLoadTasksByProject:
    def test_returns_tasks_for_project(self, db):
        pid = save_project(_make_project(), db)
        save_task(_make_task(project_id=pid), db)
        save_task(_make_task(project_id=pid), db)
        save_task(_make_task(), db)  # no project

        tasks = load_tasks_by_project(pid, db)
        assert len(tasks) == 2
        for t in tasks:
            assert t.project_id == pid

    def test_returns_empty_for_nonexistent_project(self, db):
        assert load_tasks_by_project(9999, db) == []

    def test_tasks_without_project_excluded(self, db):
        pid = save_project(_make_project(), db)
        save_task(_make_task(), db)  # project_id=None
        assert load_tasks_by_project(pid, db) == []


# ---------------------------------------------------------------------------
# Task integration — project_id round-trip
# ---------------------------------------------------------------------------


class TestTaskProjectIdIntegration:
    def test_task_with_project_id_round_trips(self, db):
        pid = save_project(_make_project(), db)
        tid = save_task(_make_task(project_id=pid), db)
        from kaits.db import load_task

        loaded = load_task(tid, db)
        assert loaded is not None
        assert loaded.project_id == pid

    def test_task_without_project_id_is_none(self, db):
        tid = save_task(_make_task(), db)
        from kaits.db import load_task

        loaded = load_task(tid, db)
        assert loaded is not None
        assert loaded.project_id is None

    def test_project_id_in_task_ui_dict(self, db):
        pid = save_project(_make_project(), db)
        task = TaskDefinition(title="T", goal="G", source="human", project_id=pid)
        d = _task_ui_dict(task)
        assert d["project_id"] == str(pid)

    def test_no_project_id_in_task_ui_dict(self):
        task = TaskDefinition(title="T", goal="G", source="human")
        d = _task_ui_dict(task)
        assert d["project_id"] == ""

    def test_load_all_tasks_preserves_project_id(self, db):
        pid = save_project(_make_project(), db)
        save_task(_make_task(project_id=pid), db)
        save_task(_make_task(), db)

        tasks = load_all_tasks(db)
        project_tasks = [t for t in tasks if t.project_id is not None]
        assert len(project_tasks) == 1
        assert project_tasks[0].project_id == pid


# ---------------------------------------------------------------------------
# ProjectState
# ---------------------------------------------------------------------------


def _make_state(db_path: str = ":memory:") -> ProjectState:
    state = ProjectState()  # type: ignore[call-arg]
    state._db_path = db_path
    return state


class TestProjectStateLoad:
    async def test_loads_projects(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_project(_make_project(name="alpha"), db)
        save_project(_make_project(name="beta"), db)

        state = _make_state(db)
        await state.on_load()
        assert len(state.projects_list) == 2

    async def test_empty_db_gives_empty_list(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        await state.on_load()
        assert state.projects_list == []


class TestProjectStateCreate:
    async def test_create_project(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        state.new_name = "my-project"
        state.new_goal = "Deliver the thing."
        await state.create_project()

        assert state.create_errors == []
        assert state.show_create is False
        assert len(state._projects) == 1
        assert state._projects[0].name == "my-project"
        assert state._projects[0].status == "active"

    async def test_create_validates_empty_name(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        state.new_name = ""
        state.new_goal = "G"
        await state.create_project()
        assert len(state.create_errors) > 0

    async def test_create_validates_empty_goal(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        state.new_name = "proj"
        state.new_goal = ""
        await state.create_project()
        assert len(state.create_errors) > 0


class TestProjectStateSelect:
    async def test_select_project_loads_tasks(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        pid = save_project(_make_project(), db)
        save_task(_make_task(project_id=pid), db)
        save_task(_make_task(project_id=pid), db)

        state = _make_state(db)
        await state.on_load()
        await state.select_project(str(pid))

        assert state.selected_project_id == str(pid)
        assert len(state.selected_project_tasks) == 2

    async def test_deselect_project_clears(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        pid = save_project(_make_project(), db)

        state = _make_state(db)
        await state.on_load()
        await state.select_project(str(pid))
        state.deselect_project()

        assert state.selected_project_id == ""
        assert state.selected_project_tasks == []

    async def test_has_selected_project_false_by_default(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        await state.on_load()
        assert state.has_selected_project is False

    async def test_has_selected_project_true_when_selected(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        pid = save_project(_make_project(), db)
        state = _make_state(db)
        await state.on_load()
        await state.select_project(str(pid))
        assert state.has_selected_project is True

    async def test_selected_project_var(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        pid = save_project(_make_project(name="alpha", goal="Do it."), db)
        state = _make_state(db)
        await state.on_load()
        await state.select_project(str(pid))
        p = state.selected_project
        assert p["name"] == "alpha"
        assert p["goal"] == "Do it."


class TestProjectStateFilter:
    async def test_filter_by_status(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_project(_make_project(name="active-proj", status="active"), db)
        save_project(_make_project(name="paused-proj", status="paused"), db)

        state = _make_state(db)
        await state.on_load()
        state.status_filter = "active"
        assert len(state.projects_list) == 1
        assert state.projects_list[0]["status"] == "active"

    async def test_all_filter_shows_everything(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_project(_make_project(name="a", status="active"), db)
        save_project(_make_project(name="b", status="archived"), db)

        state = _make_state(db)
        await state.on_load()
        state.status_filter = "all"
        assert len(state.projects_list) == 2


class TestProjectCounts:
    async def test_counts_by_status(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_project(_make_project(name="a", status="active"), db)
        save_project(_make_project(name="b", status="active"), db)
        save_project(_make_project(name="c", status="completed"), db)

        state = _make_state(db)
        await state.on_load()
        counts = state.project_counts
        assert counts["all"] == "3"
        assert counts["active"] == "2"
        assert counts["completed"] == "1"


class TestProjectStateUpdateStatus:
    async def test_update_project_status(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        pid = save_project(_make_project(), db)

        state = _make_state(db)
        await state.on_load()
        await state.update_project_status([str(pid), "paused"])

        loaded = load_project(pid, db)
        assert loaded is not None
        assert loaded.status == "paused"
        # State should be updated
        active_projects = [p for p in state._projects if p.id == pid]
        assert active_projects[0].status == "paused"


# ---------------------------------------------------------------------------
# _project_ui_dict helper
# ---------------------------------------------------------------------------


class TestProjectUiDict:
    def test_fields_present(self):
        p = ProjectDefinition(
            name="proj",
            goal="Goal.",
            description="Desc.",
            repo_url="https://example.com",
            status="active",
            owner="human",
            triggers="t1",
            id=5,
            created_at="2026-01-01T00:00:00.000Z",
        )
        d = _project_ui_dict(p)
        assert d["id"] == "5"
        assert d["name"] == "proj"
        assert d["goal"] == "Goal."
        assert d["description"] == "Desc."
        assert d["repo_url"] == "https://example.com"
        assert d["status"] == "active"
        assert d["owner"] == "human"
        assert d["triggers"] == "t1"
        assert d["created_at"] == "2026-01-01"

    def test_empty_owner_shows_unassigned(self):
        p = ProjectDefinition(name="p", goal="G", owner="")
        d = _project_ui_dict(p)
        assert d["owner"] == "(unassigned)"

    def test_no_id_gives_zero(self):
        p = ProjectDefinition(name="p", goal="G")
        d = _project_ui_dict(p)
        assert d["id"] == "0"
