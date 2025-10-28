"""Political institutions and events."""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Dict, List, Mapping


@dataclass
class Law:
    """Represents a single law or policy toggle."""

    name: str
    progress: float = 0.0
    support: float = 0.5

    def tick(self, momentum: float) -> None:
        self.progress = max(0.0, min(1.0, self.progress + 0.1 * momentum * (self.support - 0.4)))


@dataclass
class Faction:
    """Political faction with agendas and mobilization."""

    name: str
    influence: float
    cohesion: float
    agenda: str

    def tick(self, approval: float, unrest: float) -> Dict[str, float]:
        volatility = random.uniform(-0.03, 0.03)
        self.cohesion = max(0.1, min(1.0, self.cohesion + volatility + approval * 0.02 - unrest * 0.03))
        self.influence = max(0.05, min(1.5, self.influence + self.cohesion * 0.01 - unrest * 0.02))
        return {"influence": self.influence, "cohesion": self.cohesion}


@dataclass
class CabinetPortfolio:
    """Represents a ministerial portfolio balancing loyalty and competence."""

    name: str
    competence: float
    loyalty: float
    stress: float = 0.2

    def tick(self, unrest: float, propaganda: float) -> Dict[str, float]:
        workload = random.uniform(0.01, 0.05) + unrest * 0.05
        morale_boost = propaganda * 0.02
        self.stress = max(0.0, min(1.0, self.stress + workload - morale_boost))
        effectiveness = self.competence * (1 - self.stress) * (0.8 + self.loyalty * 0.2)
        return {"effectiveness": effectiveness, "stress": self.stress}


@dataclass
class GovernmentBody:
    """Simplified model of a political chamber."""

    name: str
    approval: float
    laws: List[Law] = field(default_factory=list)

    def tick(self, legitimacy: float, unrest: float) -> Dict[str, float]:
        modifiers: Dict[str, float] = {}
        delta = (legitimacy - unrest) * 0.05
        self.approval = max(0.0, min(1.0, self.approval + delta))
        for law in self.laws:
            momentum = legitimacy - unrest + (self.approval - 0.5)
            law.tick(momentum)
            modifiers[f"law:{law.name}"] = law.progress
        modifiers["approval"] = self.approval
        return modifiers


@dataclass
class ElectionSystem:
    """Encapsulates the election schedule."""

    term_length: int
    current_term: int = 0

    def tick(self) -> bool:
        self.current_term += 1
        if self.current_term >= self.term_length:
            self.current_term = 0
            return True
        return False


@dataclass
class PoliticalState:
    """Aggregates political subsystems for a polity."""

    government: GovernmentBody
    election_system: ElectionSystem
    liberties: float = 0.6
    propaganda: float = 0.2
    corruption: float = 0.3
    factions: List[Faction] = field(default_factory=list)
    cabinet: List[CabinetPortfolio] = field(default_factory=list)

    def tick(self, demographics_modifiers: Dict[str, float], unrest: float) -> Dict[str, float]:
        legitimacy = demographics_modifiers.get("legitimacy", 0.6)
        policy_modifiers = self.government.tick(legitimacy, unrest)
        if self.election_system.tick():
            self._run_election(demographics_modifiers, unrest)
        faction_scores = [faction.tick(self.government.approval, unrest) for faction in self.factions]
        cabinet_scores = [portfolio.tick(unrest, self.propaganda) for portfolio in self.cabinet]
        self.corruption = max(0.0, min(1.0, self.corruption + unrest * 0.01 - legitimacy * 0.02))
        stability = max(0.0, min(1.0, legitimacy - unrest * 0.4 + sum(s["cohesion"] for s in faction_scores) * 0.02))
        policy_modifiers.update(
            {
                "civil_liberties": self.liberties,
                "propaganda": self.propaganda,
                "legitimacy": legitimacy,
                "faction_pressure": sum(score["influence"] for score in faction_scores),
                "cabinet_effectiveness": sum(score["effectiveness"] for score in cabinet_scores) / max(1, len(cabinet_scores)),
                "corruption": self.corruption,
                "stability": stability,
            }
        )
        return policy_modifiers

    def _run_election(self, demographics_modifiers: Dict[str, float], unrest: float) -> None:
        base = demographics_modifiers.get("happiness", 0.5)
        swing = random.uniform(-0.1, 0.1)
        self.government.approval = max(0.0, min(1.0, base + swing - unrest * 0.5))
        self.propaganda = max(0.0, min(1.0, self.propaganda * 0.95))
        for faction in self.factions:
            faction.influence = max(0.05, min(1.5, faction.influence + swing * 0.1))

    def apply_directives(self, directives: Mapping[str, float]) -> None:
        if "politics:liberties_delta" in directives:
            self.liberties = max(0.0, min(1.0, self.liberties + directives["politics:liberties_delta"]))
        if "politics:propaganda_delta" in directives:
            self.propaganda = max(0.0, min(1.0, self.propaganda + directives["politics:propaganda_delta"]))
        if "politics:commission" in directives:
            self.corruption = max(0.0, self.corruption - 0.1 * directives["politics:commission"])
