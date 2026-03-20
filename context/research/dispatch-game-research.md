# Dispatch Game Research — Dispatching Mechanics & Progression Systems

**Status:** Research spike — informs agent orchestration UX, skill visualization, progression design
**Date:** 2026-03-20
**Decision refs:** DEC-020 (company simulation), DEC-030 (Reflex+PixiJS stack)
**Backlog refs:** BACK-026 (skill tree visualization), BACK-069 (PixiJS viewport)
**Author:** Researcher agent

---

## 1. Game Overview

**Dispatch** is an episodic superhero workplace comedy developed by AdHoc Studio (writers/directors from Tales from the Borderlands, The Wolf Among Us). Released October–November 2025 on PS5 and PC, later ported to Switch. Over 1,000,000 copies sold with "Overwhelmingly Positive" Steam reviews (~25,000 reviews). Voice cast includes Aaron Paul, Jeffrey Wright, Laura Bailey, Travis Willingham, Matthew Mercer.

The player is Robert Robertson III (formerly the superhero "Mecha Man"), whose mech-suit is destroyed in battle. He takes a desk job as dispatcher at the Superhero Dispatch Network (SDN), coordinating a team of ex-villains-turned-heroes responding to city emergencies.

**Structure:** Eight episodes, each combining ~70% filmic/narrative content with ~30% dispatching gameplay. The dispatching segments happen "between" and "during" the narrative episodes — the player works dispatch shifts as part of the story.

**What we care about:** The dispatching mechanics, stat system, skill visualization, progression, and management UI — not the filmic episodes or narrative choices.

---

## 2. Dispatching Mechanics — How It Works

### 2.1 The Core Loop

1. **Calls arrive on a city map** — Crimes and emergencies pop up as icons on a map of Los Angeles. Calls range from trivial (retrieve a balloon from a tree) to critical (rescue people from a fire, hostage situations, paranormal activity).

2. **Time pressure** — Each call has a limited time window to be pulled up and assigned. Multiple calls can be active simultaneously, creating resource contention.

3. **Read the briefing** — Clicking a call pauses time. The player reads a text briefing with **bolded keywords** that hint at which stats are needed (e.g., "fight" → Combat, "negotiate" → Charisma, "pursuit" → Mobility, "hack" → Intellect, "survive" → Vigor).

4. **Assign heroes** — Select one or more heroes from the available roster. Some calls have multiple "slots" allowing team assignments.

5. **Stat overlay evaluation** — A pentagon/radar chart shows the call's stat requirements (white outline) overlaid with the hero's stats (orange fill). The visual overlap determines success probability.

6. **Success resolution** — If the hero's pentagon fully covers the call's pentagon → 100% success. Otherwise, the overlap percentage is calculated, and a **bouncing marker** moves around the call's white-outlined area. If it lands on an orange (overlap) zone → success. If it lands on white (uncovered) zone → failure. This introduces controlled RNG proportional to stat match quality.

7. **Heroes return** — After assignment, heroes cycle through states: Busy → Returning → Resting (visible cooldown with draining green meter). Cannot be reassigned until recovered.

### 2.2 Abstraction Level

The dispatching is **highly abstract** — the player never sees the heroes actually perform the mission. The entire interaction is:

- Read text briefing with keyword hints
- Match hero stats to requirements via visual pentagon overlay
- Confirm assignment
- See success/failure result + XP reward

This is fundamentally a **resource allocation puzzle**: match capability profiles to demand profiles under time pressure and resource constraints (hero availability, cooldowns, injuries).

### 2.3 Escalation & Complications

- **Escalated calls** (marked with a red hand icon) are higher-stakes situations requiring better stat coverage.
- **Multi-slot jobs** allow assigning 2–3 heroes, which raises the combined stat ceiling but introduces **sabotage risk** from personality conflicts between heroes.
- **Scripted interruptions** — some missions shift requirements mid-dispatch, simulating unpredictability (a common source of player frustration).
- **Morale effects** — narrative decisions affect hero morale; debuffed heroes may refuse certain assignments or underperform.
- **Injury system** — failed missions can injure heroes (all stats decrease by 1). Injuries stack; a second injury "downs" the hero entirely, removing them from the roster temporarily.

