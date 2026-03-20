"""Chat state — manages conversations with agents."""

import asyncio
import json
import logging
import sqlite3
from typing import Any

import reflex as rx

from kaits.agents import AgentDefinition
from kaits.autonomy import build_system_prompt
from kaits.capabilities import CapabilityProfile
from kaits.components.radar_chart import radar_polygon_points
from kaits.config import settings
from kaits.db import init_db, load_all_agents_from_db, load_histories, save_agent, save_message, seed_agents_from_yaml
from kaits.progression import award_xp, get_gate, xp_for_action, xp_for_next_level, xp_progress
from kaits.providers import ProviderError, get_provider

logger = logging.getLogger(__name__)

# JavaScript for browser-based speech recognition (Web Speech API).
# Returns a Promise that resolves with the transcript string on success,
# or empty string on error/no-support.  Used via rx.call_script().
_STT_JS = """
new Promise((resolve) => {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) { resolve(''); return; }
    const rec = new SR();
    rec.lang = 'en-US';
    rec.interimResults = false;
    rec.onresult = (e) => resolve(e.results[0][0].transcript);
    rec.onerror = () => resolve('');
    rec.onend = () => {};
    rec.start();
})
"""


def _agent_ui_dict(agent: AgentDefinition) -> dict[str, str]:
    """Convert an AgentDefinition to a serialisable dict for UI rendering."""
    target = xp_for_next_level(agent)
    xp_target_str = str(target) if target is not None else "MAX"
    progress = str(int(xp_progress(agent) * 100))
    gate = get_gate(agent.level)

    # Radar chart thumbnail — pre-compute polygon points for the 60px thumbnail.
    # CapabilityProfile.from_dict handles missing keys gracefully (defaults to 0.5).
    cap = CapabilityProfile.from_dict(agent.capability_scores or {})
    # Thumbnail: size=60, label_margin=4, radius=cx-4=26
    radar_pts = radar_polygon_points(cap.values(), cx=30.0, cy=30.0, radius=26.0)

    return {
        "name": agent.name,
        "initials": agent.name[:2].upper(),
        "role": agent.role,
        "level": agent.level,
        "xp": str(agent.xp),
        "xp_target": xp_target_str,
        "xp_progress": progress,
        "goal": agent.goal,
        "skills": ", ".join(agent.skills),
        "autonomy": agent.autonomy,
        "traits": agent.traits,
        "dispositions": agent.dispositions,
        "guidelines": agent.guidelines,
        "department": agent.department,
        "reports_to": agent.reports_to,
        "model": agent.model_name,
        "tool_count": str(len(agent.tools)),
        "max_tools": str(gate.max_tools),
        "radar_points": radar_pts,
    }


_UNKNOWN_AGENT: dict[str, str] = {
    "name": "unknown",
    "initials": "??",
    "role": "Unknown",
    "level": "junior",
    "xp": "0",
    "xp_target": "100",
    "xp_progress": "0",
    "goal": "",
    "skills": "",
    "autonomy": "supervised",
    "traits": "",
    "dispositions": "",
    "guidelines": "",
    "department": "",
    "reports_to": "",
    "model": "",
    "tool_count": "0",
    "max_tools": "3",
    "radar_points": radar_polygon_points([0.5] * 5, cx=30.0, cy=30.0, radius=26.0),
}


