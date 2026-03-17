"""Tests for the skill tree data model (BACK-026)."""

from __future__ import annotations

import pytest

from kaits.skill_tree import (
    SKILL_TREES,
    SkillNode,
    SkillTree,
    build_skill_node_dicts,
    get_skill_tree,
    skill_node_to_dict,
    validate_skill_tree,
)

# ---------------------------------------------------------------------------
# SkillNode creation
# ---------------------------------------------------------------------------


class TestSkillNodeCreation:
    def test_minimal_creation(self) -> None:
        node = SkillNode(name="testing", description="Write tests", category="core", required_level="junior")
        assert node.name == "testing"
        assert node.description == "Write tests"
        assert node.category == "core"
        assert node.required_level == "junior"
        assert node.prerequisites == []
        assert node.icon == ""

    def test_full_creation(self) -> None:
        node = SkillNode(
            name="architecture",
            description="Design systems",
            category="advanced",
            required_level="mid",
            prerequisites=["implementation"],
            icon="blocks",
        )
        assert node.prerequisites == ["implementation"]
        assert node.icon == "blocks"

    def test_prerequisites_default_is_empty_list(self) -> None:
        node1 = SkillNode("a", "A", "core", "junior")
        node2 = SkillNode("b", "B", "core", "junior")
        # Each instance must get its own list (not shared)
        node1.prerequisites.append("x")
        assert node2.prerequisites == []


# ---------------------------------------------------------------------------
# SkillTree.available_skills
# ---------------------------------------------------------------------------


class TestAvailableSkills:
    def _make_tree(self) -> SkillTree:
        return SkillTree(
            role="test",
            nodes=[
                SkillNode("a", "Skill A", "core", "junior"),
                SkillNode("b", "Skill B", "core", "mid"),
                SkillNode("c", "Skill C", "advanced", "mid", prerequisites=["a"]),
                SkillNode("d", "Skill D", "specialization", "senior", prerequisites=["b", "c"]),
            ],
        )

    def test_junior_no_acquired(self) -> None:
        tree = self._make_tree()
        available = tree.available_skills("junior", [])
        names = [n.name for n in available]
        assert "a" in names
        # b requires mid level
        assert "b" not in names
        # c requires mid level
        assert "c" not in names

    def test_mid_no_acquired(self) -> None:
        tree = self._make_tree()
        available = tree.available_skills("mid", [])
        names = [n.name for n in available]
        assert "a" in names  # junior level, no prereqs
        assert "b" in names  # mid level, no prereqs
        # c requires mid + prereq "a" which is not acquired
        assert "c" not in names

    def test_mid_with_a_acquired(self) -> None:
        tree = self._make_tree()
        available = tree.available_skills("mid", ["a"])
        names = [n.name for n in available]
        assert "b" in names
        assert "c" in names  # prereq "a" is now acquired
        # already acquired — should not appear
        assert "a" not in names

    def test_senior_all_prereqs_met(self) -> None:
        tree = self._make_tree()
        available = tree.available_skills("senior", ["a", "b", "c"])
        names = [n.name for n in available]
        assert "d" in names

    def test_senior_missing_prereq(self) -> None:
        tree = self._make_tree()
        # c not acquired
        available = tree.available_skills("senior", ["a", "b"])
        names = [n.name for n in available]
        assert "d" not in names

    def test_acquired_skills_excluded(self) -> None:
        tree = self._make_tree()
        available = tree.available_skills("junior", ["a"])
        assert all(n.name != "a" for n in available)

    def test_principal_level_sees_all_unlockable(self) -> None:
        tree = self._make_tree()
        # With all acquired up to d's prereqs
        available = tree.available_skills("principal", ["a", "b", "c"])
        names = [n.name for n in available]
        assert "d" in names


# ---------------------------------------------------------------------------
# SkillTree.locked_skills
# ---------------------------------------------------------------------------


