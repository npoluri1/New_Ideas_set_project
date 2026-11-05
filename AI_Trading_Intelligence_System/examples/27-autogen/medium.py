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
