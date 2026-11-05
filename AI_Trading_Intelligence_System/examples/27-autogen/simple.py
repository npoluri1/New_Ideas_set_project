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