### 2.4 Hacking Minigame

A secondary mechanic: an arrow-key grid puzzle where the player moves a ball to "hack nodes." Relatively simple, serves as variety between dispatch shifts.

---

## 3. The Stat System & Radar Chart Visualization

### 3.1 Five Stats on a Pentagon

All heroes and all missions share the same five-stat model, visualized as a **pentagon (radar/spider chart)**:

| Stat | Abbreviation | Function | Keyword Triggers |
|------|-------------|----------|-----------------|
| **Combat** | COM | Fighting ability, direct confrontation | "fight, armed, brawl" |
| **Intellect** | INT | Logic, hacking, problem-solving | "analyze, defuse, decrypt, hack" |
| **Vigor** | VIG | Endurance, environmental survival | "survive, exhaustion, environment" |
| **Charisma** | CHA | Persuasion, de-escalation, crowd control | "panic, negotiate, convince" |
| **Mobility** | MOB | Speed, agility, pursuit | "pursuit, escape, race" |

**Design insight:** Vigor is positioned between Combat and Mobility on the pentagon, making it a "linchpin stat" — high VIG compensates for weaker scores in both adjacent stats.

### 3.2 The Pentagon Overlay Mechanic

This is the game's signature visual mechanic:

1. The **mission's requirements** appear as a white pentagon outline — larger lobes indicate higher stat demands in that dimension.
2. The **hero's stats** overlay in orange — their pentagon shape represents their capability profile.
3. **Visual overlap** immediately communicates fit quality: full coverage = 100%, partial coverage = proportional percentage.
4. For non-100% matches, a **bouncing marker** moves within the white area. Landing on orange = success, landing on uncovered white = failure.

This creates an elegant visual language: you can instantly "see" whether a hero is a good fit by comparing pentagon shapes, without reading numbers.

### 3.3 Hero Stat Distributions (Starting Values)

| Hero | COM | INT | CHA | MOB | VIG | Shape |
|------|-----|-----|-----|-----|-----|-------|
| Sonar | 2 | 4 | 3 | 2 | 1 | INT/CHA spike |
| Flambae | 4 | 1 | 2 | 3 | 2 | COM/MOB spike |
| Invisigal | 2 | 2 | 1 | 3 | 2 | Balanced, MOB lean |
| Coupé | 4 | 3 | 1 | 3 | 1 | COM/INT/MOB, no CHA/VIG |
| Punch Up | 3 | 1 | 3 | 1 | 4 | VIG tank, COM/CHA |
| Malevola | 2 | 2 | 3 | 2 | 2 | Most balanced |
| Golem | 3 | 1 | 2 | 2 | 4 | VIG/COM specialist |
| Prism | 4 | 2 | 4 | 1 | 1 | COM/CHA, no MOB/VIG |

Each hero has a visually distinct pentagon shape, making their specialization immediately readable.

### 3.4 Hero Unique Abilities

Beyond raw stats, each hero has a **unique passive/active ability** that adds tactical variety:

- **Sonar** — Transforms between forms, swapping COM↔INT and VIG↔CHA (stat flexibility)
- **Flambae** — Gains +1 COM and +1 MOB after each success, resets on failure (momentum)
- **Invisigal** — Speed bonus when solo; reveals mission details before assignment (reconnaissance)
- **Coupé** — Conditional +1 COM or MOB based on job slot placement (positional)
- **Punch Up** — Immune to debuffs, cannot be downed; creates additional job slots (tank)
- **Malevola** — Passively heals one teammate per job (support)
- **Golem** — Grants team bonuses/penalties in multi-slot jobs; can respec stats once per shift (adaptable)
- **Prism** — Duplicates adjacent hero at half stats (or full stats via upgrade) (force multiplier)

---

## 4. Progression & Improvement System

### 4.1 XP and Leveling

