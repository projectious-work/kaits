"""Tests for process templates — steps, templates, registry, apply (BACK-055)."""

from __future__ import annotations

from pathlib import Path

from kaits.agents import AgentDefinition
from kaits.db import init_db, save_task
from kaits.process_templates import (
    ProcessStep,
    ProcessTemplate,
    TemplateRegistry,
    apply_template,
    load_templates_from_dir,
    step_from_dict,
    template_from_yaml,
    validate_step_data,
    validate_template_data,
)
from kaits.tasks import TaskDefinition


def _agent(**kw) -> AgentDefinition:
    defaults = {"name": "dev-1", "role": "Engineer", "goal": "Build"}
    defaults.update(kw)
    return AgentDefinition(**defaults)


def _task(**kw) -> TaskDefinition:
    defaults = {"title": "Parent", "goal": "G", "source": "human", "id": 42, "priority": "high"}
    defaults.update(kw)
    return TaskDefinition(**defaults)


def _step(**kw) -> ProcessStep:
    defaults = {"name": "Do thing", "description": "Desc", "target_role": "engineering"}
    defaults.update(kw)
    return ProcessStep(**defaults)


def _template(**kw) -> ProcessTemplate:
    defaults = {
        "name": "test-template",
        "description": "Test",
        "category": "development",
        "steps": [_step()],
    }
    defaults.update(kw)
    return ProcessTemplate(**defaults)


def _agents(*items: AgentDefinition) -> dict[str, AgentDefinition]:
    return {a.name: a for a in items}


# ---------------------------------------------------------------------------
# ProcessStep
# ---------------------------------------------------------------------------


class TestProcessStep:
    def test_defaults(self):
        s = ProcessStep(name="S", description="D", target_role="eng")
        assert s.expected_duration == ""
        assert s.requires_review is False
        assert s.handoff_notes == ""

    def test_all_fields(self):
        s = ProcessStep(
            name="S",
            description="D",
            target_role="eng",
            expected_duration="1d",
            requires_review=True,
            handoff_notes="Notes",
        )
        assert s.requires_review is True
        assert s.handoff_notes == "Notes"


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


class TestValidation:
    def test_valid_template(self):
        data = {
            "name": "t",
            "description": "d",
            "category": "development",
            "steps": [{"name": "s", "description": "d", "target_role": "eng"}],
        }
        assert validate_template_data(data) == []

    def test_missing_name(self):
        data = {
            "description": "d",
            "category": "development",
            "steps": [{"name": "s", "description": "d", "target_role": "e"}],
        }
        errors = validate_template_data(data)
        assert any("name" in e.lower() for e in errors)

    def test_missing_steps(self):
        data = {"name": "t", "description": "d", "category": "development"}
        errors = validate_template_data(data)
        assert any("step" in e.lower() for e in errors)

    def test_empty_steps(self):
        data = {"name": "t", "description": "d", "category": "development", "steps": []}
        errors = validate_template_data(data)
        assert any("step" in e.lower() for e in errors)

    def test_invalid_category(self):
        data = {
            "name": "t",
            "description": "d",
            "category": "invalid",
            "steps": [{"name": "s", "description": "d", "target_role": "e"}],
        }
        errors = validate_template_data(data)
        assert any("category" in e.lower() for e in errors)

    def test_step_missing_target_role(self):
        errors = validate_step_data({"name": "s", "description": "d"}, 0)
        assert any("target_role" in e.lower() for e in errors)

    def test_step_valid(self):
        errors = validate_step_data({"name": "s", "description": "d", "target_role": "e"}, 0)
        assert errors == []


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------