class TestLockedSkills:
    def _make_tree(self) -> SkillTree:
        return SkillTree(
            role="test",
            nodes=[
                SkillNode("a", "A", "core", "junior"),
                SkillNode("b", "B", "core", "mid"),
                SkillNode("c", "C", "advanced", "mid", prerequisites=["a"]),
            ],
        )

    def test_junior_locked_includes_mid_skills(self) -> None:
        tree = self._make_tree()
        locked = tree.locked_skills("junior", [])
        locked_names = [n.name for n in locked]
        assert "b" in locked_names
        assert "c" in locked_names
        # "a" is available, not locked
        assert "a" not in locked_names

    def test_acquired_not_in_locked(self) -> None:
        tree = self._make_tree()
        locked = tree.locked_skills("mid", ["a"])
        # "a" is acquired, should not be locked
        assert all(n.name != "a" for n in locked)

    def test_available_not_in_locked(self) -> None:
        tree = self._make_tree()
        locked = tree.locked_skills("mid", ["a"])
        locked_names = [n.name for n in locked]
        # "b" and "c" are available at mid with "a" acquired
        assert "b" not in locked_names
        assert "c" not in locked_names

    def test_empty_when_all_acquired(self) -> None:
        tree = self._make_tree()
        locked = tree.locked_skills("principal", ["a", "b", "c"])
        assert locked == []

    def test_prereq_unmet_makes_locked_even_at_right_level(self) -> None:
        tree = self._make_tree()
        # "c" needs "a" but we have an agent at mid with no acquired
        locked = tree.locked_skills("mid", [])
        locked_names = [n.name for n in locked]
        assert "c" in locked_names


# ---------------------------------------------------------------------------
# get_skill_tree — role matching and fallback
# ---------------------------------------------------------------------------


class TestGetSkillTree:
    def test_returns_developer_for_developer_role(self) -> None:
        tree = get_skill_tree("developer")
        assert tree.role == "developer"

    def test_returns_pm_for_pm_role(self) -> None:
        tree = get_skill_tree("pm")
        assert tree.role == "pm"

    def test_returns_researcher_for_researcher_role(self) -> None:
        tree = get_skill_tree("researcher")
        assert tree.role == "researcher"

    def test_partial_match_in_role_string(self) -> None:
        # "Senior Developer" should match "developer"
        tree = get_skill_tree("Senior Developer")
        assert tree.role == "developer"

    def test_case_insensitive_match(self) -> None:
        tree = get_skill_tree("DEVELOPER")
        assert tree.role == "developer"

    def test_fallback_to_generic_for_unknown_role(self) -> None:
        tree = get_skill_tree("marketing-strategist")
        assert tree.role == "generic"

    def test_fallback_to_generic_for_empty_role(self) -> None:
        tree = get_skill_tree("")
        assert tree.role == "generic"

    def test_fallback_to_generic_for_gibberish(self) -> None:
        tree = get_skill_tree("xyzzy-foobar")
        assert tree.role == "generic"


# ---------------------------------------------------------------------------
# Built-in trees integrity check — no dangling prerequisites
# ---------------------------------------------------------------------------


class TestBuiltInTrees:
    @pytest.mark.parametrize("key", list(SKILL_TREES.keys()))
    def test_no_dangling_prerequisites(self, key: str) -> None:
        tree = SKILL_TREES[key]
        errors = validate_skill_tree(tree)
        assert errors == [], f"Tree '{key}' has dangling prerequisites: {errors}"

    @pytest.mark.parametrize("key", list(SKILL_TREES.keys()))
    def test_all_skills_have_valid_required_level(self, key: str) -> None:
        valid_levels = {"junior", "mid", "senior", "principal"}
        tree = SKILL_TREES[key]
        for node in tree.nodes:
            assert node.required_level in valid_levels, (
                f"Tree '{key}', skill '{node.name}' has invalid required_level '{node.required_level}'"
            )

    @pytest.mark.parametrize("key", list(SKILL_TREES.keys()))
    def test_all_skills_have_names(self, key: str) -> None:
        tree = SKILL_TREES[key]
        for node in tree.nodes:
            assert node.name, f"Tree '{key}' has a skill with an empty name"

    def test_developer_tree_has_expected_skills(self) -> None:
        tree = SKILL_TREES["developer"]
        names = [n.name for n in tree.nodes]
        assert "implementation" in names
        assert "code-review" in names
        assert "architecture" in names
        assert "system-design" in names

    def test_pm_tree_has_expected_skills(self) -> None:
        tree = SKILL_TREES["pm"]
        names = [n.name for n in tree.nodes]
        assert "task-intake" in names
        assert "strategy" in names

    def test_researcher_tree_has_expected_skills(self) -> None:
        tree = SKILL_TREES["researcher"]
        names = [n.name for n in tree.nodes]
        assert "survey" in names
        assert "thought-leadership" in names

    def test_generic_tree_has_expected_skills(self) -> None:
        tree = SKILL_TREES["generic"]
        names = [n.name for n in tree.nodes]
        assert "communication" in names
        assert "leadership" in names


