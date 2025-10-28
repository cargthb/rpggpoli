"""Dynamic events and narrative hooks."""
from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Dict, Iterable, List


@dataclass
class Event:
    """A narrative event with consequences."""

    title: str
    description: str
    effects: Dict[str, float]


EVENT_LIBRARY: List[Event] = [
    Event(
        "Harvest Windfall",
        "Farmers report record yields across fertile provinces.",
        {"food": 50.0, "happiness": 0.05},
    ),
    Event(
        "Industrial Accident",
        "A catastrophic failure in a state factory triggers protests.",
        {"unrest": 0.1, "gdp": -20.0},
    ),
    Event(
        "Cultural Renaissance",
        "Artists backed by the ministry debut works that awe the populace.",
        {"happiness": 0.08, "soft_power": 0.1},
    ),
    Event(
        "Border Skirmish",
        "Forces clash near a disputed frontier, raising tensions.",
        {"unrest": 0.05, "intel": 0.1},
    ),
    Event(
        "Financial Panic",
        "Speculators dump bonds after rumors of insolvency, stressing banks.",
        {"economy:debt": 80.0, "economy:inflation": 0.01, "unrest": 0.03},
    ),
    Event(
        "Sea Level Surge",
        "A cyclonic system pushes tides inland, testing coastal defenses.",
        {"infrastructure:pollution": 0.05, "military:logistics": -0.05},
    ),
    Event(
        "Rewilding Bloom",
        "Ecologists celebrate thriving habitats, boosting morale and tourism.",
        {"population:happiness": 0.04, "infrastructure:rewilding": 0.02},
    ),
]


def roll_event(seed: int | None = None) -> Event:
    rng = random.Random(seed)
    return rng.choice(EVENT_LIBRARY)


def apply_event(event: Event, context: Dict[str, float]) -> None:
    for key, value in event.effects.items():
        context[key] = context.get(key, 0.0) + value


def cycle_events(context: Dict[str, float], difficulty_factor: float) -> Iterable[Event]:
    if random.random() < 0.3 * difficulty_factor:
        event = random.choice(EVENT_LIBRARY)
        apply_event(event, context)
        yield event
