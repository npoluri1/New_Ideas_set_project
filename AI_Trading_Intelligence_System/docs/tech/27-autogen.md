# 27. AutoGen — Deep Dive

**What it is:** AutoGen is Microsoft's framework for building **multi-agent
conversations**. The core idea is that an LLM-powered task is decomposed into a
group of **ConversableAgents** who talk to each other in natural language: an
`AssistantAgent` that reasons and proposes, a `UserProxyAgent` that represents a
human (or the outside world) and can execute code or call tools, and optionally
a **GroupChat** where a `GroupChatManager` selects which agent speaks next.
Agents share one transcript, exchange messages, and keep talking until someone
emits a `TERMINATE` marker. Unlike CrewAI's process-shaped crews (tasks owned by
roles), AutoGen's primitive is the *conversation itself*: the "orchestrator" is
a speaker-selection policy, and the work emerges from the dialogue. In a bank it
is how you build a persistent chat that can pull in a specialist (researcher,
risk, execution) on demand without pre-wiring every step.

---

## 1. End-to-End Lifecycle

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|-------|------|----------------|---------------------|--------------|----------------|
| 1. Frame | Decide the conversation topology and the outcome | Which roles talk, termination criteria, risk appetite for agent-driven tool calls | Approved conversation blueprint | `src/api/agents.py` | Business case + risk register (MAS/AAIS-GenAI) |
| 2. Discover | Choose roles, LLMs, tools | Agent roster, tool inventory, per-agent system messages, speaker policy | Data & tool readiness review | `src/agents/orchestrator.py`, `src/agents/*_agent.py` | Tool allowlist review |
| 3. Design | Design the group chat and hand-offs | GroupChat vs two-agent, speaker-selection policy, HITL points, message-budget guard | Architecture design | `src/agents/base_agent.py` | Architecture review board |
| 4. Build | Implement agents and the manager | Write conversable agents + tools, wire speaker selection, tests | Code + CI green | `src/agents/*`, `src/api/agents.py` | Code review + CI |
| 5. Validate | Prove the conversation behaves | Golden dialogues, adversarial prompts, terminate-detection tests, tool-misuse checks | Evaluation sign-off | `src/evaluation/` | Model-risk + guardrail review (IM8) |
| 6. Release | Ship the chat safely | Canary a new agent, audit logging on, rollback plan, HITL verified | Release approval + change ticket | `main.py` wiring | Change management (IM8) |
| 7. Operate | Keep the conversation accurate | Trace review, tool failure rates, per-turn cost, drift on speaker quality | SLO reports + runbook | Observability of `/api/v1/agents/*` | SLO met / incidents resolved |
| 8. Improve | Sharpen the dialogue and cut cost | Expand eval suite, prune tools, refine system messages, add speaker policies | Versioned improvement backlog | `src/agents/__init__.py` | Improvement backlog review |

---

## 2. How It Really Works — Internals

```
                      ┌────────────────────────────────────────────────┐
                      │          GroupChatManager                       │
                      │   selects next speaker from the transcript      │
                      │   runs until TERMINATE or the turn budget       │
                      └───────────────┬────────────────────────────────┘
                                      │ speaker -> agent.generate_reply()
        ┌─────────────────────────────┼─────────────────────────────┐
        │                             │                             │
   ┌────▼─────┐                 ┌─────▼─────┐                 ┌─────▼──────┐
   │ researcher                │ analyst   │                 │ risk/user  │
   │ (tools)   │◄── shared ───►│ (tools)   │◄── shared ────►│ proxy      │
   └────┬─────┘    transcript   └─────┬─────┘   transcript    └─────┬──────┘
        │                             │                             │
        └─────────────────────────────┼─────────────────────────────┘
                                      │ every reply appended to GroupChat.messages
                                      ▼
                               transcript + TERMINATE
```

Numbered request/data flow (a two-agent AutoGen conversation):

1. A `ConversableAgent` is seeded with a first message; **both** agents receive
   it, so each has the full context from turn zero (`simple.py:52`).
2. The assistant runs its reply function against its message history and returns
   a new `Message`; the user proxy receives it, so its history stays in sync
   (`simple.py:57-58`).
3. The user proxy replies (here a scripted PM; in AutoGen it can execute code or
   call tools) and the assistant receives that reply (`simple.py:62-63`).
4. The loop alternates speakers until a message contains `TERMINATE` or the turn
   budget is exhausted (`simple.py:56-67`) — this is AutoGen's `max_consecutive_auto_reply`.
5. In a `GroupChat`, the `GroupChatManager` walks a speaker agenda and every
   reply is appended to the shared transcript and delivered to every agent
   (`medium.py:113-131`) — the AutoGen group-chat primitive.
6. In the bank-grade variant, each planned tool call rides
   rate-limit → idempotency → circuit-breaker → retry rails, is audit-logged and
   costed, and high-impact calls stop at a HITL gate that checkpoints the
   conversation so it can resume after approval (`advanced.py:182-223`).

