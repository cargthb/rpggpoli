"""Military logistics and warfare abstraction."""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Dict, List, Mapping


@dataclass
class ForceGroup:
    """Represents a combined arms force."""

    name: str
    strength: float
    experience: float
    supply: float
    morale: float
    readiness: float = 0.5

    def tick(self, logistics: float, doctrine_bonus: float, rotation: float) -> Dict[str, float]:
        attrition = random.uniform(0.01, 0.03) * (1 - logistics)
        self.strength = max(0.0, self.strength * (1 - attrition) + rotation)
        supply_gain = logistics * 0.05
        self.supply = max(0.0, min(1.0, self.supply + supply_gain - 0.02))
        morale_shift = 0.01 * (self.supply - 0.5) + doctrine_bonus
        self.morale = max(0.0, min(1.0, self.morale + morale_shift))
        self.experience = max(0.0, min(1.0, self.experience + 0.01 * doctrine_bonus + rotation * 0.001))
        self.readiness = max(0.1, min(1.0, self.readiness + logistics * 0.02 - rotation * 0.005))
        return {
            "strength": self.strength,
            "morale": self.morale,
            "supply": self.supply,
            "readiness": self.readiness,
        }


@dataclass
class LogisticsHub:
    """Represents a strategic logistics node supporting forces."""

    name: str
    capacity: float
    efficiency: float
    disruption: float = 0.1

    def tick(self, investment: float) -> float:
        resilience = investment * 0.05
        self.disruption = max(0.0, self.disruption - resilience)
        self.efficiency = max(0.2, min(1.2, self.efficiency + investment * 0.1 - self.disruption * 0.05))
        throughput = self.capacity * self.efficiency * (1 - self.disruption)
        return throughput


@dataclass
class Doctrine:
    """Captures doctrinal focus and its battlefield effects."""

    focus: str
    training_intensity: float = 0.2
    flexibility: float = 0.3

    def tick(self, research: float, directives: Mapping[str, float]) -> float:
        training_shift = directives.get("military:training_shift", 0.0)
        self.training_intensity = max(0.0, min(1.0, self.training_intensity + research * 0.05 + training_shift))
        self.flexibility = max(0.1, min(1.0, self.flexibility + research * 0.03 - training_shift * 0.5))
        if self.focus == "Combined Arms":
            return 0.06 * self.flexibility
        if self.focus == "Air Dominance":
            return 0.04 + self.training_intensity * 0.04
        return 0.03


@dataclass
class ReservePool:
    """Tracks reserve forces ready for mobilization."""

    manpower: float = 40.0
    equipment: float = 50.0

    def mobilize(self, quota: float) -> float:
        mobilized = min(self.manpower, quota)
        self.manpower = max(0.0, self.manpower - mobilized)
        self.equipment = max(0.0, self.equipment - mobilized * 0.5)
        return mobilized

    def reinforce(self, investment: float) -> None:
        self.manpower += investment * 10
        self.equipment += investment * 8


@dataclass
class MilitaryState:
    """Top-level controller for military operations."""

    army: ForceGroup
    navy: ForceGroup
    airforce: ForceGroup
    logistics_efficiency: float = 0.6
    doctrine_focus: float = 0.2
    logistics_hubs: List[LogisticsHub] = field(default_factory=list)
    doctrine: Doctrine = field(default_factory=lambda: Doctrine("Combined Arms"))
    reserves: ReservePool = field(default_factory=ReservePool)
    intelligence_network: float = 0.4

    def __post_init__(self) -> None:
        if not self.logistics_hubs:
            self.logistics_hubs.append(LogisticsHub("Central Depot", capacity=80.0, efficiency=0.6))

    def tick(self, difficulty_factor: float, directives: Mapping[str, float]) -> Dict[str, float]:
        logistics = max(0.1, self.logistics_efficiency * difficulty_factor)
        logistics_investment = directives.get("military:logistics_boost", 0.0)
        hub_support = sum(hub.tick(logistics_investment) for hub in self.logistics_hubs)
        logistics += hub_support * 0.001
        doctrine_bonus = self.doctrine_focus * 0.05 + self.doctrine.tick(difficulty_factor, directives)
        conscription = directives.get("military:conscription_quota", 0.0)
        mobilized = self.reserves.mobilize(conscription)
        rotation = mobilized * 0.1
        naval_invest = directives.get("military:naval_investment", 0.0)
        self.navy.readiness = min(1.0, self.navy.readiness + naval_invest)
        intel_shift = directives.get("military:intel_priority", 0.0)
        self.intelligence_network = max(0.1, min(1.0, self.intelligence_network + intel_shift + logistics_investment * 0.02))
        summary = {
            "army": self.army.tick(logistics, doctrine_bonus, rotation),
            "navy": self.navy.tick(logistics * 0.9, doctrine_bonus * 0.8 + naval_invest, rotation * 0.5),
            "airforce": self.airforce.tick(logistics * 1.1, doctrine_bonus * 1.2, rotation * 0.3),
        }
        intel = random.uniform(0.2, 0.8) * difficulty_factor * self.intelligence_network
        summary.update(
            {
                "intel": intel,
                "logistics": logistics,
                "reserves": self.reserves.manpower,
                "naval_focus": naval_invest,
            }
        )
        return summary

    def apply_directives(self, directives: Mapping[str, float]) -> None:
        if "military:logistics_boost" in directives:
            self.logistics_efficiency = min(1.2, self.logistics_efficiency + directives["military:logistics_boost"] * 0.3)
        if "military:naval_investment" in directives:
            self.navy.experience = min(1.0, self.navy.experience + directives["military:naval_investment"] * 0.1)
        if "military:conscription_quota" in directives:
            self.reserves.reinforce(directives["military:conscription_quota"] * 0.05)