class ChatState(rx.State):
    """State for agent chat interactions."""

    # Current agent being chatted with
    current_agent: str = "assistant"

    # Chat history per agent: {agent_name: [{"role": "user"|"assistant", "content": "..."}]}
    histories: dict[str, list[dict[str, str]]] = {}

    # Whether a response is currently streaming
    processing: bool = False

    # Voice interaction state
    voice_enabled: bool = False
    is_listening: bool = False
    is_speaking: bool = False

    # Promotion toast (set when an agent levels up, cleared after display)
    promotion_toast: str = ""

    # Sidebar collapsed state
    sidebar_collapsed: bool = False

    # Tool traces per agent: {agent_name: list of per-message tool-call lists}
    # Each entry is a list of dicts with "name" and "input" keys.
    # Aligned by index with histories[agent]: traces[i] corresponds to histories[agent][i].
    # Empty list means no tool calls for that message.
    tool_traces: dict[str, list[list[dict[str, str]]]] = {}

    # Agent definitions (loaded once)
    _agents: dict[str, AgentDefinition] = {}

    # Database path (injectable for tests)
    _db_path: str = settings.db_path

    @rx.var
    def agents_list(self) -> list[dict[str, str]]:
        """All agent definitions as serialisable dicts for the UI."""
        return [
            {
                **_agent_ui_dict(a),
                "status": "active" if (self.processing and a.name == self.current_agent) else "idle",
            }
            for a in self._agents.values()
        ]

    @rx.var
    def current_agent_def(self) -> dict[str, str]:
        """The current agent's definition as a serialisable dict."""
        agent = self._agents.get(self.current_agent)
        if agent is None:
            return _UNKNOWN_AGENT
        return _agent_ui_dict(agent)

    @rx.var
    def messages(self) -> list[dict[str, str]]:
        """Messages for the current agent's conversation."""
        return self.histories.get(self.current_agent, [])

    @rx.var
    def party_summary(self) -> dict[str, str]:
        """Team-wide stats for the party status bar."""
        agents = list(self._agents.values())
        if not agents:
            return {"count": "0", "total_xp": "0", "avg_level": "—"}
        total_xp = sum(a.xp for a in agents)
        levels = {"junior": 0, "mid": 0, "senior": 0, "principal": 0}
        for a in agents:
            levels[a.level] = levels.get(a.level, 0) + 1
        # Find highest level with at least one agent
        top = "junior"
        for lvl in ("principal", "senior", "mid", "junior"):
            if levels.get(lvl, 0) > 0:
                top = lvl
                break
        return {
            "count": str(len(agents)),
            "total_xp": str(total_xp),
            "top_level": top,
            "juniors": str(levels["junior"]),
            "mids": str(levels["mid"]),
            "seniors": str(levels["senior"]),
            "principals": str(levels["principal"]),
        }

    @rx.var
    def current_tool_traces(self) -> list[list[dict[str, str]]]:
        """Tool traces for the current agent's conversation."""
        return self.tool_traces.get(self.current_agent, [])

    @rx.var
    def messages_with_traces(self) -> list[dict[str, str]]:
        """Messages merged with tool-trace metadata for UI display.

        Each item is the original message dict plus three extra keys:

        - ``trace_count``: number of tool calls as a string (``"0"`` when none).
        - ``trace_summary``: comma-separated tool names, or ``""`` when none.
        - ``msg_index``: message index within the agent's history as a string.
        """
        msgs = self.histories.get(self.current_agent, [])
        traces = self.tool_traces.get(self.current_agent, [])
        result: list[dict[str, str]] = []
        for i, msg in enumerate(msgs):
            trace_count = 0
            trace_summary = ""
            if i < len(traces) and traces[i]:
                trace_count = len(traces[i])
                names = [t["name"] for t in traces[i]]
                trace_summary = ", ".join(names)
            result.append(
                {
                    **msg,
                    "trace_count": str(trace_count),
                    "trace_summary": trace_summary,
                    "msg_index": str(i),
                }
            )
        return result

    async def on_load(self) -> None:
        """Initialise DB, seed agents from YAML if needed, and load state."""
        await asyncio.to_thread(init_db, self._db_path)
        await asyncio.to_thread(seed_agents_from_yaml, self._db_path)
        self._agents = await asyncio.to_thread(load_all_agents_from_db, self._db_path)
        self.histories = await asyncio.to_thread(load_histories, self._db_path)

    def select_agent(self, agent_name: str) -> None:
        """Switch to a different agent's conversation."""
        if agent_name in self._agents:
            self.current_agent = agent_name

    def toggle_voice(self) -> None:
        """Toggle spoken output (TTS) on or off."""
        self.voice_enabled = not self.voice_enabled

    def dismiss_promotion(self) -> None:
        """Clear the promotion toast."""
        self.promotion_toast = ""

    def _on_speech_end(self, _result: str) -> None:
        """Callback when TTS finishes speaking."""
        self.is_speaking = False

    def toggle_sidebar(self) -> None:
        """Toggle sidebar collapsed state."""
        self.sidebar_collapsed = not self.sidebar_collapsed

    def start_listening(self) -> rx.event.EventSpec:
        """Activate the microphone via the browser Web Speech API."""
        self.is_listening = True
        return rx.call_script(_STT_JS, callback=type(self).handle_voice_input)

    async def handle_voice_input(self, transcript: str):
        """Receive transcript from browser STT and send as a message."""
        self.is_listening = False
        if not isinstance(transcript, str) or not transcript.strip():
            yield
            return
        async for val in self.send_message({"message": transcript}):
            yield val

    async def send_message(self, form_data: dict[str, Any]):
        """Send a message to the current agent and stream the response."""
        message = str(form_data.get("message", "")).strip()
        if not message or self.processing:
            return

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

        # Stream response from the configured provider
        stream_ok = True
        try:
            provider = get_provider(agent.model_provider, base_url=agent.model_base_url)

            # Build message history for the API (exclude the empty placeholder)
            api_messages = [
                {"role": m["role"], "content": m["content"]} for m in self.histories[self.current_agent][:-1]
            ]

            system_prompt = build_system_prompt(agent)

            # Track tool calls accumulated during this single assistant message.
            current_tool_traces: list[dict[str, str]] = []
            current_tool_name: str = ""
            current_tool_input: str = ""

            async for event in provider.stream_with_tools(
                model=agent.model_name,
                system=system_prompt,
                messages=api_messages,
            ):
                if event.type == "text":
                    self.histories[self.current_agent][-1]["content"] += event.text
                    # Trigger re-render with state update
                    self.histories = self.histories
                    yield
                elif event.type == "tool_use_start":
                    current_tool_name = event.tool_name
                    current_tool_input = ""
                elif event.type == "tool_input_delta":
                    current_tool_input += event.tool_input
                elif event.type == "tool_use_end":
                    current_tool_traces.append(
                        {
                            "name": current_tool_name,
                            "input": current_tool_input[:200],  # truncate for display
                        }
                    )
                    current_tool_name = ""
                    current_tool_input = ""

            # Persist tool traces if any tool calls occurred this message.
            if current_tool_traces:
                if self.current_agent not in self.tool_traces:
                    self.tool_traces[self.current_agent] = []
                # Pad with empty lists to keep traces aligned with history indices.
                msg_count = len(self.histories[self.current_agent])
                while len(self.tool_traces[self.current_agent]) < msg_count - 1:
                    self.tool_traces[self.current_agent].append([])
                self.tool_traces[self.current_agent].append(current_tool_traces)
                self.tool_traces = self.tool_traces

        except ProviderError as e:
            self.histories[self.current_agent][-1]["content"] = f"Error: {e}"
            stream_ok = False
            yield

        # Persist both messages to DB (write-through)
        try:
            await asyncio.to_thread(save_message, self.current_agent, "user", message, self._db_path)
            await asyncio.to_thread(
                save_message,
                self.current_agent,
                "assistant",
                self.histories[self.current_agent][-1]["content"],
                self._db_path,
            )
        except sqlite3.DatabaseError:
            logger.exception("Failed to persist messages to DB")

        # Award XP for successful exchanges
        if stream_ok:
            xp_amount = xp_for_action("message_completed")
            _, new_level = award_xp(agent, xp_amount)
            try:
                await asyncio.to_thread(save_agent, agent, self._db_path)
            except sqlite3.DatabaseError:
                logger.exception("Failed to persist XP update")
            if new_level:
                logger.info("Agent '%s' promoted to %s!", agent.name, new_level)
                self.promotion_toast = f"{agent.name} promoted to {new_level}!"

        self.processing = False

        # Speak the response aloud when voice mode is enabled.
        # json.dumps safely encodes text as a JS string literal (escapes quotes,
        # backslashes, control chars). Do NOT replace with f-string interpolation.
        # The Promise resolves when speech finishes, triggering the callback to
        # clear is_speaking.
        if self.voice_enabled:
            response_text = self.histories[self.current_agent][-1]["content"]
            if response_text and not response_text.startswith("Error:"):
                self.is_speaking = True
                yield rx.call_script(
                    f"new Promise((resolve) => {{"
                    f"  if (!window.speechSynthesis) {{ resolve('done'); return; }}"
                    f"  const u = new SpeechSynthesisUtterance({json.dumps(response_text)});"
                    f"  u.onend = () => resolve('done');"
                    f"  u.onerror = () => resolve('done');"
                    f"  window.speechSynthesis.speak(u);"
                    f"}})",
                    callback=type(self)._on_speech_end,
                )