**Core mechanism.** AutoGen's primitive is the **message**, not the task. A
`ConversableAgent` is just a name, a system message, and a *reply strategy* —
a function that looks at the conversation so far and produces the next message.
Two such agents (assistant + user proxy) already form a complete system: the
assistant reasons, the proxy represents the human/tools, and the driver loop
(`Conversation.run`) is what AutoGen's runtime does for you. Scaling up means
changing the *speaker-selection policy*, not the agents: a `GroupChat` is a
shared message list plus a roster, and the `GroupChatManager` decides who speaks
next (`medium.py:119-127`). This is why AutoGen conversations stay coherent —
every agent reads the same transcript and termination is a first-class,
content-observable event (`TERMINATE`), not a hidden control-flow flag. In the
repo, the same philosophy shows up in the `_debate()` pattern
(`orchestrator.py:249`): each round, every agent responds to the other views,
exactly like a group chat where the manager cycles speakers.

**Failure modes**

| Failure | What happens | Mitigation |
|---------|--------------|------------|
| Agent replies forever | Wasted tokens, no result | `max_turns` budget + `TERMINATE` marker detection (`simple.py:56`) |
| Speaker selection stalls | One agent hoards the floor | Stateful agenda/step counter in the manager (`medium.py:110`, `advanced.py:174`) |
| Tool call fails | Turn stalls | Retry/backoff + circuit breaker on every tool call (bank-grade) |
| Crash mid-conversation | Work is lost or duplicated | Atomic checkpoint of messages + step + idempotency cache (`advanced.py:239-256`) |
| Agent repeats the last answer | Conversation degenerates | Agents must read the *shared* transcript, not only their own output (`simple.py` cross-delivery) |
| High-impact tool without approval | Compliance breach | HITL approval gate before execution (`advanced.py:201-207`) |
| Runaway token spend | Unbounded bill | Per-turn cost tracker + rate limiting (`advanced.py:129-137`) |

---

## 3. Repo Reference Implementation

- **`src/agents/orchestrator.py`** — `AgentOrchestrator` (line 61) is the repo's
  AutoGen-equivalent conversation driver. `CoordinationPattern` (line 33)
  enumerates hierarchical/parallel/sequential/federated/debate — the last two are
  the group-chat modes. `orchestrate()` (line 94) is the `GroupChatManager`
  analogue: it builds the `WorkflowState`, picks a pattern, and records the trace.
  The AutoGen mapping:
  - **group chat / conversation** → `_debate` (line 249): agents converse over
    rounds, each reading the other views — AutoGen's shared-transcript group chat.
  - **consensus conversation** → `_federated` (line 233): N rounds of
    agreement, the final round wins.
- **`src/agents/base_agent.py`** — `BaseAgent` (line 108) implements the reply
  loop an AutoGen conversable agent runs: `think` (line 158), `act` (line 188),
  `observe` (line 224), `reflect` (line 233), and `execute` (line 258) which ties
  them into a bounded loop with memory pushes. `max_steps` is the AutoGen
  `max_consecutive_auto_reply` equivalent.
- **`src/agents/planner_agent.py`** (line 14) — the planning speaker; delegate
  agent that proposes the next step. **`researcher_agent.py`** (line 14),
  **`analyst_agent.py`** (line 14), **`critic_agent.py`** (line 14) — the
  specialist speakers, each registering a tool set (`web_search`, `analyze_data`,
  `review_output`, ...) that a `UserProxyAgent`-style executor invokes.
- **`src/mcp/tools/registry.py`** — the governed `ToolRegistry` is the repo's
  equivalent of AutoGen's `register_function`: a single, named, guardrailed tool
  surface that conversation agents call rather than touching the world directly.
- **`src/api/agents.py`** — REST surface: `execute_agent` (line 48),
  `orchestrate_agents` (line 67), `list_agents` (line 86), `agent_history`
  (line 95), `agent_stats` (line 104).

---

## 4. Level 1 — Basic · Simple Project

**What:** A bounded two-agent conversation — an assistant and a user proxy —
over an earnings memo. Shows the AutoGen atom: conversable agents, a shared
transcript, and `TERMINATE` detection.

**Full code:** `examples/27-autogen/simple.py`