class TestRegistry:
    def test_register_and_get(self):
        reg = TemplateRegistry()
        t = _template(name="test")
        reg.register(t)
        assert reg.get("test") is t

    def test_get_unknown(self):
        reg = TemplateRegistry()
        assert reg.get("nope") is None

    def test_list_all_sorted(self):
        reg = TemplateRegistry()
        reg.register(_template(name="zeta"))
        reg.register(_template(name="alpha"))
        names = [t.name for t in reg.list_all()]
        assert names == ["alpha", "zeta"]

    def test_list_by_category(self):
        reg = TemplateRegistry()
        reg.register(_template(name="dev1", category="development"))
        reg.register(_template(name="res1", category="research"))
        devs = reg.list_by_category("development")
        assert len(devs) == 1
        assert devs[0].name == "dev1"

    def test_duplicate_overwrites(self):
        reg = TemplateRegistry()
        reg.register(_template(name="t", description="v1"))
        reg.register(_template(name="t", description="v2"))
        assert reg.get("t").description == "v2"


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------


class TestParsing:
    def test_step_from_dict(self):
        s = step_from_dict({"name": "S", "description": "D", "target_role": "eng", "requires_review": True})
        assert s.name == "S"
        assert s.requires_review is True

    def test_template_from_yaml(self):
        data = {
            "name": "t",
            "description": "d",
            "category": "research",
            "tags": ["spike"],
            "steps": [{"name": "s", "description": "d", "target_role": "eng"}],
        }
        t = template_from_yaml(data)
        assert t.name == "t"
        assert t.category == "research"
        assert len(t.steps) == 1
        assert t.tags == ["spike"]


# ---------------------------------------------------------------------------
# Load from directory
# ---------------------------------------------------------------------------


class TestLoadFromDir:
    def test_empty_dir(self, tmp_path):
        assert load_templates_from_dir(tmp_path) == 0

    def test_nonexistent_dir(self, tmp_path):
        assert load_templates_from_dir(tmp_path / "nope") == 0

    def test_valid_yaml(self, tmp_path):
        (tmp_path / "test.yaml").write_text(
            "name: test\ndescription: d\ncategory: development\n"
            "steps:\n  - name: s\n    description: d\n    target_role: eng\n"
        )
        count = load_templates_from_dir(tmp_path)
        assert count == 1

    def test_invalid_yaml_skipped(self, tmp_path):
        (tmp_path / "bad.yaml").write_text("name: bad\n")  # missing required fields
        (tmp_path / "good.yaml").write_text(
            "name: good\ndescription: d\ncategory: development\n"
            "steps:\n  - name: s\n    description: d\n    target_role: eng\n"
        )
        count = load_templates_from_dir(tmp_path)
        assert count == 1

    def test_built_in_templates_load(self):
        """Verify the shipped templates/ directory loads successfully."""
        templates_dir = Path(__file__).parent.parent / "kaits" / "data" / "templates"
        if templates_dir.exists():
            count = load_templates_from_dir(templates_dir)
            assert count >= 3  # feature-development, bug-fix, research-spike


# ---------------------------------------------------------------------------
# Apply template
# ---------------------------------------------------------------------------


