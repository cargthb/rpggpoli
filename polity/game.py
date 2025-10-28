"""Game orchestrator for POLITY."""
from __future__ import annotations

import itertools
import random
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional

from .automation import AutomationDirector, default_director
from .config import DIFFICULTIES, DEFAULT_VICTORY_CONDITIONS, Difficulty, Pace
from .events import Event, cycle_events
from .polity import Polity
from .world import World, generate_world


@dataclass
class SimulationClock:
    """Tracks time progression using multiple cadences."""

    day: int = 0
    week: int = 0
    hour: int = 0
    season: int = 0
    month: int = 0

    def advance(self) -> None:
        self.day += 1
        self.hour = (self.hour + 24) % 24
        if self.day % 7 == 0:
            self.week += 1
        if self.day % 90 == 0:
            self.season += 1
        if self.day % 30 == 0:
            self.month += 1


@dataclass
class Game:
    """High-level game container managing polities and world state."""

    difficulty: Difficulty
    pace: Pace
    world: World
    polities: List[Polity]
    victory_conditions: List[str] = field(default_factory=lambda: DEFAULT_VICTORY_CONDITIONS.copy())
    clock: SimulationClock = field(default_factory=SimulationClock)
    automation_director: AutomationDirector | None = None
    event_log: List[str] = field(default_factory=list)
    world_state: Dict[str, float] = field(default_factory=dict)

    @classmethod
    def new_game(
        cls,
        difficulty_name: str = "Normal",
        pace: Pace = Pace.TURN_BASED,
        map_size: tuple[int, int] = (16, 10),
        seed: Optional[int] = None,
        num_ai_polities: int = 4,
    ) -> "Game":
        difficulty = DIFFICULTIES[difficulty_name]
        world = generate_world(map_size[0], map_size[1], seed=seed)
        polities = [Polity.generate("Player", seed=seed)]
        for index in range(num_ai_polities):
            polities.append(Polity.generate(f"AI Polity {index + 1}", seed=(seed or 0) + index + 1))
        automation_director = default_director(difficulty.automation_reliability)
        return cls(
            difficulty=difficulty,
            pace=pace,
            world=world,
            polities=polities,
            automation_director=automation_director,
            world_state={"coast_access": world.coast_access_ratio()},
        )

    def run_turn(self) -> Dict[str, Dict[str, float]]:
        """Advance the simulation by one turn and collect summaries."""

        summaries: Dict[str, Dict[str, float]] = {}
        self.clock.advance()
        industrial_output = 0.0
        rewilding_effort = 0.0
        for polity in self.polities:
            difficulty_factor = self.difficulty.enemy_aggression
            context = polity.tick(difficulty_factor, self.world_state)
            summaries[polity.name] = context
            industrial_output += context.get("economy:gdp", 0.0)
            rewilding_effort += context.get("infrastructure:rewilding", 0.0)
            self._process_automation(polity, context)
        self.world_state = self.world.tick(industrial_output, rewilding_effort, self.difficulty.disaster_frequency)
        for event in self._run_events():
            self.event_log.append(f"Day {self.clock.day}: {event.title}")
        return summaries

    def _process_automation(self, polity: Polity, context: Dict[str, float]) -> None:
        context.update({"treasury": polity.treasury, "unrest": polity.unrest})
        if not self.automation_director:
            return
        baseline = dict(context)
        self.automation_director.tick(context)
        changed: Dict[str, float] = {}
        for key, value in context.items():
            if key not in baseline or baseline[key] != value:
                if key.split(":")[0] in {"economy", "politics", "population", "military", "infrastructure", "treasury", "unrest"}:
                    changed[key] = value
        if changed:
            polity.apply_automation(changed)
            context["treasury"] = polity.treasury
            context["unrest"] = polity.unrest

    def _run_events(self) -> Iterable[Event]:
        global_context = {"difficulty": self.difficulty.name}
        for event in cycle_events(global_context, self.difficulty.disaster_frequency):
            yield event

    def summary(self) -> str:
        lines = [f"POLITY Simulation — Difficulty: {self.difficulty.name}"]
        for polity in self.polities:
            lines.append(
                f"{polity.name}: unrest={polity.unrest:.2f} treasury={polity.treasury:.1f} prestige={polity.prestige:.2f}"
            )
        if self.world_state:
            lines.append(
                "World: temp_trend={:.3f} sea_level={:.3f} biodiversity={:.3f}".format(
                    self.world_state.get("temperature_trend", 0.0),
                    self.world_state.get("sea_level", 0.0),
                    self.world_state.get("biodiversity", 0.0),
                )
            )
        if self.event_log:
            lines.append("Recent events:")
            lines.extend(f"- {log}" for log in itertools.islice(reversed(self.event_log), 0, 5))
        return "\n".join(lines)

    def victory_check(self) -> Optional[str]:
        for condition in self.victory_conditions:
            if condition == "Survival" and self.clock.day > 365:
                return "Survival"
            if condition == "Economic Dominance" and any(
                polity.economy.indicators.gdp > 5_000 for polity in self.polities
            ):
                return "Economic Dominance"
        return None


def quick_playthrough(turns: int = 10, seed: Optional[int] = None) -> List[str]:
    """Run a short simulation for demonstration purposes."""

    game = Game.new_game(seed=seed)
    history: List[str] = []
    for _ in range(turns):
        summaries = game.run_turn()
        victory = game.victory_check()
        history.append(game.summary())
        if victory:
            history.append(f"Victory achieved: {victory}")
            break
    return history