```python
# AUTO-DOCUMENTATION: logical comments: examples/27-autogen/simple.py
# Purpose: Demonstrate the AutoGen core mechanism -- two ConversableAgents (an assistant and a user proxy) exchanging messages in a bounded, human-in-the-loop loop -- in pure stdlib.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from dataclasses import dataclass
from typing import Callable, Dict, List, Optional


# Purpose: Define the class `Message` and its public responsibility.
# Important: One unit of conversation: who said it, what they said, and at which turn it was said.
@dataclass
class Message:
    sender: str
    content: str
    turn: int = 0


# Purpose: Define the class `ConversableAgent` and its public responsibility.
# Important: AutoGen's atom: an agent that receives and sends messages; the reply strategy is pluggable so the assistant and the user proxy behave differently.
class ConversableAgent:
    def __init__(
        self,
        name: str,
        system_message: str,
        reply_fn: Optional[Callable[[List[Message]], str]] = None,
    ):
        self.name = name
        self.system_message = system_message
        self.reply_fn = reply_fn or (lambda _messages: "I have nothing to add.")
        self.messages: List[Message] = []

    def receive(self, message: Message) -> None:
        self.messages.append(message)

    def reply(self, turn: int) -> Message:
        content = self.reply_fn(self.messages)
        message = Message(sender=self.name, content=content, turn=turn)
        self.messages.append(message)
        return message


# Purpose: Define the class `Conversation` and its public responsibility.
# Important: The driver loop AutoGen agents run: alternate speakers until a TERMINATE marker or the turn budget is exhausted.
class Conversation:
    def __init__(self, assistant: ConversableAgent, user_proxy: ConversableAgent, max_turns: int = 6):
        self.assistant = assistant
        self.user_proxy = user_proxy
        self.max_turns = max_turns

    def run(self, first_message: str) -> List[Message]:
        seed = Message(sender=self.user_proxy.name, content=first_message)
        for agent in (self.assistant, self.user_proxy):
            agent.receive(seed)
        transcript = [seed]
        turn = 1
        while turn <= self.max_turns:
            reply = self.assistant.reply(turn)
            self.user_proxy.receive(reply)
            transcript.append(reply)
            if self._is_done(reply.content):
                break
            user_reply = self.user_proxy.reply(turn)
            self.assistant.receive(user_reply)
            transcript.append(user_reply)
            if self._is_done(user_reply.content):
                break
            turn += 1
        return transcript

    @staticmethod
    def _is_done(content: str) -> bool:
        return "TERMINATE" in content


# Purpose: Define the function `_build_assistant` and its public responsibility.
# Important: Returns an assistant whose scripted brain answers from a small knowledge base and reacts to the latest human ask.
def _build_assistant() -> ConversableAgent:
    knowledge: Dict[str, str] = {
        "revenue": "Bank X Q3 revenue is USD 4.2B, up 6% QoQ on trading income.",
        "risks": "Risks: rate sensitivity, higher funding costs, and a pending conduct fine of USD 0.4B.",
        "verdict": "Overall: fundamentally sound, but priced for perfection -- BUY only with a margin of safety.",
    }

    def reply_fn(messages: List[Message]) -> str:
        latest = messages[-1].content.lower()
        if "memo" in latest or "draft" in latest:
            return f"Memo draft: {knowledge['revenue']} {knowledge['risks']}"
        if "risk" in latest:
            return f"FINAL: {knowledge['risks']} TERMINATE"
        if "revenue" in latest or "earnings" in latest:
            return knowledge["revenue"]
        if "verdict" in latest or "recommend" in latest:
            return f"FINAL: {knowledge['verdict']} TERMINATE"
        return "FINAL: No material change to the memo. TERMINATE"

    return ConversableAgent(
        name="assistant",
        system_message="You are a careful equity research assistant that answers only with sourced facts.",
        reply_fn=reply_fn,
    )


# Purpose: Define the function `_build_user_proxy` and its public responsibility.
# Important: The human-in-the-loop proxy: scripted follow-ups drive the conversation, mirroring how a PM steers an AutoGen chat.
def _build_user_proxy() -> ConversableAgent:
    script = ["What were the latest revenues?", "Now list the risks.", "TERMINATE"]
    counter = {"n": 0}

    def reply_fn(messages: List[Message]) -> str:
        step = min(counter["n"], len(script) - 1)
        counter["n"] += 1
        return script[step]

    return ConversableAgent(
        name="user_proxy",
        system_message="You proxy a portfolio manager who asks clarifying questions and terminates when satisfied.",
        reply_fn=reply_fn,
    )


# Purpose: Define the function `main` and its public responsibility.
# Important: Entry point: a bounded two-agent conversation over an earnings memo.
def main() -> None:
    assistant = _build_assistant()
    user_proxy = _build_user_proxy()
    conversation = Conversation(assistant, user_proxy, max_turns=6)
    transcript = conversation.run("Draft a short earnings memo for Bank X. Start with revenues.")

    for message in transcript:
        print(f"[{message.sender} (turn {message.turn})] {message.content}")
    print(f"conversation finished after {len(transcript)} messages")


if __name__ == "__main__":
    main()
```

**What it teaches:**

- The AutoGen atom: `ConversableAgent` = name + system message + reply strategy.
- The user-proxy pattern: one agent represents the human and can terminate the
  chat; the assistant can't terminate unilaterally until the proxy is satisfied.
- The shared transcript: both agents receive every message, so context never
  lives in one agent's head (`simple.py:52` cross-delivery).
- `TERMINATE` as a content-observable termination event, plus a hard turn budget
  as the safety net.

---

## 5. Level 2 — Medium · Medium Project

**What:** A configurable `GroupChat` service: role agents with a `ToolRegistry`,
a `GroupChatManager` that walks a speaker agenda, and the transcript persisted
to disk as JSON and Markdown.

**Architecture:**

```
                    ┌───────────────────────────────────────────────┐
                    │        GroupChatManager                       │
                    │   agenda: researcher -> analyst -> risk ->    │
                    │            analyst (final verdict)            │
                    └───────────────┬───────────────────────────────┘
                                    │ next speaker
                    ┌───────────────▼───────────────────────────────┐
                    │        GroupChat (agents, messages)           │
                    │   shared transcript appended on every reply   │
                    └───────────────────────────────────────────────┘
                                    │
                    save_transcript() -> autogen_output/group_chat.{json,md}
```

