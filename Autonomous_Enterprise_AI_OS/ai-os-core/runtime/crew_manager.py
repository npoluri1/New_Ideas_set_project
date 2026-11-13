import json
import logging
from typing import Any, Optional

from crewai import Agent, Crew, Process, Task

logger = logging.getLogger(__name__)


class CrewManager:
    def __init__(self):
        self.crews: dict[str, Crew] = {}

    def create_marketing_crew(self) -> Crew:
        strategist = Agent(
            role="Campaign Strategist",
            goal="Design optimal multi-channel marketing campaigns",
            backstory="You are a senior marketing strategist with 15 years of enterprise experience",
            verbose=True,
            allow_delegation=True,
        )

        analyst = Agent(
            role="Analytics Expert",
            goal="Analyze campaign performance and optimize ROI",
            backstory="You are a data scientist specialized in marketing analytics and attribution modeling",
            verbose=True,
        )

        writer = Agent(
            role="Content Writer",
            goal="Create compelling, on-brand marketing copy",
            backstory="You are an award-winning copywriter with expertise in digital marketing",
            verbose=True,
        )

        campaign_plan = Task(
            description="Create a comprehensive campaign plan including budget allocation, channel mix, timeline, and KPIs",
            agent=strategist,
            expected_output="Detailed campaign strategy document",
        )

        performance_forecast = Task(
            description="Analyze the campaign plan and provide ROI projections, risk assessment, and optimization recommendations",
            agent=analyst,
            expected_output="Performance forecast with ROI estimates and recommendations",
        )

        crew = Crew(
            agents=[strategist, analyst, writer],
            tasks=[campaign_plan, performance_forecast],
            process=Process.sequential,
            verbose=True,
        )
        return crew

    def create_technical_crew(self) -> Crew:
        architect = Agent(
            role="Solution Architect",
            goal="Design scalable system architectures",
            backstory="You are a cloud solution architect specializing in distributed systems",
            verbose=True,
        )

        developer = Agent(
            role="Developer",
            goal="Implement solutions following best practices",
            backstory="You are a senior full-stack developer with expertise in microservices",
            verbose=True,
        )

        qa = Agent(
            role="QA Engineer",
            goal="Ensure solution quality through comprehensive testing",
            backstory="You are a QA engineer specializing in automated testing",
            verbose=True,
        )

        design_task = Task(
            description="Design system architecture for the given requirements including component diagram, data flow, and deployment strategy",
            agent=architect,
            expected_output="Architecture design document",
        )

        crew = Crew(
            agents=[architect, developer, qa],
            tasks=[design_task],
            process=Process.hierarchical,
            verbose=True,
        )
        return crew

    def register_crew(self, name: str, crew: Crew):
        self.crews[name] = crew
        logger.info("Registered crew: %s", name)

    async def run_crew(self, name: str, inputs: dict) -> dict:
        crew = self.crews.get(name)
        if not crew:
            raise ValueError(f"Unknown crew: {name}")
        result = crew.kickoff(inputs=inputs)
        return {"crew": name, "result": str(result)}
