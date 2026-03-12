"""Chat state — manages conversations with agents."""

import os
from typing import Any

import anthropic
import reflex as rx

from kaits.agents import AgentDefinition, load_all_agents


class ChatState(rx.State):
    """State for agent chat interactions."""

    # Current agent being chatted with
    current_agent: str = "assistant"

    # Chat history per agent: {agent_name: [{"role": "user"|"assistant", "content": "..."}]}
    histories: dict[str, list[dict[str, str]]] = {}

    # Whether a response is currently streaming
    processing: bool = False

    # Agent definitions (loaded once)
    _agents: dict[str, AgentDefinition] = {}

    @rx.var
    def agents_list(self) -> list[dict[str, str]]:
        """All agent definitions as serialisable dicts for the UI."""
        if not self._agents:
            self._agents = load_all_agents()
        return [
            {
                "name": a.name,
                "initials": a.name[:2].upper(),
                "role": a.role,
                "level": a.level,
                "xp": str(a.xp),
                "goal": a.goal,
                "skills": ", ".join(a.skills),
                "status": "idle",
            }
            for a in self._agents.values()
        ]

    @rx.var
    def current_agent_def(self) -> dict[str, str]:
        """The current agent's definition as a serialisable dict."""
        if not self._agents:
            self._agents = load_all_agents()
        agent = self._agents.get(self.current_agent)
        if agent is None:
            return {
                "name": "unknown",
                "initials": "??",
                "role": "Unknown",
                "level": "junior",
                "xp": "0",
                "goal": "",
                "skills": "",
            }
        return {
            "name": agent.name,
            "initials": agent.name[:2].upper(),
            "role": agent.role,
            "level": agent.level,
            "xp": str(agent.xp),
            "goal": agent.goal,
            "skills": ", ".join(agent.skills),
        }

    @rx.var
    def messages(self) -> list[dict[str, str]]:
        """Messages for the current agent's conversation."""
        return self.histories.get(self.current_agent, [])

    def select_agent(self, agent_name: str) -> None:
        """Switch to a different agent's conversation."""
        self.current_agent = agent_name

    async def send_message(self, form_data: dict[str, Any]):
        """Send a message to the current agent and stream the response."""
        message = str(form_data.get("message", "")).strip()
        if not message or self.processing:
            return

        # Ensure agents are loaded
        if not self._agents:
            self._agents = load_all_agents()

        agent = self._agents.get(self.current_agent)
        if agent is None:
            return

        # Initialize history for this agent if needed
        if self.current_agent not in self.histories:
            self.histories[self.current_agent] = []

        # Add user message
        self.histories[self.current_agent].append({"role": "user", "content": message})

        # Add placeholder for assistant response
        self.histories[self.current_agent].append({"role": "assistant", "content": ""})

        self.processing = True
        yield

        # Stream response from Anthropic
        try:
            client = anthropic.AsyncAnthropic(
                api_key=os.environ.get("ANTHROPIC_API_KEY", ""),
            )

            # Build message history for the API (exclude the empty placeholder)
            api_messages = [
                {"role": m["role"], "content": m["content"]} for m in self.histories[self.current_agent][:-1]
            ]

            async with client.messages.stream(
                model=agent.model_name,
                max_tokens=4096,
                system=agent.system_prompt,
                messages=api_messages,
            ) as stream:
                async for text in stream.text_stream:
                    self.histories[self.current_agent][-1]["content"] += text
                    # Trigger re-render with state update
                    self.histories = self.histories
                    yield

        except anthropic.APIError as e:
            self.histories[self.current_agent][-1]["content"] = f"Error: {e.message}"
            yield

        self.processing = False