**Module list:** `Config` (env-driven), `Message`, `Tool` (name/description/fn),
`ToolRegistry` (register/invoke), `Agent` (name/role/tools), `GroupChat`
(roster + transcript), `GroupChatManager` (speaker agenda + persistence), CLI
runner.

**Code:** `examples/27-autogen/medium.py`

```python
# AUTO-DOCUMENTATION: logical comments: examples/27-autogen/medium.py
# Purpose: A realistic AutoGen-style product slice: a GroupChat of role-based agents with a tool registry, a GroupChatManager that picks speakers, and a disk-persisted transcript.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import argparse
import json
import os
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, List, Optional


# Purpose: Define the class `Config` and its public responsibility.
# Important: Environment-driven knobs; no secrets are hard-coded anywhere in the module.
@dataclass
class Config:
    out_dir: str = field(default_factory=lambda: os.environ.get("AUTOGEN_OUT_DIR", "autogen_output"))
    max_turns: int = int(os.environ.get("AUTOGEN_MAX_TURNS", "8"))


# Purpose: Define the class `Message` and its public responsibility.
# Important: One unit of group-chat conversation; `content` may embed a tool call rendered by the speaking agent.
@dataclass
class Message:
    sender: str
    content: str
    turn: int = 0


# Purpose: Define the class `Tool` and its public responsibility.
# Important: Named callable an agent can invoke; keeps the tool surface explicit, like AutoGen's register_function.
class Tool:
    def __init__(self, name: str, description: str, fn: Callable[[str], str]):
        self.name = name
        self.description = description
        self.fn = fn


# Purpose: Define the class `ToolRegistry` and its public responsibility.
# Important: The single way agents touch the world; unknown tools fail loudly instead of silently no-op.
class ToolRegistry:
    def __init__(self):
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool

    def invoke(self, name: str, arg: str) -> str:
        tool = self._tools.get(name)
        if tool is None:
            raise ValueError(f"unknown tool '{name}'")
        return tool.fn(arg)

    def names(self) -> List[str]:
        return list(self._tools)


# Purpose: Define the class `Agent` and its public responsibility.
# Important: A role-based participant in the group chat; its reply is deterministic but role-flavored, standing in for an LLM.
class Agent:
    def __init__(self, name: str, role: str, tools: List[str], registry: ToolRegistry):
        self.name = name
        self.role = role
        self.tools = tools
        self.registry = registry
        self.messages: List[Message] = []

    def receive(self, message: Message) -> None:
        self.messages.append(message)

    def generate_reply(self, latest: str) -> str:
        spoken = sum(1 for m in self.messages if m.sender == self.name)
        if self.name == "researcher":
            return f"[{self.name}] {self.registry.invoke('web_search', latest)}"
        if self.name == "analyst":
            if spoken == 0:
                return f"[{self.name}] {self.registry.invoke('analyze_data', latest)}"
            return f"[{self.name}] FINAL: BUY, fair value 102.40 (8% upside). TERMINATE"
        if self.name == "risk":
            return f"[{self.name}] {self.registry.invoke('review_output', latest)}"
        return f"[{self.name}] noted ({self.role}): {latest[:80]}"


# Purpose: Define the class `GroupChat` and its public responsibility.
# Important: The shared conversation room: a message list plus the agent roster the manager selects from.
class GroupChat:
    def __init__(self, agents: List[Agent], messages: Optional[List[Message]] = None):
        self.agents = agents
        self.messages = messages or []

    def agent_by_name(self, name: str) -> Agent:
        for agent in self.agents:
            if agent.name == name:
                return agent
        raise ValueError(f"no agent named '{name}' in the group chat")

    def names(self) -> List[str]:
        return [agent.name for agent in self.agents]


# Purpose: Define the class `GroupChatManager` and its public responsibility.
# Important: AutoGen's orchestrator: walks a speaker agenda (research -> analyze -> review -> verdict), runs the loop to a budget, and persists the transcript.
class GroupChatManager:
    def __init__(self, group_chat: GroupChat, config: Config, manager_agent: Agent):
        self.group_chat = group_chat
        self.config = config
        self.manager_agent = manager_agent
        self.agenda = ["researcher", "analyst", "risk", "analyst"]
        self.agenda_pos = 0

    def run(self, topic: str) -> List[Message]:
        seed = Message(sender=self.manager_agent.name, content=f"Session on: {topic}")
        self.group_chat.messages.append(seed)
        for agent in self.group_chat.agents:
            agent.receive(seed)
        turn = 1
        while turn <= self.config.max_turns and self.agenda_pos < len(self.agenda):
            speaker = self.group_chat.agent_by_name(self.agenda[self.agenda_pos])
            latest = self.group_chat.messages[-1].content
            content = speaker.generate_reply(latest)
            message = Message(sender=speaker.name, content=content, turn=turn)
            self.group_chat.messages.append(message)
            for agent in self.group_chat.agents:
                agent.receive(message)
            self.agenda_pos += 1
            if "TERMINATE" in content:
                break
            turn += 1
        return self.group_chat.messages

    def save_transcript(self, directory: str) -> Dict[str, str]:
        out = Path(directory)
        out.mkdir(parents=True, exist_ok=True)
        json_path = out / "group_chat.json"
        md_path = out / "group_chat.md"
        payload = {
            "saved_at": datetime.now().isoformat(),
            "agents": self.group_chat.names(),
            "messages": [
                {"sender": m.sender, "content": m.content, "turn": m.turn}
                for m in self.group_chat.messages
            ],
        }
        json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        lines = ["# Group chat transcript", ""]
        for message in self.group_chat.messages:
            lines.append(f"## turn {message.turn} — {message.sender}")
            lines.append(message.content)
            lines.append("")
        md_path.write_text("\n".join(lines), encoding="utf-8")
        return {"json": str(json_path), "markdown": str(md_path)}


# Purpose: Define the function `_build_desk` and its public responsibility.
# Important: Wires the tool registry and the three role agents for the demo scenario.
def _build_desk() -> GroupChatManager:
    registry = ToolRegistry()
    registry.register(Tool("web_search", "Search the web", lambda q: f"3 sources for '{q}': earnings, analyst note, filing."))
    registry.register(Tool("analyze_data", "Run statistical analysis", lambda d: f"Analysis -> fair value 102.40, upside 8%."))
    registry.register(Tool("review_output", "Score output for risk", lambda o: f"Review scored 0.84/1.00, 1 caution."))

    researcher = Agent("researcher", "Research", ["web_search"], registry)
    analyst = Agent("analyst", "Quant analysis", ["analyze_data"], registry)
    risk = Agent("risk", "Risk review", ["review_output"], registry)
    manager = Agent("manager", "Coordination", [], registry)

    group_chat = GroupChat(agents=[researcher, analyst, risk])
    return GroupChatManager(group_chat, Config(), manager)


# Purpose: Define the function `main` and its public responsibility.
# Important: CLI entry point: runs the group chat on a topic and persists the transcript.
def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="AutoGen-style group chat runner (stdlib)")
    parser.add_argument("--topic", default="Analyze and search the regional banking sector", help="Conversation topic")
    parser.add_argument("--out-dir", default=os.environ.get("AUTOGEN_OUT_DIR", "autogen_output"))
    parser.add_argument("--max-turns", type=int, default=int(os.environ.get("AUTOGEN_MAX_TURNS", "8")))
    args = parser.parse_args(argv)

    manager = _build_desk()
    manager.config = Config(out_dir=args.out_dir, max_turns=args.max_turns)
    try:
        transcript = manager.run(args.topic)
    except ValueError as exc:
        print(f"group chat error: {exc}", file=sys.stderr)
        return 1

    for message in transcript:
        print(f"[turn {message.turn} | {message.sender}] {message.content}")

    paths = manager.save_transcript(args.out_dir)
    print(f"group chat finished after {len(transcript)} messages")
    print("transcript:", paths)
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

**What it teaches:**

- The AutoGen `GroupChat` primitive: a shared message list plus a roster, with
  the `GroupChatManager` as the speaker-selection policy — this is what separates
  AutoGen from CrewAI's task-shaped crews.
- Tools as named, registered objects (`ToolRegistry`) so agents touch the world
  through one governed surface.
- Persisting a conversation as an artifact (JSON + Markdown), not just console output.
- Termination by `TERMINATE` marker *and* by agenda exhaustion, so a chat can
  never spin forever.

---

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** A governed group-chat system where every tool call rides
rate-limit → idempotency → circuit-breaker → retry rails, every event is
audit-logged and costed, the conversation checkpoints atomically so it survives
crashes, and the order-placement call is blocked behind a human approval gate.

**Architecture:**

```
                       ┌────────────────────────────────────────────────┐
   API layer           │  /api/v1/agents/orchestrate  /execute /history │
                       └───────────────────────┬────────────────────────┘
                                               │
                       ┌───────────────────────▼────────────────────────┐
   Chat engine         │  GroupChatManager.run()                        │
                       │   per speaker:                                 │
                       │    RateLimiter -> IdempotencyGuard ->          │
                       │    CircuitBreaker -> Retry -> tool             │
                       │   high_impact calls: ApprovalGate (HITL)       │
                       └───┬──────────────────┬──────────────────┬──────┘
                           │                  │                  │
                 ┌─────────▼──────┐  ┌────────▼────────┐  ┌─────▼──────────────┐
                 │  Checkpoint    │  │  AuditLog JSONL │  │  ApprovalGate      │
                 │  (resume-safe) │  │  (IM8 evidence) │  │  (HITL)            │
                 └────────────────┘  └─────────────────┘  └────────────────────┘
