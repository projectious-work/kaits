# Chat Interface

The chat interface is the primary way to interact with an agent. Each agent has its own independent conversation thread — switching agents in the sidebar switches the conversation; it does not interrupt or merge threads.

## Sending a Message

1. Click an agent card in the sidebar to make it active.
2. Click the text field at the bottom of the chat panel (labelled "Type a message...").
3. Type your message.
4. Press **Enter** or click **Send**.

The input field clears automatically after submission. While the agent is responding, the field and the Send button are disabled to prevent overlapping requests. The button label changes to `...` during processing.

## Streaming Responses

Agent responses stream in real time, token by token. You see text appear as it is generated — you do not wait for the full response before reading it.

Streaming is implemented via Reflex's WebSocket transport. The Anthropic SDK's `client.messages.stream()` async generator yields text tokens; each token updates the shared state with a `yield`, which Reflex propagates as a state delta over the open WebSocket to the browser. The result is live, incremental rendering with no page reload.

The agent card's status badge remains `idle` (green) in the current release. Dynamic status changes during streaming are planned for Phase 1.

## Conversation History

Every agent maintains its own conversation history independently. Messages are stored as `{"role": "user"|"assistant", "content": "..."}` pairs — the same format the Anthropic API expects — so the full context of each conversation is sent with every request. The agent remembers everything said in the current session.

Histories are per-agent and per-session:

- **Switching agents** does not lose the previous agent's history. Switch back and the conversation is intact.
- **Restarting the server** clears all conversation history — histories are held in server-side session memory and are not persisted in the current release. Database persistence is planned for Phase 1.
- **Opening a new tab** starts a new independent session with fresh histories.

## Message Rendering

Both user messages and agent responses are rendered as Markdown. Agent responses can include:

- Headings and bullet lists
- Bold and italic emphasis
- Inline code and fenced code blocks with syntax highlighting
- Tables

User messages are displayed right-aligned with the accent background colour. Agent messages are left-aligned on the default surface colour.

## Error Handling

If the Anthropic API returns an error (invalid key, rate limit, network failure), the error message is displayed inline in the conversation where the response would have appeared. The conversation remains fully usable after an error — fix the underlying issue (e.g. set the correct API key) and send another message.

The most common error is a missing or invalid `ANTHROPIC_API_KEY`. See [Environment Variables](../reference/environment-variables.md) for setup instructions.

## Keyboard Shortcuts

| Key | Action |
|---|---|
| `Enter` | Submit the current message |

There is no multi-line input shortcut in the current release. Pressing Enter always submits. To include a newline in a message, this will be addressed in a future release.

!!! info
    The input field is intentionally single-line in Phase 0. Multi-line input with `Shift+Enter` is planned for Phase 1.