- Heroes earn **XP from successful dispatches**. Special situations grant XP boosts.
- Level 2 requires 1,000 XP. Each subsequent level adds 300 XP to the threshold.
- Some heroes have lower thresholds (Invisigal: 700, Waterboy: 400).
- **Solo missions maximize XP gains** — incentivizes specialization risk.
- **Character-specific narrative choices** during missions grant massive XP boosts.

### 4.2 Skill Point Allocation

- Each level-up grants **skill points** that the player allocates via an "Upgrade" tab in the hero database.
- Points go into the same 5 stats (Combat, Intellect, Vigor, Charisma, Mobility).
- **Allocation is permanent** — cannot be reverted once confirmed.
- Strategic choice: **specialize** (sharpen existing strengths) vs. **generalize** (shore up weaknesses for broader coverage).

### 4.3 Progression Depth

The progression system is intentionally **shallow/simple**:

- No skill trees, no branching ability unlocks, no equipment systems.
- Just stat point allocation on the existing five axes.
- The pentagon shape evolves as you invest points — a specialist becomes more "spiky," a generalist becomes more circular.
- Flight Licenses unlock in Episode 3 (faster map traversal).

**Critical reception note:** Multiple reviewers noted that the dispatching progression is **narratively disconnected** — hero levels and stats have zero impact on the story episodes. A level 1 hero performs identically to a level 12 hero in cutscenes. This was widely criticized.

---

## 5. Interface Design

### 5.1 The Dispatch Screen

The primary gameplay interface is a **computer screen simulation** — the player sits at Robert's dispatch desk looking at his monitor:

- **City map** — central area showing call locations as icons
- **Hero roster panel** — right side, showing available heroes with portraits and status indicators (available/busy/returning/resting with green cooldown meter)
- **Hero database** — folder icon giving access to full stat profiles and the upgrade tab
- **Call briefing** — clicking a call opens a detail panel with text description, keyword highlights, and the pentagon stat chart

### 5.2 UI Design Principles (per Tom McDowall's analysis)

Four notable UI heuristics the game employs:

1. **Affordances** — Hero stats shown alongside mission requirements. Character portraits respond to hover states. Mission icons pulse with urgency. Everything is visually self-explanatory.

2. **Consistency** — The deployment system works identically across all eight episodes. Dialogue choices always appear in same location with same visual treatment. Stable mental model.

3. **Layered Feedback** — After assignment: visual status update, cooldown adjustment, narrative response. End-of-episode: player decisions compared to community percentiles. Feedback is proportional and unobtrusive.

4. **Minimalism** — Only immediately relevant information displayed. "When no decision is required, the interface is removed from the screen." Reduces cognitive load dramatically.

### 5.3 UI Criticisms

Some reviewers found the interface frustrating:
- Mission icons can be hard to locate and track on the map
- Cursor position easily lost during hectic multi-call shifts
- Character powers and icons "poorly explained" initially
- Success conditions can feel opaque due to scripted interruptions

---

## 6. Core Game Loop Summary

```
┌──────────────────────────────────────────────────┐
│              DISPATCH SHIFT LOOP                  │
│                                                   │
│  Calls arrive on map (time pressure)              │
│         │                                         │
│         ▼                                         │
│  Read briefing → identify keyword hints           │
│         │                                         │
│         ▼                                         │
│  Check hero roster (who's available?)             │
│         │                                         │
│         ▼                                         │
│  Match hero pentagon to call pentagon              │
│  (visual stat overlay → coverage %)               │
│         │                                         │
│         ▼                                         │
│  Assign hero(es) → they become "busy"             │
│         │                                         │
│         ▼                                         │
│  Resolution: bouncing marker → success/fail       │
│         │                      │                  │
│    success → XP gain      fail → possible injury  │
│         │                      │                  │
│         ▼                      ▼                  │
│  Hero returns → cooldown → available again        │
│         │                                         │
│  ┌──────┴──────┐                                  │
│  │  Level up?  │──yes──▶ Allocate skill points    │
│  │             │         to 5-stat pentagon        │
│  └──────┬──────┘                                  │
│         │ no                                      │
│         ▼                                         │
│  Next call... (loop continues)                    │
│                                                   │
│  SHIFT ENDS → narrative episode continues         │
└──────────────────────────────────────────────────┘
```

