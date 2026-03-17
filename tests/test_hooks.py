"""Tests for the lifecycle hooks / trigger system (BACK-053)."""

from __future__ import annotations

import pytest

from kaits.db import init_db
from kaits.event_log import EVENT_TRIGGER_FIRED, count_events
from kaits.hooks import (
    TriggerDefinition,
    TriggerRegistry,
    activate_trigger,
    build_trigger_catalog,
    get_trigger_registry,
    load_triggers_from_dir,
    register_trigger,
    trigger_from_yaml,
    validate_trigger_data,
)
from kaits.tasks import TaskDefinition, task_to_db_row

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def db(tmp_path) -> str:
    path = str(tmp_path / "test.db")
    init_db(path)
    return path


@pytest.fixture(autouse=True)
def clean_registry():
    """Reset the module-level registry before and after each test."""
    registry = get_trigger_registry()
    # Save existing state
    before = dict(registry._triggers)
    registry._triggers.clear()
    yield
    # Restore
    registry._triggers.clear()
    registry._triggers.update(before)


def _make_trigger(**kw) -> TriggerDefinition:
    defaults = {
        "name": "/test",
        "description": "A test trigger",
        "keywords": ["test", "check"],
        "process_ref": "context/processes/test.md",
    }
    defaults.update(kw)
    return TriggerDefinition(**defaults)


# ---------------------------------------------------------------------------
# TriggerDefinition
# ---------------------------------------------------------------------------


class TestTriggerDefinition:
    def test_required_fields(self):
        t = _make_trigger()
        assert t.name == "/test"
        assert t.description == "A test trigger"
        assert t.keywords == ["test", "check"]
        assert t.process_ref == "context/processes/test.md"

    def test_enabled_default_true(self):
        t = _make_trigger()
        assert t.enabled is True

    def test_can_set_disabled(self):
        t = _make_trigger(enabled=False)
        assert t.enabled is False


# ---------------------------------------------------------------------------
# TriggerRegistry
# ---------------------------------------------------------------------------


class TestTriggerRegistry:
    def test_register_and_get(self):
        r = TriggerRegistry()
        t = _make_trigger(name="/release")
        r.register(t)
        assert r.get("/release") is t

    def test_unregister(self):
        r = TriggerRegistry()
        t = _make_trigger(name="/release")
        r.register(t)
        r.unregister("/release")
        assert r.get("/release") is None

    def test_unregister_nonexistent_is_noop(self):
        r = TriggerRegistry()
        r.unregister("/nonexistent")  # should not raise

    def test_get_returns_none_for_unknown(self):
        r = TriggerRegistry()
        assert r.get("/unknown") is None

    def test_list_all_sorted(self):
        r = TriggerRegistry()
        r.register(_make_trigger(name="/zzz"))
        r.register(_make_trigger(name="/aaa"))
        r.register(_make_trigger(name="/mmm"))
        names = [t.name for t in r.list_all()]
        assert names == ["/aaa", "/mmm", "/zzz"]

    def test_list_all_empty(self):
        r = TriggerRegistry()
        assert r.list_all() == []


class TestTriggerRegistryFindByKeywords:
    def test_matches_keyword_in_text(self):
        r = TriggerRegistry()
        r.register(_make_trigger(name="/release", keywords=["release", "ship"]))
        matches = r.find_by_keywords("I want to release v1.0")
        assert len(matches) == 1
        assert matches[0].name == "/release"

    def test_case_insensitive(self):
        r = TriggerRegistry()
        r.register(_make_trigger(name="/release", keywords=["release"]))
        matches = r.find_by_keywords("RELEASE the product")
        assert len(matches) == 1

    def test_skips_disabled_triggers(self):
        r = TriggerRegistry()
        r.register(_make_trigger(name="/release", keywords=["release"], enabled=False))
        matches = r.find_by_keywords("release the product")
        assert matches == []

    def test_returns_empty_for_no_match(self):
        r = TriggerRegistry()
        r.register(_make_trigger(name="/release", keywords=["release"]))
        matches = r.find_by_keywords("nothing relevant here")
        assert matches == []

    def test_matches_multiple_triggers(self):
        r = TriggerRegistry()
        r.register(_make_trigger(name="/release", keywords=["ship"]))
        r.register(_make_trigger(name="/quality-gate", keywords=["ship", "done"]))
        matches = r.find_by_keywords("ready to ship")
        assert len(matches) == 2


# ---------------------------------------------------------------------------
# YAML loading
# ---------------------------------------------------------------------------


class TestLoadTriggersFromDir:
    def test_loads_yaml_files(self, tmp_path):
        content = (
            "name: /release\ndescription: Full release\n"
            "keywords: [release]\nprocess_ref: processes/release.md\nenabled: true\n"
        )
        (tmp_path / "rel.yaml").write_text(content)
        count = load_triggers_from_dir(tmp_path)
        assert count == 1
        assert get_trigger_registry().get("/release") is not None

    def test_skips_invalid_yaml(self, tmp_path):
        (tmp_path / "bad.yaml").write_text("name: ''\ndescription: ''\nprocess_ref: ''\n")
        count = load_triggers_from_dir(tmp_path)
        assert count == 0

    def test_returns_count(self, tmp_path):
        for i in range(3):
            (tmp_path / f"t{i}.yaml").write_text(
                f"name: /trigger-{i}\ndescription: Trigger {i}\nkeywords: [t{i}]\nprocess_ref: proc.md\n"
            )
        count = load_triggers_from_dir(tmp_path)
        assert count == 3

    def test_empty_directory(self, tmp_path):
        count = load_triggers_from_dir(tmp_path)
        assert count == 0

    def test_skips_malformed_yaml(self, tmp_path):
        (tmp_path / "broken.yaml").write_text(": invalid: yaml: [unclosed\n")
        count = load_triggers_from_dir(tmp_path)
        assert count == 0