```

**Key code:** `examples/27-autogen/advanced.py`

```python
# AUTO-DOCUMENTATION: logical comments: examples/27-autogen/advanced.py
# Purpose: Bank-grade AutoGen-style system: every tool call rides rate-limit -> circuit-breaker -> retry rails, messages are idempotency-deduped, tool calls are audit-logged and costed, high-impact actions sit behind a HITL gate, and the whole conversation checkpoints so it can resume after a crash.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import hashlib
import json
import os
import tempfile
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, List, Optional


def _utcnow() -> str:
    return datetime.utcnow().isoformat()


# Purpose: Define the class `AuditLog` and its public responsibility.
# Important: Append-only JSONL; every chat/tool/approval event is durable and ordered (IM8 evidence trail).
class AuditLog:
    def __init__(self, path: Path):
        self.path = path

    def record(self, event: str, **detail) -> None:
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"ts": _utcnow(), "event": event, **detail}) + "\n")


# Purpose: Define the class `RateLimiter` and its public responsibility.
# Important: Sliding-window limit per agent so no single agent can burn the shared tool budget.
class RateLimiter:
    def __init__(self, max_per_minute: int = 6):
        self.max_per_minute = max_per_minute
        self._hits: Dict[str, List[float]] = {}

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        bucket = self._hits.setdefault(key, [])
        bucket[:] = [t for t in bucket if now - t < 60.0]
        if len(bucket) >= self.max_per_minute:
            return False
        bucket.append(now)
        return True


