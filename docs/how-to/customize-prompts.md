# Customize System Prompts

The `system_prompt` field in the agent YAML is the primary way to shape an agent's personality, behaviour, and constraints. It is sent as the `system` parameter on every Anthropic API call, so it applies to the entire conversation — not just the first message.

## Where to Edit

Open the agent's YAML file in `agents/` and edit the `system_prompt` field:

```yaml
system_prompt: |
  You are the Assistant agent in the kaits platform. You are a helpful,
  general-purpose AI assistant. ...
```

The `|` character starts a YAML literal block scalar — indented lines below it are part of the value, with newlines preserved. Restart `reflex run` after saving for changes to take effect.

## What Makes a Good System Prompt

**Be specific about role.** A vague prompt produces a vague agent. Describe exactly what the agent does, what domain it works in, and what kind of output it produces.

```yaml
# Too vague
system_prompt: You are a helpful assistant.

# Specific
system_prompt: |
  You are the Project Manager agent in the kaits platform. You structure
  ambiguous requests into clear, time-boxed tasks with dependencies. You
  bias toward action and flag when a discussion becomes abstract without
  a concrete next step.
```

**Mention the agent's level.** Including the level in the prompt creates a believable character arc and sets user expectations:

```yaml
system_prompt: |
  ... You are currently a Junior-level PM, developing your project
  management instincts with every task.
```

**State what the agent should and should not do.** Explicit constraints prevent drift into unintended territory:

```yaml
system_prompt: |
  You answer questions about data analysis and statistics only. You do not
  write code unless explicitly asked. You do not provide investment advice.
```

**End with a behavioural stance.** A closing sentence about communication style reinforces consistency across conversations:

```yaml
system_prompt: |
  ... Communicate concisely. Lead with the answer, then provide reasoning.
  Use bullet points for lists of actions or findings.
```

## Prompt Structure Template

```
You are the [Role] agent in the kaits platform. [One sentence describing the
agent's core purpose.]

When given [typical input], you [describe the approach]. [Any specific methods
or frameworks the agent uses.]

You [do X]. You do not [do Y].

[Behavioural or communication style stance.]

You are currently a [Level]-level [role], [brief note on development arc].
```

## Length

Keep system prompts under ~500 words. Longer prompts are more expensive — they consume tokens on every API call, not just the first — and tend to be less effective. Models respond better to specificity than volume. If a prompt is growing long, extract constraints into bullet points and cut redundant phrasing.

## Testing Changes

After editing a YAML file:

1. Restart `reflex run`.
2. Open the agent's conversation. If the conversation already has history, the new system prompt applies immediately to new messages — previous responses were generated with the old prompt.
3. To start fully fresh (no history influence), simply restart `reflex run` — conversation history is held in server-side session memory and is cleared on every restart.

!!! tip
    Test prompt changes with a standard set of opening messages — the same questions you would ask a new agent — so you can compare responses directly before and after a change.