**Player decisions per loop iteration:**
1. Which call to prioritize (triage)
2. Which hero(es) to assign (capability matching)
3. Whether to send solo (max XP) or team (higher success, sabotage risk)
4. How to allocate skill points on level-up (specialize vs. generalize)

**Feedback per loop iteration:**
1. Visual pentagon overlap → immediate fit quality signal
2. Success percentage → quantified confidence
3. Bouncing marker → tension/resolution moment
4. XP gain or injury → consequence
5. Cooldown timer → resource constraint update

---

## 7. Relevance to kaits

### 7.1 Direct Conceptual Mappings

| Dispatch Concept | kaits Equivalent | Notes |
|-----------------|-----------------|-------|
| Superhero | AI Agent | Resource with capability profile |
| Dispatcher (player) | Human principal / Orchestrator | Assigns work based on capability fit |
| Call/Emergency | Task / Work item | Demand with requirement profile |
| 5-stat pentagon | Agent skill dimensions | Could map to: Code Quality, Speed, Creativity, Reliability, Communication |
| Pentagon overlay (mission vs hero) | Task-agent fit visualization | Visual stat matching for assignment decisions |
| Success percentage | Confidence/suitability score | Quantified fit quality |
| Hero cooldown | Agent rate limits / context window exhaustion | Resource availability constraint |
| Injury / debuff | Agent degradation / error state | Cascading failure from overwork |
| XP from missions | XP from completed tasks | Performance-based progression |
| Skill point allocation | Agent tuning / prompt optimization | Investing in specific capabilities |
| Hero unique abilities | Agent special tools / MCP integrations | Differentiated capabilities beyond base stats |
| Multi-slot teams | Multi-agent collaboration | Higher capability ceiling, coordination overhead |
| Escalation (red hand) | Priority/urgency levels | Task importance tiers |
| Morale effects on performance | Agent "health" / reliability metrics | State affects capability |

### 7.2 Pentagon/Radar Chart for Agent Skills

The radar chart visualization from Dispatch maps excellently to kaits' skill tree system (BACK-026). Current kaits skill trees are role-based branching trees. Dispatch's approach offers a complementary view:

- **Per-agent radar chart** showing capability profile across N dimensions
- **Per-task radar chart** showing requirement profile
- **Overlay visualization** for instant task-agent fit assessment
- **Shape evolution over time** as agents gain XP and level up — the pentagon grows and changes shape

This could coexist with the existing skill trees: skill trees show progression paths and unlockable capabilities, while radar charts show current capability profiles at a glance.

### 7.3 Abstraction Level Lessons

Dispatch proves that **highly abstract resource allocation** works as engaging gameplay when:
- The visual language is strong (pentagon overlays are instantly readable)
- There's meaningful variety in resource profiles (each hero has a distinct shape)
- Time pressure creates urgency without requiring real-time action skill
- Consequences cascade (injury → reduced stats → harder future assignments)

For kaits, this validates that the agent orchestration UI does not need to show every detail of agent execution. A high-level capability-matching view with clear visual feedback can be sufficient and even preferable.

### 7.4 Progression Design Takeaways

**What works in Dispatch:**
- Simple, additive stat growth (points into 5 axes) — easy to understand
- Permanent allocation creates meaningful decisions
- Visual feedback via changing pentagon shape — progression is "visible"
- Specialize vs. generalize is a genuine strategic choice

**What doesn't work (and kaits should avoid):**
- Progression disconnected from outcomes — Dispatch's hero levels don't affect the story. In kaits, agent progression MUST affect actual task performance and outcomes.
- Shallow depth — only 5 stats with linear point allocation. kaits needs more depth (skill trees provide this).
- No respec — Dispatch's permanent allocation is frustrating. kaits should allow some form of agent retuning.

### 7.5 UI Design Takeaways