# Purpose: Define the class `RetryPolicy` and its public responsibility.
# Important: Exponential backoff for transient tool failures; permanent errors still escalate after the budget.
class RetryPolicy:
    def __init__(self, attempts: int = 3, base_delay: float = 0.05, max_delay: float = 0.4):
        self.attempts = attempts
        self.base_delay = base_delay
        self.max_delay = max_delay

    def run(self, fn: Callable[[], str]) -> str:
        last: Optional[Exception] = None
        for attempt in range(self.attempts):
            try:
                return fn()
            except Exception as exc:
                last = exc
                time.sleep(min(self.base_delay * (2 ** attempt), self.max_delay))
        raise RuntimeError(f"tool call failed after {self.attempts} attempts: {last}")


# Purpose: Define the class `CircuitBreaker` and its public responsibility.
# Important: Trips on repeated tool failures; protects downstream services from a storm of retries.
class CircuitBreaker:
    def __init__(self, threshold: int = 3, cooldown: float = 1.5):
        self.threshold = threshold
        self.cooldown = cooldown
        self.failures = 0
        self.state = "closed"
        self.opened_at = 0.0

    def call(self, fn: Callable[[], str]) -> str:
        if self.state == "open":
            if time.monotonic() - self.opened_at > self.cooldown:
                self.state = "half_open"
            else:
                raise RuntimeError("circuit open: tool surface unavailable")
        try:
            result = fn()
        except Exception as exc:
            self.failures += 1
            if self.failures >= self.threshold:
                self.state = "open"
                self.opened_at = time.monotonic()
            raise exc
        self.failures = 0
        self.state = "closed"
        return result


# Purpose: Define the class `IdempotencyGuard` and its public responsibility.
# Important: Dedups by a deterministic content hash so replaying a checkpoint never double-executes a tool call.
class IdempotencyGuard:
    def __init__(self):
        self._seen: Dict[str, str] = {}

    def fingerprint(self, *parts: str) -> str:
        raw = "|".join(parts)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

    def apply(self, key: str, fn: Callable[[], str]) -> str:
        if key in self._seen:
            return self._seen[key]
        result = fn()
        self._seen[key] = result
        return result


# Purpose: Define the class `ApprovalGate` and its public responsibility.
# Important: HITL: high-impact tool calls stage as 'awaiting_approval' until a human approves by key.
class ApprovalGate:
    def __init__(self):
        self._approved: set = set()

    def is_approved(self, key: str) -> bool:
        return key in self._approved

    def approve(self, key: str) -> None:
        self._approved.add(key)


# Purpose: Define the class `CostTracker` and its public responsibility.
# Important: Estimates per-turn token/cost so a runaway conversation is billable and bounded.
class CostTracker:
    def __init__(self, per_turn: float = 0.001):
        self.per_turn = per_turn
        self.turns = 0
        self.cost = 0.0

    def add_turn(self) -> None:
        self.turns += 1
        self.cost += self.per_turn


# Purpose: Define the class `ToolCall` and its public responsibility.
# Important: A named tool invocation with arguments; high_impact calls require human approval before execution.
@dataclass
class ToolCall:
    name: str
    arg: str
    high_impact: bool = False


# Purpose: Define the class `Agent` and its public responsibility.
# Important: A role-based participant; tools are the only way it touches the outside world.
class Agent:
    def __init__(self, name: str, role: str, tools: List[ToolCall]):
        self.name = name
        self.role = role
        self.tools = tools