class TestApplyTemplate:
    def test_returns_application(self):
        agents = _agents(_agent(name="dev-1", department="engineering"))
        parent = _task(id=42)
        template = _template(steps=[_step(target_role="engineering")])
        result = apply_template(parent, template, agents)
        assert result.parent_task_id == 42
        assert result.template_name == "test-template"

    def test_one_child_per_step(self):
        agents = _agents(_agent(name="dev-1", department="engineering"))
        parent = _task(id=1)
        template = _template(steps=[_step(), _step(name="Step 2"), _step(name="Step 3")])
        result = apply_template(parent, template, agents)
        assert len(result.child_tasks) == 3

    def test_first_child_ready_rest_draft(self):
        agents = _agents(_agent(name="dev-1", department="engineering"))
        parent = _task(id=1)
        template = _template(steps=[_step(), _step(name="S2")])
        result = apply_template(parent, template, agents)
        assert result.child_tasks[0].status == "ready"
        assert result.child_tasks[1].status == "draft"

    def test_parent_id_set(self):
        agents = _agents(_agent(name="dev-1", department="engineering"))
        parent = _task(id=99)
        result = apply_template(parent, _template(), agents)
        assert all(c.parent_id == 99 for c in result.child_tasks)

    def test_inherits_project_id(self):
        agents = _agents(_agent(name="dev-1", department="engineering"))
        parent = _task(id=1, project_id=7)
        result = apply_template(parent, _template(), agents)
        assert all(c.project_id == 7 for c in result.child_tasks)

    def test_inherits_priority(self):
        agents = _agents(_agent(name="dev-1", department="engineering"))
        parent = _task(id=1, priority="high")
        result = apply_template(parent, _template(), agents)
        assert all(c.priority == "high" for c in result.child_tasks)

    def test_target_resolved_from_department(self):
        agents = _agents(
            _agent(name="lead-dev", department="engineering", reports_to=""),
            _agent(name="junior", department="engineering", reports_to="lead-dev"),
        )
        parent = _task(id=1)
        template = _template(steps=[_step(target_role="engineering")])
        result = apply_template(parent, template, agents)
        # Should resolve to department head
        assert result.child_tasks[0].target == "lead-dev"

    def test_unresolved_target(self):
        agents = _agents(_agent(name="dev-1", department="engineering"))
        parent = _task(id=1)
        template = _template(steps=[_step(target_role="marketing")])
        result = apply_template(parent, template, agents)
        assert "marketing" in result.unresolved_targets
        # Child still created with unresolved target
        assert result.child_tasks[0].target == "marketing"

    def test_requires_review_propagated(self):
        agents = _agents(_agent(name="dev-1", department="engineering"))
        parent = _task(id=1)
        template = _template(steps=[_step(requires_review=True)])
        result = apply_template(parent, template, agents)
        assert result.child_tasks[0].requires_human_review is True

    def test_handoff_notes_in_context(self):
        agents = _agents(_agent(name="dev-1", department="engineering"))
        parent = _task(id=1)
        template = _template(steps=[_step(handoff_notes="Check the logs")])
        result = apply_template(parent, template, agents)
        assert result.child_tasks[0].context == "Check the logs"

    def test_title_formatted(self):
        agents = _agents(_agent(name="dev-1", department="engineering"))
        parent = _task(id=1)
        template = _template(steps=[_step(name="Do thing"), _step(name="Review")])
        result = apply_template(parent, template, agents)
        assert result.child_tasks[0].title == "[1/2] Do thing"
        assert result.child_tasks[1].title == "[2/2] Review"

    def test_source_propagated(self):
        agents = _agents(_agent(name="dev-1", department="engineering"))
        parent = _task(id=1)
        result = apply_template(parent, _template(), agents, source="pm-agent")
        assert all(c.source == "pm-agent" for c in result.child_tasks)

    def test_empty_steps(self):
        agents = _agents(_agent(name="dev-1"))
        parent = _task(id=1)
        template = _template(steps=[])
        result = apply_template(parent, template, agents)
        assert result.child_tasks == []
        assert result.unresolved_targets == []


# ---------------------------------------------------------------------------
# Integration: apply + persist
# ---------------------------------------------------------------------------


class TestApplyAndPersist:
    def test_child_tasks_persist_with_parent_id(self, tmp_path):
        from kaits.db import load_all_tasks

        db = str(tmp_path / "test.db")
        init_db(db)
        parent = _task(id=None, title="Feature X")
        parent_id = save_task(parent, db)

        agents = _agents(_agent(name="dev-1", department="engineering"))
        parent.id = parent_id
        result = apply_template(parent, _template(steps=[_step(), _step(name="S2")]), agents)

        for child in result.child_tasks:
            save_task(child, db)

        all_tasks = load_all_tasks(db)
        children = [t for t in all_tasks if t.parent_id == parent_id]
        assert len(children) == 2
