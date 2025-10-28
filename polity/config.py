"""Configuration and difficulty definitions for POLITY."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Dict


class Pace(Enum):
    """Enumerates the pacing models available to the player."""

    REAL_TIME = "real_time"
    TURN_BASED = "turn_based"


@dataclass(frozen=True)
class Difficulty:
    """Encapsulates difficulty scaling knobs for the simulation."""

    name: str
    enemy_aggression: float
    resource_scarcity: float
    disaster_frequency: float
    ai_cunning: float
    fog_severity: float
    diplomatic_ruthlessness: float
    automation_reliability: float


DIFFICULTIES: Dict[str, Difficulty] = {
    "Story": Difficulty(
        name="Story",
        enemy_aggression=0.5,
        resource_scarcity=0.5,
        disaster_frequency=0.75,
        ai_cunning=0.6,
        fog_severity=0.5,
        diplomatic_ruthlessness=0.6,
        automation_reliability=1.0,
    ),
    "Normal": Difficulty(
        name="Normal",
        enemy_aggression=1.0,
        resource_scarcity=1.0,
        disaster_frequency=1.0,
        ai_cunning=1.0,
        fog_severity=1.0,
        diplomatic_ruthlessness=1.0,
        automation_reliability=0.95,
    ),
    "Hard": Difficulty(
        name="Hard",
        enemy_aggression=1.3,
        resource_scarcity=1.2,
        disaster_frequency=1.2,
        ai_cunning=1.2,
        fog_severity=1.2,
        diplomatic_ruthlessness=1.3,
        automation_reliability=0.9,
    ),
    "Iron": Difficulty(
        name="Iron",
        enemy_aggression=1.6,
        resource_scarcity=1.5,
        disaster_frequency=1.5,
        ai_cunning=1.5,
        fog_severity=1.5,
        diplomatic_ruthlessness=1.6,
        automation_reliability=0.85,
    ),
    "Apocalypse": Difficulty(
        name="Apocalypse",
        enemy_aggression=2.0,
        resource_scarcity=2.0,
        disaster_frequency=2.0,
        ai_cunning=2.1,
        fog_severity=2.0,
        diplomatic_ruthlessness=2.2,
        automation_reliability=0.8,
    ),
}


DEFAULT_VICTORY_CONDITIONS = [
    "Hegemony",
    "Cultural Radiance",
    "Scientific Ascension",
    "Ecological Stewardship",
    "Popular Mandate",
    "Economic Dominance",
    "Religious Legitimacy",
    "Survival",
]
