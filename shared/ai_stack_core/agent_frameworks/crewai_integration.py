import asyncio
import logging
import os
from typing import Any, Callable, Dict, List, Optional, Type, Union
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

try:
    from crewai import Agent, Task, Crew, Process
    from crewai.tools import BaseTool
    from crewai.tools.structured_tool import CrewStructuredTool
    from crewai.crews import CrewOutput
    CREWAI_AVAILABLE = True
    logger.debug("CrewAI imports successful")
except ImportError as e:
    CREWAI_AVAILABLE = False
    logger.warning(f"CrewAI not available: {e}")

try:
    from crewai_tools import (
        SerperDevTool, ScrapeWebsiteTool, FileReadTool,
        PDFSearchTool, TXTSearchTool, JSONSearchTool
    )
    CREWAI_TOOLS_AVAILABLE = True
except ImportError:
    CREWAI_TOOLS_AVAILABLE = False


@dataclass
class AgentConfig:
    role: str
    goal: str
    backstory: str = ""
    llm_model: str = "gpt-4o"
    temperature: float = 0.7
    max_iter: int = 15
    verbose: bool = True
    allow_delegation: bool = False
    memory: bool = True
    tools: List[Any] = field(default_factory=list)


@dataclass
class TaskConfig:
    description: str
    expected_output: str
    agent_name: str = ""
    context_from: List[str] = field(default_factory=list)
    async_exec: bool = False


@dataclass
class CrewResult:
    raw: str = ""
    json_dict: Dict[str, Any] = field(default_factory=dict)
    tasks_output: List[Any] = field(default_factory=list)
    token_usage: int = 0
    agent_names: List[str] = field(default_factory=list)
    duration_ms: float = 0.0


class AgentFactory:
    @staticmethod
    def create_agent(
        role: str,
        goal: str,
        backstory: str = "",
        llm_model: str = "gpt-4o",
        temperature: float = 0.7,
        max_iter: int = 15,
        verbose: bool = True,
        allow_delegation: bool = False,
        memory: bool = True,
        tools: Optional[List[Any]] = None,
        **kwargs: Any,
    ) -> Agent:
        if not CREWAI_AVAILABLE:
            raise ImportError("crewai is not installed")
        return Agent(
            role=role,
            goal=goal,
            backstory=backstory or f"Expert in {role.lower()}.",
            llm_model=llm_model,
            temperature=temperature,
            max_iter=max_iter,
            verbose=verbose,
            allow_delegation=allow_delegation,
            memory=memory,
            tools=tools or [],
            **kwargs,
        )

    @staticmethod
    def from_config(config: AgentConfig) -> Agent:
        return AgentFactory.create_agent(
            role=config.role,
            goal=config.goal,
            backstory=config.backstory,
            llm_model=config.llm_model,
            temperature=config.temperature,
            max_iter=config.max_iter,
            verbose=config.verbose,
            allow_delegation=config.allow_delegation,
            memory=config.memory,
            tools=config.tools,
        )


class TaskFactory:
    @staticmethod
    def create_task(
        description: str,
        expected_output: str,
        agent: Agent,
        context: Optional[List[Task]] = None,
        async_exec: bool = False,
        **kwargs: Any,
    ) -> Task:
        if not CREWAI_AVAILABLE:
            raise ImportError("crewai is not installed")
        return Task(
            description=description,
            expected_output=expected_output,
            agent=agent,
            context=context or [],
            async_execution=async_exec,
            **kwargs,
        )

    @staticmethod
    def create_tasks_sequentially(
        task_configs: List[TaskConfig],
        agents: Dict[str, Agent],
    ) -> List[Task]:
        tasks: List[Task] = []
        for i, cfg in enumerate(task_configs):
            agent = agents.get(cfg.agent_name)
            if not agent:
                raise ValueError(f"Agent '{cfg.agent_name}' not found for task: {cfg.description}")
            context = [tasks[idx] for idx, name in enumerate(task_configs) if task_configs[i].agent_name in cfg.context_from]
            task = TaskFactory.create_task(
                description=cfg.description,
                expected_output=cfg.expected_output,
                agent=agent,
                context=context if context else None,
                async_exec=cfg.async_exec,
            )
            tasks.append(task)
        return tasks


class ToolFactory:
    @staticmethod
    def create_tool(
        name: str,
        func: Callable,
        description: str,
        **kwargs: Any,
    ) -> BaseTool:
        if not CREWAI_AVAILABLE:
            raise ImportError("crewai is not installed")

        class _DynamicTool(BaseTool):
            _run: Callable = func
            name: str = name
            description: str = description

            def _run(self, *args: Any, **kwargs: Any) -> Any:
                return self._run(*args, **kwargs)

        return _DynamicTool(**kwargs)

    @staticmethod
    def create_serper_tool(**kwargs: Any) -> Any:
        if not CREWAI_TOOLS_AVAILABLE:
            raise ImportError("crewai-tools not installed")
        return SerperDevTool(**kwargs)

    @staticmethod
    def create_scrape_website_tool(**kwargs: Any) -> Any:
        if not CREWAI_TOOLS_AVAILABLE:
            raise ImportError("crewai-tools not installed")
        return ScrapeWebsiteTool(**kwargs)

    @staticmethod
    def create_file_read_tool(**kwargs: Any) -> Any:
        if not CREWAI_TOOLS_AVAILABLE:
            raise ImportError("crewai-tools not installed")
        return FileReadTool(**kwargs)