Dispatch's UI principles are directly applicable to kaits' PixiJS viewport (BACK-069):

1. **Minimalism** — Show only what's needed for the current decision. The virtual office view should recede when not relevant.
2. **Consistent interaction model** — Agent assignment, task review, and status monitoring should use the same spatial and visual patterns everywhere.
3. **Layered feedback** — Assignment → status update → result → XP gain → level-up, each layer proportional and unobtrusive.
4. **Pentagon overlay as assignment UI** — When assigning an agent to a task, show both profiles overlaid. This is more intuitive than comparing numbers in tables.

### 7.6 Key Differences

| Aspect | Dispatch | kaits |
|--------|----------|-------|
| Agents are... | Fictional characters | Real AI providers/models |
| Stats are... | Game abstractions | Measured from actual performance |
| Progression means... | Player allocates points | Agent genuinely improves via tuning |
| Failure means... | RNG + story beat | Actual task failure with real consequences |
| Depth | Shallow (5 stats, linear) | Deep (skill trees, tools, MCP, budgets) |
| Time scale | Minutes per shift | Hours/days per project |

### 7.7 Specific Implementation Ideas

1. **Agent Capability Radar** — Add a radar/spider chart component to the agent detail view showing measured capabilities across key dimensions. Update automatically from task performance data.

2. **Task-Agent Fit Overlay** — When considering an agent for a task, show the task's requirement radar overlaid on the agent's capability radar. Calculate and display a fit percentage.

3. **Shape-Based Agent Selection** — On the task assignment screen, show thumbnail radar charts for all available agents. The visual shape comparison enables rapid triage without reading numbers.

4. **Cooldown/Availability States** — Adopt Dispatch's hero state machine (Available → Busy → Returning → Resting) for agent status. Show visual cooldown indicators. Rate-limited or context-exhausted agents enter "resting" state.

5. **Cascading Degradation** — Like Dispatch's injury system: repeated failures or overwork should visibly degrade an agent's radar chart, signaling the need for intervention or rest.

---

## Sources

- [Dispatch on Steam](https://store.steampowered.com/app/2592160/Dispatch/)
- [Dispatch Wiki — Dispatching](https://dispatch.fandom.com/wiki/Dispatching)
- [Dispatch Wiki — Stats](https://dispatch.fandom.com/wiki/Stats)
- [Aftermath — Dispatch Is A Superhero Logistics Game](https://aftermath.site/dispatch-demo/)
- [TheGamer — Guide To Every Superhero](https://www.thegamer.com/dispatch-guide-every-superhero/)
- [TheGamer — Every Stat Explained](https://www.thegamer.com/dispatch-all-stats-explained/)
- [DTGRE — Dispatch Game Strategy Guide](https://www.dtgre.com/2025/10/dispatch-game-strategy-guide-hero-stats-team-management.html)
- [Games.gg — Why Dispatch's Minigame Stands Out](https://games.gg/news/why-dispatch-minigame-stands-out/)
- [Games.gg — Superhero Team Management Guide](https://games.gg/dispatch/guides/dispatch-superhero-team-management-guide/)
- [Games.gg — All Heroes & How to Level Up Fast](https://games.gg/dispatch/guides/dispatch-all-heroes-and-how-to-level-up-fast/)
- [IDTips — Four UI Heuristics from Dispatch](https://idtips.substack.com/p/when-video-games-teach-better-than)
- [Gaming Nexus — Dispatch Review](https://www.gamingnexus.com/Article/16301/Dispatch/)
- [Quarter to Three — Dispatch Review](https://www.quartertothree.com/fp/2025/12/01/is-dispatch-disappointing-episodic-tv-or-a-superficial-videogame-why-not-both/)
- [Dispatch Unofficial Wiki](https://dispatchgame.net/en)
- [PlayerAuctions — All Heroes How to Level Them Up](https://www.playerauctions.com/guide/other/single-player-games/all-dispatch-heroes-how-to-level-them-up/)
- [Neoseeker — Heroes Builds](https://www.neoseeker.com/dispatch/Heroes_Builds)
