"""Skill tree data model — role-based trees with unlock/lock states (DEC-019, BACK-026)."""

from __future__ import annotations

from dataclasses import dataclass, field

from kaits.progression import LEVEL_ORDER, level_index


@dataclass
class SkillNode:
    """A single skill in the skill tree."""

    name: str
    description: str
    category: str  # "core", "advanced", or "specialization"
    required_level: str  # minimum level to unlock: junior/mid/senior/principal
    prerequisites: list[str] = field(default_factory=list)  # skill names required first
    icon: str = ""  # lucide icon name for UI


@dataclass
class SkillTree:
    """A role-based skill tree."""

    role: str
    nodes: list[SkillNode]

    def available_skills(self, level: str, acquired: list[str]) -> list[SkillNode]:
        """Skills that can be unlocked at the given level with current skills.

        A skill is available when:
        - The agent's level >= the skill's required_level
        - All prerequisites are in the acquired list
        - The skill is not already acquired
        """
        acquired_set = set(acquired)
        agent_idx = level_index(level)
        result: list[SkillNode] = []
        for node in self.nodes:
            if node.name in acquired_set:
                continue
            if agent_idx < level_index(node.required_level):
                continue
            if not all(prereq in acquired_set for prereq in node.prerequisites):
                continue
            result.append(node)
        return result

    def locked_skills(self, level: str, acquired: list[str]) -> list[SkillNode]:
        """Skills that exist but can't be unlocked yet (level or prereq missing).

        A skill is locked when it is not acquired and not available.
        """
        acquired_set = set(acquired)
        available_names = {n.name for n in self.available_skills(level, acquired)}
        return [n for n in self.nodes if n.name not in acquired_set and n.name not in available_names]


# ---------------------------------------------------------------------------
# Built-in skill trees per role
# ---------------------------------------------------------------------------

SKILL_TREES: dict[str, SkillTree] = {
    "developer": SkillTree(
        role="developer",
        nodes=[
            SkillNode("code-review", "Review and critique code", "core", "junior", icon="eye"),
            SkillNode("implementation", "Write production code", "core", "junior", icon="code"),
            SkillNode("testing", "Write and run tests", "core", "junior", icon="test-tube"),
            SkillNode(
                "architecture",
                "Design system architecture",
                "advanced",
                "mid",
                ["implementation"],
                icon="blocks",
            ),
            SkillNode(
                "refactoring",
                "Improve existing code structure",
                "advanced",
                "mid",
                ["code-review", "implementation"],
                icon="shuffle",
            ),
            SkillNode(
                "performance",
                "Optimize for speed and efficiency",
                "advanced",
                "senior",
                ["architecture"],
                icon="gauge",
            ),
            SkillNode(
                "mentoring",
                "Guide junior agents",
                "specialization",
                "senior",
                ["code-review", "testing"],
                icon="graduation-cap",
            ),
            SkillNode(
                "system-design",
                "Design complex distributed systems",
                "specialization",
                "principal",
                ["architecture", "performance"],
                icon="network",
            ),
        ],
    ),
    "pm": SkillTree(
        role="pm",
        nodes=[
            SkillNode("task-intake", "Capture and structure work requests", "core", "junior", icon="inbox"),
            SkillNode("prioritization", "Order work by impact and urgency", "core", "junior", icon="list-ordered"),
            SkillNode(
                "delegation",
                "Assign work to the right agents",
                "core",
                "mid",
                ["task-intake"],
                icon="send",
            ),
            SkillNode(
                "roadmap",
                "Plan multi-sprint feature delivery",
                "advanced",
                "mid",
                ["prioritization"],
                icon="map",
            ),
            SkillNode(
                "stakeholder-mgmt",
                "Manage expectations and communicate",
                "advanced",
                "senior",
                ["delegation"],
                icon="users",
            ),
            SkillNode(
                "strategy",
                "Define product direction",
                "specialization",
                "principal",
                ["roadmap", "stakeholder-mgmt"],
                icon="compass",
            ),
        ],
    ),
    "researcher": SkillTree(
        role="researcher",
        nodes=[
            SkillNode("survey", "Research and summarize existing work", "core", "junior", icon="search"),
            SkillNode("analysis", "Deep-dive into specific topics", "core", "junior", icon="microscope"),
            SkillNode(
                "synthesis",
                "Combine findings into actionable insights",
                "advanced",
                "mid",
                ["survey", "analysis"],
                icon="combine",
            ),
            SkillNode(
                "recommendation",
                "Make informed technical recommendations",
                "advanced",
                "senior",
                ["synthesis"],
                icon="lightbulb",
            ),
            SkillNode(
                "thought-leadership",
                "Pioneer new approaches",
                "specialization",
                "principal",
                ["recommendation"],
                icon="rocket",
            ),
        ],
    ),
    "generic": SkillTree(
        role="generic",
        nodes=[
            SkillNode("communication", "Clear written and verbal output", "core", "junior", icon="message-square"),
            SkillNode("collaboration", "Work effectively with other agents", "core", "junior", icon="handshake"),
            SkillNode(
                "problem-solving",
                "Break down and solve complex problems",
                "advanced",
                "mid",
                ["communication"],
                icon="puzzle",
            ),
            SkillNode(
                "leadership",
                "Guide and coordinate teams",
                "specialization",
                "senior",
                ["collaboration", "problem-solving"],
                icon="crown",
            ),
        ],
    ),
}


