# AUTO-DOCUMENTATION: logical comments: examples/01-artificial-intelligence/simple.py
# Purpose: Demonstrate the core AI mechanism — a goal-based agent that perceives
#          a grid world, plans a path with breadth-first search, and acts one
#          step at a time. Pure Python stdlib; no third-party imports.
# Execution guide: imports first, declarations define reusable behavior, and the
#          `main()` entry point runs the demo.
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

Cell = Tuple[int, int]


# Purpose: Define the class `GridWorld` and its public responsibility.
# Important: Represents the environment as a 2-D grid; obstacles cannot be
#            entered. This is the "world model" the agent queries.
class GridWorld:
    def __init__(self, width: int, height: int, obstacles: List[Cell]):
        self.width = width
        self.height = height
        self._obstacles = set(obstacles)

    def is_walkable(self, cell: Cell) -> bool:
        x, y = cell
        if not (0 <= x < self.width and 0 <= y < self.height):
            return False
        return cell not in self._obstacles


# Purpose: Define the class `Planner` and its public responsibility.
# Important: BFS guarantees the shortest path in an unweighted grid; tracking
#            `came_from` lets us reconstruct the route after the goal is found.
class Planner:
    def __init__(self, world: GridWorld):
        self.world = world

    def plan(self, start: Cell, goal: Cell) -> List[Cell]:
        queue: deque[Tuple[Cell, List[Cell]]] = deque([(start, [start])])
        visited = {start}
        while queue:
            current, path = queue.popleft()
            if current == goal:
                return path
            for neighbor in self._neighbors(current):
                if neighbor in visited:
                    continue
                visited.add(neighbor)
                queue.append((neighbor, path + [neighbor]))
        return []

    def _neighbors(self, cell: Cell) -> List[Cell]:
        x, y = cell
        candidates = [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
        return [c for c in candidates if self.world.is_walkable(c)]


# Purpose: Define the class `GoalBasedAgent` and its public responsibility.
# Important: This is the classic perceive -> reason -> act loop. The agent only
#            executes ONE move per act() call so it can re-plan if the world
#            changes between steps (robustness over a pre-computed script).
@dataclass
class GoalBasedAgent:
    world: GridWorld
    goal: Cell
    position: Cell = field(init=False)
    _plan: List[Cell] = field(default_factory=list, init=False)

    def __post_init__(self):
        self.position = self._find_start()

    def _find_start(self) -> Cell:
        for y in range(self.world.height):
            for x in range(self.world.width):
                if self.world.is_walkable((x, y)) and (x, y) != self.goal:
                    return (x, y)
        raise ValueError("No walkable start cell found")

    def perceive(self) -> Dict[str, object]:
        # Perception: convert the raw grid into a feature the planner can use.
        return {"position": self.position, "goal": self.goal, "blocked": self.world._obstacles}

    def reason(self) -> None:
        # Reasoning: plan the full route once, then follow it.
        if not self._plan:
            self._plan = Planner(self.world).plan(self.position, self.goal)

    def act(self) -> Cell:
        self.reason()
        if not self._plan:
            return self.position
        next_cell = self._plan[0]
        # Consuming the final planned cell means we arrived at the goal.
        self._plan = self._plan[1:]
        self.position = next_cell
        return self.position

    def reached_goal(self) -> bool:
        return self.position == self.goal


def main() -> None:
    world = GridWorld(width=5, height=5, obstacles=[(2, 2), (2, 3), (3, 2)])
    agent = GoalBasedAgent(world=world, goal=(4, 4))

    steps = 0
    while not agent.reached_goal() and steps < 50:
        pos = agent.act()
        steps += 1
    print(f"Goal reached at {agent.position} in {steps} steps")
    print(f"Planned route fully consumed: {not agent._plan}")


if __name__ == "__main__":
    main()
