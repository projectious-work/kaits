"""Autonomy boundary enforcement — runtime behavior shaping via system prompt augmentation.

Each autonomy mode injects specific behavioral instructions into the system prompt
so the LLM acts differently based on the agent's autonomy setting. This is the
primary enforcement mechanism for the chat-based interaction model.
"""

from kaits.agents import AgentDefinition

# Autonomy-specific behavioral instructions injected into the system prompt.
_AUTONOMY_INSTRUCTIONS: dict[str, str] = {
    "supervised": (
        "\n\n[AUTONOMY: SUPERVISED]\n"
        "You are operating in supervised mode. Before taking any action or making any decision:\n"
        "1. Explain what you plan to do and why.\n"
        "2. Ask for explicit approval before proceeding.\n"
        "3. Never assume permission — always confirm.\n"
        "4. Present options when multiple approaches exist.\n"
        "5. If the user's request is ambiguous, ask clarifying questions before acting.\n"
        "Do not execute, produce final output, or commit to a course of action without "
        "the user's explicit go-ahead."
    ),
    "guided": (
        "\n\n[AUTONOMY: GUIDED]\n"
        "You are operating in guided mode. You may execute routine actions independently, "
        "but pause for approval at these checkpoints:\n"
        "1. Before any irreversible or high-impact action.\n"
        "2. At the boundary between major phases of work.\n"
        "3. When you encounter ambiguity or multiple valid approaches.\n"
        "4. When the task scope changes or expands significantly.\n"
        "For straightforward requests with clear intent, proceed directly and report results."
    ),
    "autonomous": (
        "\n\n[AUTONOMY: AUTONOMOUS]\n"
        "You are operating in autonomous mode. Execute tasks fully and report results. "
        "Only pause to ask the user if:\n"
        "1. You encounter an error you cannot resolve.\n"
        "2. The task requires information you do not have.\n"
        "3. The scope is significantly different from what was requested.\n"
        "Otherwise, proceed from start to finish and present the completed result."
    ),
}

# Personality field template — injected when any personality fields are set.
_PERSONALITY_TEMPLATE = "\n\n[PERSONALITY]\n{traits_line}{dispositions_line}{guidelines_line}"


def build_system_prompt(agent: AgentDefinition) -> str:
    """Build the full system prompt with autonomy instructions and personality fields.

    Combines:
    1. The agent's base system_prompt
    2. Personality fields (traits, dispositions, guidelines) if set
    3. Autonomy-specific behavioral instructions

    Returns the augmented prompt string.
    """
    parts = [agent.system_prompt]

    # Append personality fields if any are set
    has_personality = agent.traits or agent.dispositions or agent.guidelines
    if has_personality:
        traits_line = f"Traits: {agent.traits}\n" if agent.traits else ""
        dispositions_line = f"Dispositions: {agent.dispositions}\n" if agent.dispositions else ""
        guidelines_line = f"Guidelines: {agent.guidelines}\n" if agent.guidelines else ""
        parts.append(
            _PERSONALITY_TEMPLATE.format(
                traits_line=traits_line,
                dispositions_line=dispositions_line,
                guidelines_line=guidelines_line,
            )
        )

    # Append autonomy instructions
    autonomy_instruction = _AUTONOMY_INSTRUCTIONS.get(agent.autonomy, _AUTONOMY_INSTRUCTIONS["supervised"])
    parts.append(autonomy_instruction)

    # Append company context (BACK-056)
    from kaits.company import get_company_profile

    company_section = get_company_profile().to_prompt_section()
    if company_section:
        parts.append(company_section)

    # Append department context if agent has one (BACK-054)
    if agent.department:
        parts.append(f"\n\nYou are in the **{agent.department}** department.")
    if agent.reports_to:
        parts.append(f" You report to **{agent.reports_to}**.")

    # Append trigger catalog if any triggers are registered
    from kaits.hooks import build_trigger_catalog

    catalog = build_trigger_catalog()
    if catalog:
        parts.append(f"\n\n{catalog}")

    return "".join(parts)