# Purpose: Define the class `GroupChatManager` and its public responsibility.
# Important: Orchestrates the conversation through every rail: rate limit -> idempotency -> circuit breaker -> retry -> tool, with audit + HITL + checkpoint + cost.
class GroupChatManager:
    def __init__(self, name: str, agents: List[Agent], workdir: Path, max_turns: int = 8):
        self.name = name
        self.agents = {agent.name: agent for agent in agents}
        self.workdir = workdir
        self.max_turns = max_turns
        self.audit = AuditLog(workdir / "chat_audit.jsonl")
        self.limiter = RateLimiter()
        self.retry = RetryPolicy()
        self.breaker = CircuitBreaker(threshold=2)
        self.guard = IdempotencyGuard()
        self.gate = ApprovalGate()
        self.cost = CostTracker()
        self.messages: List[Dict[str, str]] = []
        self.agenda = ["researcher", "analyst", "risk", "trader"]
        self.step = 0
        self.checkpoint_path = workdir / f"{name}_checkpoint.json"
        self._tools: Dict[str, Callable[[str], str]] = {}

    def register_tool(self, call: ToolCall, fn: Callable[[str], str]) -> None:
        self._tools[call.name] = fn

    def run(self, first_message: str) -> List[Dict[str, str]]:
        self._load_checkpoint()
        if not self.messages:
            self.messages.append({"sender": "user_proxy", "content": first_message})
        for _turn in range(1, self.max_turns + 1):
            speaker = self._next_speaker()
            if speaker is None:
                self.messages.append({"sender": "user_proxy", "content": "TERMINATE: session budget reached."})
                break
            latest = self.messages[-1]["content"]
            call = self._plan_call(speaker, latest)
            if call is None:
                self.messages.append({"sender": speaker.name, "content": "TERMINATE: no further action."})
                break

            if not self.limiter.allow(speaker.name):
                self.audit.record("rate_limited", agent=speaker.name, tool=call.name)
                raise RuntimeError(f"rate limit exceeded for agent '{speaker.name}'")

            if call.high_impact and not self.gate.is_approved(call.name):
                self.messages.append(
                    {"sender": speaker.name, "content": f"HITL: '{call.name}' awaits human approval."}
                )
                self.audit.record("hitl_staged", agent=speaker.name, tool=call.name)
                self._save_checkpoint()
                raise ApprovalRequired(f"tool '{call.name}' needs human approval before execution")

            key = self.guard.fingerprint(speaker.name, call.name, call.arg)
            def execute() -> str:
                return self._tools[call.name](call.arg)

            try:
                result = self.breaker.call(lambda: self.retry.run(lambda: self.guard.apply(key, execute)))
                self.cost.add_turn()
                self.audit.record("tool_ok", agent=speaker.name, tool=call.name, result=result[:80])
            except Exception as exc:
                self.audit.record("tool_failed", agent=speaker.name, tool=call.name, error=str(exc))
                raise

            self.messages.append({"sender": speaker.name, "content": f"[{speaker.role}] {result}"})
            self.step += 1
            self._save_checkpoint()

        return self.messages

    def _next_speaker(self) -> Optional[Agent]:
        if self.step >= len(self.agenda):
            return None
        return self.agents[self.agenda[self.step]]

    def _plan_call(self, agent: Agent, latest: str) -> Optional[ToolCall]:
        history = " ".join(m["content"] for m in self.messages).lower()
        for call in agent.tools:
            if call.name in history:
                return call
        return agent.tools[0] if agent.tools else None

    def _save_checkpoint(self) -> None:
        payload = {
            "saved_at": _utcnow(),
            "messages": self.messages,
            "step": self.step,
            "seen": self.guard._seen,
        }
        tmp = self.checkpoint_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        tmp.replace(self.checkpoint_path)

    def _load_checkpoint(self) -> None:
        if not self.checkpoint_path.exists():
            return
        payload = json.loads(self.checkpoint_path.read_text(encoding="utf-8"))
        self.messages = payload.get("messages", [])
        self.step = payload.get("step", 0)
        self.guard._seen = payload.get("seen", {})


# Purpose: Define the class `ApprovalRequired` and its public responsibility.
# Important: Raised when a high-impact tool hits the HITL gate; signals the caller to obtain approval and resume.
class ApprovalRequired(Exception):
    pass


# Purpose: Define the function `main` and its public responsibility.
# Important: Runs a scripted trading-desk conversation: research -> analyze -> risk review -> (HITL) -> place order, then resumes from the checkpoint after approval.
def main() -> None:
    workdir = Path(tempfile.mkdtemp(prefix="autogen_adv_"))

    tools = {
        "web_search": lambda q: f"data for '{q}': 3 sources",
        "analyze_data": lambda d: "fair value 102.40, upside 8%",
        "review_output": lambda o: "risk review: approved with 1 caution",
        "place_order": lambda o: "order 1,000 shares @ 101.90 accepted",
    }

    agents = [
        Agent("researcher", "Research", [ToolCall("web_search", "search")]),
        Agent("analyst", "Quant", [ToolCall("analyze_data", "analyze")]),
        Agent("risk", "Risk", [ToolCall("review_output", "review")]),
        Agent("trader", "Execution", [ToolCall("place_order", "place_order", high_impact=True)]),
    ]

    manager = GroupChatManager("trading_desk", agents, workdir, max_turns=6)
    for call in agents[0].tools + agents[1].tools + agents[2].tools + agents[3].tools:
        manager.register_tool(call, tools[call.name])

    try:
        manager.run("search regional banks, analyze the data, review it, then place_order a small position")
    except ApprovalRequired as exc:
        print("HITL:", exc)
        manager.gate.approve("place_order")
        print("approved by human; resuming from checkpoint...")

    for message in manager.run("search regional banks, analyze the data, review it, then place_order a small position"):
        print(f"[{message['sender']}] {message['content']}")
    print("estimated cost: ${:.3f} across {} turns".format(manager.cost.cost, manager.cost.turns))
    print("audit events recorded at:", workdir / "chat_audit.jsonl")