class CrewFactory:
    @staticmethod
    def create_crew(
        agents: List[Agent],
        tasks: List[Task],
        process: Process = Process.sequential,
        verbose: bool = True,
        memory: bool = True,
        **kwargs: Any,
    ) -> Crew:
        if not CREWAI_AVAILABLE:
            raise ImportError("crewai is not installed")
        return Crew(
            agents=agents,
            tasks=tasks,
            process=process,
            verbose=verbose,
            memory=memory,
            **kwargs,
        )

    @staticmethod
    def create_hierarchical_crew(
        agents: List[Agent],
        tasks: List[Task],
        manager_llm_model: str = "gpt-4o",
        verbose: bool = True,
        **kwargs: Any,
    ) -> Crew:
        if not CREWAI_AVAILABLE:
            raise ImportError("crewai is not installed")
        return Crew(
            agents=agents,
            tasks=tasks,
            process=Process.hierarchical,
            manager_llm_model=manager_llm_model,
            verbose=verbose,
            **kwargs,
        )


class OutputTracker:
    @staticmethod
    def extract_result(crew_output: CrewOutput) -> CrewResult:
        try:
            result = CrewResult(
                raw=str(crew_output.raw) if crew_output.raw else "",
                tasks_output=list(crew_output.tasks_output) if hasattr(crew_output, "tasks_output") else [],
            )
            if hasattr(crew_output, "json_dict") and crew_output.json_dict:
                result.json_dict = crew_output.json_dict
            if hasattr(crew_output, "token_usage"):
                result.token_usage = crew_output.token_usage
            return result
        except Exception as e:
            logger.error(f"Failed to extract crew output: {e}")
            return CrewResult(raw=str(crew_output))

    @staticmethod
    def task_summary(tasks: List[Task]) -> List[Dict[str, Any]]:
        summaries = []
        for task in tasks:
            summaries.append({
                "description": task.description[:100] if task.description else "",
                "expected_output": task.expected_output[:100] if task.expected_output else "",
                "agent": task.agent.role if task.agent else None,
                "async": task.async_execution,
            })
        return summaries


class CrewOrchestrator:
    def __init__(self):
        if not CREWAI_AVAILABLE:
            raise ImportError("crewai is not installed")
        self._agents: Dict[str, Agent] = {}
        self._tasks: List[Task] = []
        self._crew: Optional[Crew] = None
        self._last_result: Optional[CrewResult] = None

    def add_agent(
        self,
        name: str,
        role: str,
        goal: str,
        backstory: str = "",
        tools: Optional[List[Any]] = None,
        **kwargs: Any,
    ) -> "CrewOrchestrator":
        agent = AgentFactory.create_agent(
            role=role, goal=goal, backstory=backstory, tools=tools or [], **kwargs
        )
        self._agents[name] = agent
        return self

    def add_task(
        self,
        description: str,
        expected_output: str,
        agent_name: str,
        context_from: Optional[List[str]] = None,
        async_exec: bool = False,
    ) -> "CrewOrchestrator":
        agent = self._agents.get(agent_name)
        if not agent:
            raise ValueError(f"Agent '{agent_name}' not found")
        context_tasks = []
        if context_from:
            for ctx_name in context_from:
                for t in self._tasks:
                    if ctx_name in str(t.description):
                        context_tasks.append(t)
        task = TaskFactory.create_task(
            description=description,
            expected_output=expected_output,
            agent=agent,
            context=context_tasks if context_tasks else None,
            async_exec=async_exec,
        )
        self._tasks.append(task)
        return self

    def build_crew(
        self,
        process: Process = Process.sequential,
        verbose: bool = True,
        **kwargs: Any,
    ) -> "CrewOrchestrator":
        if process == Process.hierarchical:
            self._crew = CrewFactory.create_hierarchical_crew(
                agents=list(self._agents.values()),
                tasks=self._tasks,
                verbose=verbose,
                **kwargs,
            )
        else:
            self._crew = CrewFactory.create_crew(
                agents=list(self._agents.values()),
                tasks=self._tasks,
                process=process,
                verbose=verbose,
                **kwargs,
            )
        return self

    def run(self, inputs: Optional[Dict[str, Any]] = None) -> CrewResult:
        if not self._crew:
            raise RuntimeError("Crew not built. Call build_crew first.")
        try:
            import time
            start = time.time()
            result = self._crew.kickoff(inputs=inputs or {})
            duration = (time.time() - start) * 1000
            tracked = OutputTracker.extract_result(result)
            tracked.duration_ms = duration
            tracked.agent_names = list(self._agents.keys())
            self._last_result = tracked
            logger.info(f"Crew run completed in {duration:.0f}ms")
            return tracked
        except Exception as e:
            logger.error(f"Crew run failed: {e}")
            raise

    async def arun(self, inputs: Optional[Dict[str, Any]] = None) -> CrewResult:
        if not self._crew:
            raise RuntimeError("Crew not built. Call build_crew first.")
        try:
            import time
            start = time.time()

            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(None, self._crew.kickoff, inputs or {})

            duration = (time.time() - start) * 1000
            tracked = OutputTracker.extract_result(result)
            tracked.duration_ms = duration
            tracked.agent_names = list(self._agents.keys())
            self._last_result = tracked
            logger.info(f"Crew async run completed in {duration:.0f}ms")
            return tracked
        except Exception as e:
            logger.error(f"Crew async run failed: {e}")
            raise

    def get_last_result(self) -> Optional[CrewResult]:
        return self._last_result


class CrewAIIntegration:
    def __init__(self):
        self.agent = AgentFactory()
        self.task = TaskFactory()
        self.tools = ToolFactory()
        self.crew = CrewFactory()
        self.output = OutputTracker()
        self.orchestrator = CrewOrchestrator

    def check_availability(self) -> Dict[str, bool]:
        return {
            "core": CREWAI_AVAILABLE,
            "crewai_tools": CREWAI_TOOLS_AVAILABLE,
        }