# ---------------------------------------------------------------------------
# Serialisation helpers
# ---------------------------------------------------------------------------


class TestSkillNodeToDict:
    def test_serialises_all_fields(self) -> None:
        node = SkillNode("testing", "Write tests", "core", "junior", prerequisites=["a"], icon="test-tube")
        d = skill_node_to_dict(node, "acquired")
        assert d["name"] == "testing"
        assert d["description"] == "Write tests"
        assert d["category"] == "core"
        assert d["required_level"] == "junior"
        assert d["icon"] == "test-tube"
        assert d["status"] == "acquired"
        assert d["prerequisites"] == "a"

    def test_empty_prerequisites_serialised_as_empty_string(self) -> None:
        node = SkillNode("testing", "Write tests", "core", "junior")
        d = skill_node_to_dict(node, "available")
        assert d["prerequisites"] == ""

    def test_multiple_prerequisites_joined_by_comma_space(self) -> None:
        node = SkillNode("x", "X", "advanced", "mid", prerequisites=["a", "b"])
        d = skill_node_to_dict(node, "locked")
        assert d["prerequisites"] == "a, b"

    def test_all_statuses_preserved(self) -> None:
        node = SkillNode("x", "X", "core", "junior")
        for status in ("acquired", "available", "locked"):
            d = skill_node_to_dict(node, status)
            assert d["status"] == status


class TestBuildSkillNodeDicts:
    def test_returns_list_of_dicts(self) -> None:
        tree = SKILL_TREES["developer"]
        result = build_skill_node_dicts(tree, "junior", [])
        assert isinstance(result, list)
        assert all(isinstance(d, dict) for d in result)

    def test_status_acquired_when_in_acquired_list(self) -> None:
        tree = SKILL_TREES["developer"]
        result = build_skill_node_dicts(tree, "junior", ["implementation"])
        impl = next(d for d in result if d["name"] == "implementation")
        assert impl["status"] == "acquired"

    def test_status_available_when_level_and_prereqs_met(self) -> None:
        tree = SKILL_TREES["developer"]
        # "code-review" is junior, no prereqs — should be available at junior with nothing acquired
        result = build_skill_node_dicts(tree, "junior", [])
        review = next(d for d in result if d["name"] == "code-review")
        assert review["status"] == "available"

    def test_status_locked_when_level_too_low(self) -> None:
        tree = SKILL_TREES["developer"]
        # "architecture" requires mid level
        result = build_skill_node_dicts(tree, "junior", ["implementation"])
        arch = next(d for d in result if d["name"] == "architecture")
        assert arch["status"] == "locked"

    def test_status_locked_when_prereq_missing(self) -> None:
        tree = SKILL_TREES["developer"]
        # "architecture" requires "implementation" as prereq
        result = build_skill_node_dicts(tree, "mid", [])
        arch = next(d for d in result if d["name"] == "architecture")
        assert arch["status"] == "locked"

    def test_core_before_advanced_before_specialization(self) -> None:
        tree = SKILL_TREES["developer"]
        result = build_skill_node_dicts(tree, "principal", list({n.name for n in tree.nodes}))
        categories = [d["category"] for d in result]
        # Find last core and first advanced index
        core_indices = [i for i, c in enumerate(categories) if c == "core"]
        advanced_indices = [i for i, c in enumerate(categories) if c == "advanced"]
        spec_indices = [i for i, c in enumerate(categories) if c == "specialization"]
        if core_indices and advanced_indices:
            assert max(core_indices) < min(advanced_indices)
        if advanced_indices and spec_indices:
            assert max(advanced_indices) < min(spec_indices)

    def test_all_nodes_present_in_output(self) -> None:
        tree = SKILL_TREES["pm"]
        result = build_skill_node_dicts(tree, "principal", [])
        output_names = {d["name"] for d in result}
        tree_names = {n.name for n in tree.nodes}
        assert output_names == tree_names