if __name__ == "__main__":
    main()
```

**Compliance, cost & SLO:**

- **MAS / IM8** — every transition (tool ok, tool failed, rate limited, HITL
  staged) is written to an append-only audit log; checkpoints are atomic
  (write-then-rename) so a crash mid-conversation never corrupts state.
- **Model risk** — tool calls are idempotent (`IdempotencyGuard`) so a resumed
  conversation never double-executes a side effect, e.g. a duplicate order.
- **HITL / governance** — the order call is `high_impact` and cannot run until a
  human approves it (`ApprovalGate`), satisfying the repo rule that high-impact
  actions stay behind explicit gates.
- **Cost controls** — per-agent rate limiting caps tool spend; retry attempts are
  bounded with exponential backoff; the circuit breaker stops an agent from
  hammering a failing service (and its bill); `CostTracker` makes every turn
  billable.
- **SLO targets** — p95 turn latency < 1 s for tool calls, 100% checkpoint
  durability, zero duplicate tool side effects on resume, 99.5% conversation
  completion with the retry+breaker rails, and audit completeness 100%.

**What it teaches:**

- Wrapping every agent tool call in the same resilience rails (rate limit →
  idempotency → breaker → retry) instead of scattering try/excepts through each
  agent.
- Idempotency as the bridge between *crash-safety* and *conversation-resume*:
  the checkpoint stores messages, the speaker step, and the tool-call cache.
- HITL gating as a first-class property of a `ToolCall`, not a special case in
  the caller.
- Cost tracking per turn so a runaway chat is detectable and billable.

---

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|-----------|--------|--------|----------|
| Scale | 2 agents, 1 transcript | 3 agents + manager agenda | 4 roles + HITL execution |
| Architecture | Conversation + ConversableAgent | GroupChat + ToolRegistry + GroupChatManager + persistence | Chat engine + audit + checkpoint + breaker + rate limiter + idempotency + HITL gate |
| Dependencies | Pure stdlib | Pure stdlib | Pure stdlib |
| Latency | Instant | Instant | p95 < 1 s per tool call, bounded retries |
| Reliability | None needed (demo) | Errors on unknown tool, persists transcripts | Retry/backoff, circuit breaker, atomic checkpoints, idempotent resume |
| Compliance | None | Explicit tool contracts + TERMINATE policy | Audit log (IM8), HITL gate, idempotency (no duplicate orders) |
| Cost | Free | Free | Rate-limited per agent, bounded retries, per-turn cost tracker |
| Team size | 1 engineer | 1–2 engineers | Cross-functional (research, risk, platform) |
| Observability | Console prints | Transcript files (JSON + Markdown) | Per-event audit trail + checkpoint + cost/turn |

---

## 8. Verification

```powershell
# Syntax-check all examples
python -m compileall -q examples/27-autogen

# Simple: two-agent conversation that terminates on TERMINATE
python examples/27-autogen/simple.py
#   [user_proxy (turn 0)] Draft a short earnings memo for Bank X. Start with revenues.
#   [assistant (turn 1)] Memo draft: Bank X Q3 revenue is USD 4.2B, ...
#   ...
#   [assistant (turn 3)] FINAL: Risks: ... TERMINATE
#   conversation finished after 6 messages

# Medium: group chat with tool registry + persisted transcript
python examples/27-autogen/medium.py --out-dir autogen_output
#   [turn 1 | researcher] 3 sources for '...'
#   [turn 2 | analyst] Analysis -> fair value 102.40, upside 8%.
#   [turn 3 | risk] Review scored 0.84/1.00, 1 caution.
#   [turn 4 | analyst] FINAL: BUY, fair value 102.40 (8% upside). TERMINATE
#   transcript: {'json': '.../group_chat.json', 'markdown': '.../group_chat.md'}

# Advanced: audit + checkpoint + HITL gate + idempotent order placement
python examples/27-autogen/advanced.py
#   HITL: tool 'place_order' needs human approval before execution
#   approved by human; resuming from checkpoint...
#   [trader] HITL: 'place_order' awaits human approval.
#   [trader] [Execution] order 1,000 shares @ 101.90 accepted
#   estimated cost: $0.004 across 4 turns
#   audit events recorded at: C:\Users\Legion\AppData\Local\Temp\autogen_adv_*\chat_audit.jsonl
```

Expected output highlights: the simple run shows the assistant answering and the
proxy steering until `TERMINATE`; the medium run shows one reply per agenda step
with the transcript persisted; the advanced run shows the HITL pause, the resume
from checkpoint, the idempotent order, and the audit-log location.