class TestTriggerFromYaml:
    def test_parses_all_fields(self):
        data = {
            "name": "/release",
            "description": "Full release cycle",
            "keywords": ["release", "ship", "tag"],
            "process_ref": "context/processes/release.md",
            "enabled": False,
        }
        t = trigger_from_yaml(data)
        assert t.name == "/release"
        assert t.description == "Full release cycle"
        assert t.keywords == ["release", "ship", "tag"]
        assert t.process_ref == "context/processes/release.md"
        assert t.enabled is False

    def test_defaults_enabled_to_true(self):
        data = {
            "name": "/release",
            "description": "Full release",
            "keywords": [],
            "process_ref": "proc.md",
        }
        t = trigger_from_yaml(data)
        assert t.enabled is True


class TestValidateTriggerData:
    def test_valid_data(self):
        data = {"name": "/release", "description": "Desc", "process_ref": "proc.md"}
        assert validate_trigger_data(data) == []

    def test_missing_name(self):
        data = {"name": "", "description": "Desc", "process_ref": "proc.md"}
        errors = validate_trigger_data(data)
        assert any("name" in e for e in errors)

    def test_missing_description(self):
        data = {"name": "/release", "description": "", "process_ref": "proc.md"}
        errors = validate_trigger_data(data)
        assert any("description" in e for e in errors)

    def test_missing_process_ref(self):
        data = {"name": "/release", "description": "Desc", "process_ref": ""}
        errors = validate_trigger_data(data)
        assert any("process_ref" in e for e in errors)

    def test_all_missing(self):
        errors = validate_trigger_data({})
        assert len(errors) == 3


# ---------------------------------------------------------------------------
# activate_trigger
# ---------------------------------------------------------------------------


class TestActivateTrigger:
    def test_logs_trigger_fired_event(self, db):
        register_trigger(_make_trigger(name="/test-trigger"))
        activate_trigger("/test-trigger", activated_by="human", db_path=db)
        assert count_events(event_type=EVENT_TRIGGER_FIRED, db_path=db) == 1

    def test_returns_none_for_unknown_trigger(self, db):
        result = activate_trigger("/nonexistent", db_path=db)
        assert result is None

    def test_returns_activation_with_timestamp(self, db):
        register_trigger(_make_trigger(name="/test-trigger"))
        activation = activate_trigger("/test-trigger", db_path=db)
        assert activation is not None
        assert activation.trigger_name == "/test-trigger"
        assert activation.timestamp != ""

    def test_activation_stores_task_id(self, db):
        register_trigger(_make_trigger(name="/test-trigger"))
        activation = activate_trigger("/test-trigger", task_id=42, db_path=db)
        assert activation is not None
        assert activation.task_id == 42

    def test_activation_stores_activated_by(self, db):
        register_trigger(_make_trigger(name="/test-trigger"))
        activation = activate_trigger("/test-trigger", activated_by="agent-suggested", db_path=db)
        assert activation is not None
        assert activation.activated_by == "agent-suggested"

    def test_no_event_logged_for_unknown_trigger(self, db):
        activate_trigger("/nonexistent", db_path=db)
        assert count_events(event_type=EVENT_TRIGGER_FIRED, db_path=db) == 0


# ---------------------------------------------------------------------------
# build_trigger_catalog
# ---------------------------------------------------------------------------


class TestBuildTriggerCatalog:
    def test_empty_when_no_triggers(self):
        catalog = build_trigger_catalog()
        assert catalog == ""

    def test_returns_formatted_markdown(self):
        register_trigger(_make_trigger(name="/release", description="Full release", keywords=["release", "ship"]))
        catalog = build_trigger_catalog()
        assert "/release" in catalog
        assert "Full release" in catalog
        assert "release" in catalog

    def test_skips_disabled_triggers(self):
        register_trigger(_make_trigger(name="/disabled", enabled=False))
        register_trigger(_make_trigger(name="/enabled", description="Enabled", enabled=True))
        catalog = build_trigger_catalog()
        assert "/disabled" not in catalog
        assert "/enabled" in catalog

    def test_includes_catalog_header(self):
        register_trigger(_make_trigger(name="/release"))
        catalog = build_trigger_catalog()
        assert "TRIGGER CATALOG" in catalog


# ---------------------------------------------------------------------------
# Task triggers field — DB round-trip
# ---------------------------------------------------------------------------


class TestTaskTriggersField:
    def test_round_trips_through_db_row(self):
        task = TaskDefinition(
            title="Release v2",
            goal="Ship v2",
            source="human",
            triggers="/release,/quality-gate",
        )
        row = task_to_db_row(task)
        assert row["triggers"] == "/release,/quality-gate"

    def test_empty_triggers_default(self):
        task = TaskDefinition(title="T", goal="G", source="human")
        row = task_to_db_row(task)
        assert row["triggers"] == ""


# ---------------------------------------------------------------------------
# DB migration — triggers column
# ---------------------------------------------------------------------------


class TestDbMigrationTriggers:
    def test_triggers_column_exists_after_init(self, db):
        import sqlite3

        conn = sqlite3.connect(db)
        cursor = conn.execute("PRAGMA table_info(tasks)")
        columns = {row[1] for row in cursor.fetchall()}
        conn.close()
        assert "triggers" in columns

    def test_save_and_load_task_with_triggers(self, db):
        from kaits.db import load_task, save_task

        task = TaskDefinition(
            title="Release v2",
            goal="Ship it",
            source="human",
            triggers="/release",
        )
        task_id = save_task(task, db)
        loaded = load_task(task_id, db)
        assert loaded is not None
        assert loaded.triggers == "/release"
