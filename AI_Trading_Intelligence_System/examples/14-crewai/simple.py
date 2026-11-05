# AUTO-DOCUMENTATION: logical comments: examples/14-crewai/simple.py
# Purpose: Demonstrate the CrewAI core mechanism -- a Crew of role-based Agents, each with Tasks, executed sequentially -- in pure stdlib.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from typing import Callable, Dict, List, Optional


# Purpose: Define the class `Agent` and its public responsibility.
# Important: A role-based worker with a goal, tools, and a deterministic act() standing in for an LLM.
class Agent:
    def __init__(self, role: str, goal: str, backstory: str, tools: Optional[Dict[str, Callable]] = None):
        self.role = role
        self.goal = goal
        self.backstory = backstory
        self.tools = tools or {}

    def act(self, task: str) -> str:
        tool_name = task.get("tool", "default")
        tool = self.tools.get(tool_name, self._default)
        return tool(task.get("input", ""))

    @staticmethod
    def _default(input_text: str) -> str:
        return f"Handled: {input_text}"


# Purpose: Define the class `Task` and its public responsibility.
# Important: A unit of work assigned to one agent; carries the instruction and the expected output contract.
class Task:
    def __init__(self, description: str, expected_output: str, agent: Agent, tool: str = "default", input_text: str = ""):
        self.description = description
        self.expected_output = expected_output
        self.agent = agent
        self.tool = tool
        self.input_text = input_text
        self.result: str = ""


# Purpose: Define the class `Crew` and its public responsibility.
# Important: Sequential process: tasks run in order, each building on the previous result.
class Crew:
    def __init__(self, name: str, agents: List[Agent], tasks: List[Task], process: str = "sequential"):
        self.name = name
        self.agents = agents
        self.tasks = tasks
        self.process = process

    def kickoff(self) -> Dict[str, str]:
        results: Dict[str, str] = {}
        previous = ""
        for i, task in enumerate(self.tasks, start=1):
            context = previous if previous else task.input_text
            task.result = task.agent.act({"tool": task.tool, "input": context})
            results[f"task_{i}"] = task.result
            previous = task.result
            print(f"[{task.agent.role}] {task.result}")
        return results


# Purpose: Define the function `main` and its public responsibility.
# Important: Entry point: a 2-agent financial research crew with a task list run sequentially.
def main() -> None:
    def _search(query: str) -> str:
        return f"Found 3 sources for '{query}': earnings release, analyst note, regulatory filing."

    def _summarize(text: str) -> str:
        return f"Summary: {text[:80]}...  (key risks noted)"

    researcher = Agent(
        role="Senior Research Analyst",
        goal="Gather accurate market intelligence",
        backstory="10 years covering regional banks.",
        tools={"web_search": _search, "summarize": _summarize},
    )
    reviewer = Agent(
        role="Risk Reviewer",
        goal="Flag anything unsafe or inconsistent",
        backstory="Ex-compliance officer who distrusts hype.",
        tools={"review": lambda t: f"Review passed with 1 caution flag: {t[:40]}..."},
    )

    tasks = [
        Task(
            description="Research the latest earnings of Bank X",
            expected_output="A list of 3 key data points with sources",
            agent=researcher,
            tool="web_search",
            input_text="Bank X latest earnings",
        ),
        Task(
            description="Summarize the findings for the investment committee",
            expected_output="A 3-sentence summary highlighting risks",
            agent=researcher,
            tool="summarize",
        ),
        Task(
            description="Risk-review the summary before it leaves the desk",
            expected_output="A pass/fail verdict with any cautions",
            agent=reviewer,
            tool="review",
        ),
    ]

    crew = Crew(name="Research Crew", agents=[researcher, reviewer], tasks=tasks)
    crew.kickoff()


if __name__ == "__main__":
    main()