def get_skill_tree(role: str) -> SkillTree:
    """Get the skill tree for a role, falling back to generic.

    Matches by checking if any known key is contained in the role string (case-insensitive).
    """
    role_lower = role.lower()
    for key in SKILL_TREES:
        if key == "generic":
            continue
        if key in role_lower:
            return SKILL_TREES[key]
    return SKILL_TREES["generic"]


# ---------------------------------------------------------------------------
# Serialisation helpers
# ---------------------------------------------------------------------------

_CATEGORY_ORDER: dict[str, int] = {"core": 0, "advanced": 1, "specialization": 2}


def skill_node_to_dict(node: SkillNode, status: str) -> dict[str, str]:
    """Serialise a SkillNode to a flat dict suitable for Reflex UI rendering.

    ``status`` must be one of: "acquired", "available", "locked".
    """
    return {
        "name": node.name,
        "description": node.description,
        "category": node.category,
        "required_level": node.required_level,
        "icon": node.icon,
        "status": status,
        "prerequisites": ", ".join(node.prerequisites) if node.prerequisites else "",
    }


def build_skill_node_dicts(tree: SkillTree, level: str, acquired: list[str]) -> list[dict[str, str]]:
    """Build the full list of serialised skill nodes with status, sorted by category then name.

    Status logic:
    - ``acquired`` — the skill is in the acquired list
    - ``available`` — the agent can unlock it (level + prereqs met, not yet acquired)
    - ``locked`` — the agent cannot unlock it yet
    """
    acquired_set = set(acquired)
    available_names = {n.name for n in tree.available_skills(level, acquired)}

    result: list[dict[str, str]] = []
    for node in sorted(tree.nodes, key=lambda n: (_CATEGORY_ORDER.get(n.category, 99), n.name)):
        if node.name in acquired_set:
            status = "acquired"
        elif node.name in available_names:
            status = "available"
        else:
            status = "locked"
        result.append(skill_node_to_dict(node, status))
    return result


def validate_skill_tree(tree: SkillTree) -> list[str]:
    """Validate that all prerequisites in a tree reference skills within the same tree.

    Returns a list of error strings (empty = valid).
    """
    known_names = {n.name for n in tree.nodes}
    errors: list[str] = []
    for node in tree.nodes:
        for prereq in node.prerequisites:
            if prereq not in known_names:
                errors.append(f"Skill '{node.name}' has unknown prerequisite '{prereq}' in tree '{tree.role}'")
    return errors


# Expose level order for convenience
__all__ = [
    "LEVEL_ORDER",
    "SKILL_TREES",
    "SkillNode",
    "SkillTree",
    "build_skill_node_dicts",
    "get_skill_tree",
    "skill_node_to_dict",
    "validate_skill_tree",
]
