"""Representation of playable and AI-controlled polities."""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Dict, List, Mapping

from .economy import Economy
from .military import ForceGroup, MilitaryState
from .politics import CabinetPortfolio, ElectionSystem, Faction, GovernmentBody, Law, PoliticalState
from .population import Demographics


IDEOLOGIES = [
    "Technocracy",
    "Merchant Republic",
    "Nomadic Confederacy",
    "Theocratic Order",
    "Eco-Syndicate",
    "Cyberstate",
    "Feudal Realm",
]


@dataclass
class Leader:
    """Represents a leader with traits influencing governance."""

    name: str
    charisma: float
    resolve: float
    stress: float = 0.2
    relationships: Dict[str, float] = field(default_factory=dict)

    def tick(self, unrest: float) -> Dict[str, float]:
        stress_delta = unrest * 0.05 - self.resolve * 0.02
        self.stress = max(0.0, min(1.0, self.stress + stress_delta))
        charisma_bonus = max(0.0, self.charisma - self.stress)
        legitimacy = 0.5 + charisma_bonus * 0.1
        self.relationships = {k: max(0.0, min(1.0, v + random.uniform(-0.02, 0.02))) for k, v in self.relationships.items()}
        return {"legitimacy": legitimacy, "stress": self.stress}


@dataclass
class InfrastructureState:
    """Tracks urban systems and public works."""

    housing_quality: float = 0.55
    transit_quality: float = 0.5
    sanitation: float = 0.52
    power_reliability: float = 0.58
    pollution: float = 0.4
    rewilding: float = 0.05
    housing_budget: float = 0.03
    transit_budget: float = 0.02
    clean_energy_budget: float = 0.02
    maintenance_budget: float = 0.03

    def tick(self, economy_report: Mapping[str, float], population_report: Mapping[str, float]) -> Dict[str, float]:
        demand_pressure = population_report.get("population", 1.0) / 1_000_000
        growth = economy_report.get("gdp", 1_000.0) / 10_000
        self.housing_quality = max(
            0.2,
            min(1.0, self.housing_quality + self.housing_budget * 0.2 - demand_pressure * 0.01 + growth * 0.02),
        )
        self.transit_quality = max(
            0.1,
            min(1.0, self.transit_quality + self.transit_budget * 0.25 - demand_pressure * 0.015 + growth * 0.01),
        )
        self.sanitation = max(
            0.2,
            min(1.0, self.sanitation + self.maintenance_budget * 0.2 - demand_pressure * 0.012),
        )
        self.power_reliability = max(
            0.2,
            min(1.0, self.power_reliability + self.clean_energy_budget * 0.3 - demand_pressure * 0.01),
        )
        self.pollution = max(
            0.0,
            min(1.0, self.pollution + demand_pressure * 0.02 - self.clean_energy_budget * 0.05 - self.rewilding * 0.05),
        )
        infrastructure_bonus = (self.power_reliability + self.transit_quality + self.housing_quality) / 3 - 0.5
        rewilding = self.rewilding * 0.1
        demand = 1.0 + demand_pressure * 0.05
        return {
            "infrastructure_bonus": infrastructure_bonus,
            "rewilding": rewilding,
            "demand": demand,
            "pollution": self.pollution,
            "housing": self.housing_quality,
            "transit": self.transit_quality,
            "sanitation": self.sanitation,
        }

    def apply_directives(self, directives: Mapping[str, float]) -> None:
        if "infrastructure:housing_budget" in directives:
            self.housing_budget = max(0.0, min(0.1, self.housing_budget + directives["infrastructure:housing_budget"]))
        if "infrastructure:transit_budget" in directives:
            self.transit_budget = max(0.0, min(0.1, self.transit_budget + directives["infrastructure:transit_budget"]))
        if "infrastructure:clean_energy" in directives:
            self.clean_energy_budget = max(0.0, min(0.1, self.clean_energy_budget + directives["infrastructure:clean_energy"]))


@dataclass
class Polity:
    """All systems bundled for a sovereign entity."""

    name: str
    ideology: str
    demographics: Demographics
    economy: Economy
    politics: PoliticalState
    military: MilitaryState
    leader: Leader
    infrastructure: InfrastructureState = field(default_factory=InfrastructureState)
    treasury: float = 500.0
    unrest: float = 0.2
    prestige: float = 0.3
    history: List[str] = field(default_factory=list)
    pending_directives: Dict[str, float] = field(default_factory=dict)

    def tick(self, difficulty_factor: float, world_report: Mapping[str, float]) -> Dict[str, float]:
        context: Dict[str, float] = {"treasury": self.treasury, "unrest": self.unrest}
        leader_mods = self.leader.tick(self.unrest)
        demographic_inputs = {
            "economic_pressure": max(0.0, 1 - self.economy.indicators.gdp / 1500),
            "civil_liberties": self.politics.liberties,
            "propaganda": self.politics.propaganda,
            "economic_growth": max(-0.05, min(0.05, self.economy.indicators.gdp / 2000 - 0.4)),
            "health": self.infrastructure.sanitation,
            "welfare": self.infrastructure.housing_budget,
        }
        population_report = self.demographics.tick(demographic_inputs)
        self.unrest = max(0.0, min(1.0, population_report["unrest"]))
        political_inputs = {
            "happiness": population_report["happiness"],
            "legitimacy": leader_mods.get("legitimacy", 0.5),
        }
        policy_mods = self.politics.tick(political_inputs, self.unrest)
        infra_report = self.infrastructure.tick(dict(vars(self.economy.indicators)), population_report)
        policy_mods.update(
            {
                "productivity": 1.0 - self.unrest * 0.3 + infra_report["infrastructure_bonus"],
                "scarcity": 1.0 - infra_report["infrastructure_bonus"],
                "demand": infra_report["demand"],
                "governance": policy_mods.get("stability", 0.5),
                "infrastructure_bonus": infra_report["infrastructure_bonus"],
                "population:healthcare_spend": self.infrastructure.clean_energy_budget * 0.5 + self.infrastructure.sanitation * 0.1,
                "population:immigration_incentives": policy_mods.get("civil_liberties", 0.5) * 0.02,
            }
        )
        coast_access = world_report.get("coast_access", 0.5)
        policy_mods["scarcity"] *= max(0.5, 1.2 - coast_access)
        policy_mods["productivity"] += world_report.get("biodiversity", 0.6) * 0.05
        economy_report = self.economy.tick(dict(policy_mods))
        directives = self.pending_directives
        self.pending_directives = {}
        military_report = self.military.tick(difficulty_factor, directives)
        self.treasury = max(
            0.0,
            self.treasury
            + economy_report["gdp"] * self.economy.tax_rate * 0.02
            - self.infrastructure.maintenance_budget * 120
            - self.military.reserves.manpower * 0.05,
        )
        self.prestige = max(0.0, min(1.0, self.prestige + 0.01 * (military_report["army"]["morale"] - 0.5)))
        context.update(
            {
                "treasury": self.treasury,
                "prestige": self.prestige,
                "economy:gdp": economy_report["gdp"],
                "economy:inflation": economy_report["inflation"],
                "economy:unemployment": economy_report["unemployment"],
                "economy:debt": economy_report["debt"],
                "economy:innovation": economy_report["innovation"],
                "economy:tax_rate": economy_report["tax_rate"],
                "economy:interest_rate": economy_report["interest_rate"],
                "economy:trade": economy_report["trade_throughput"],
                "politics:approval": policy_mods.get("approval", 0.5),
                "politics:corruption": policy_mods.get("corruption", 0.3),
                "politics:stability": policy_mods.get("stability", 0.5),
                "population:happiness": population_report["happiness"],
                "population:net_migration": population_report["net_migration"],
                "population:urbanization": population_report["urbanization"],
                "population:health": population_report["health"],
                "military:logistics": military_report.get("logistics", 0.5),
                "military:army_strength": military_report["army"]["strength"],
                "military:navy_morale": military_report["navy"]["morale"],
                "military:naval_focus": military_report.get("naval_focus", 0.0),
                "intel": military_report.get("intel", 0.0),
                "infrastructure:housing": infra_report["housing"],
                "infrastructure:transit": infra_report["transit"],
                "infrastructure:pollution": infra_report["pollution"],
                "infrastructure:rewilding": infra_report["rewilding"],
                "world:coast_access": world_report.get("coast_access", 0.0),
                "world:temperature": world_report.get("temperature_trend", 0.0),
                "world:sea_level": world_report.get("sea_level", 0.0),
            }
        )
        self.history.append(
            f"Tick summary: unrest={self.unrest:.2f}, treasury={self.treasury:.1f}, prestige={self.prestige:.2f}"
        )
        return context

    def apply_automation(self, directives: Mapping[str, float]) -> None:
        self.economy.apply_directives(directives)
        self.politics.apply_directives(directives)
        self.demographics.apply_directives(directives)
        self.infrastructure.apply_directives(directives)
        self.military.apply_directives(directives)
        for key, value in directives.items():
            if key.startswith("military:"):
                self.pending_directives[key] = value
        if "treasury" in directives:
            self.treasury = max(0.0, self.treasury + directives["treasury"])
        if "unrest" in directives:
            self.unrest = max(0.0, min(1.0, self.unrest + directives["unrest"]))

    @classmethod
    def generate(cls, name: str, seed: int | None = None) -> "Polity":
        rng = random.Random(seed)
        ideology = rng.choice(IDEOLOGIES)
        demographics = Demographics.baseline(rng.randint(500_000, 5_000_000))
        economy = Economy()
        factions = [
            ("Progressive League", rng.uniform(0.4, 0.8)),
            ("Traditional Bloc", rng.uniform(0.3, 0.7)),
            ("Mercantile Coalition", rng.uniform(0.2, 0.6)),
        ]
        politics = PoliticalState(
            government=GovernmentBody(
                name="National Assembly",
                approval=0.55,
                laws=[Law("Land Reform", support=rng.uniform(0.4, 0.7))],
            ),
            election_system=ElectionSystem(term_length=4),
        )
        agendas = ["Reform", "Tradition", "Commerce", "Security", "Justice"]
        politics.factions = [
            Faction(name=name_faction, influence=influence, cohesion=rng.uniform(0.4, 0.8), agenda=rng.choice(agendas))
            for name_faction, influence in factions
        ]
        politics.cabinet = [
            CabinetPortfolio("Interior", rng.uniform(0.4, 0.8), rng.uniform(0.4, 0.8)),
            CabinetPortfolio("Economy", rng.uniform(0.5, 0.9), rng.uniform(0.3, 0.7)),
        ]
        politics.liberties = rng.uniform(0.45, 0.7)
        politics.propaganda = rng.uniform(0.15, 0.35)
        politics.corruption = rng.uniform(0.2, 0.45)
        military = MilitaryState(
            army=ForceGroup("Grand Army", strength=100.0, experience=0.3, supply=0.6, morale=0.6),
            navy=ForceGroup("Blue Fleet", strength=60.0, experience=0.25, supply=0.5, morale=0.55),
            airforce=ForceGroup("Sky Guard", strength=40.0, experience=0.2, supply=0.5, morale=0.5),
        )
        leader = Leader(
            name=f"Leader {rng.randint(1, 999)}",
            charisma=rng.uniform(0.3, 0.8),
            resolve=rng.uniform(0.3, 0.9),
        )
        leader.relationships = {faction.name: rng.uniform(0.3, 0.7) for faction in politics.factions}
        infrastructure = InfrastructureState(
            housing_budget=rng.uniform(0.02, 0.05),
            transit_budget=rng.uniform(0.015, 0.04),
            clean_energy_budget=rng.uniform(0.015, 0.04),
            maintenance_budget=rng.uniform(0.02, 0.05),
            housing_quality=rng.uniform(0.45, 0.65),
            transit_quality=rng.uniform(0.4, 0.6),
            sanitation=rng.uniform(0.45, 0.6),
            power_reliability=rng.uniform(0.5, 0.7),
            pollution=rng.uniform(0.3, 0.5),
            rewilding=rng.uniform(0.03, 0.08),
        )
        return cls(
            name=name,
            ideology=ideology,
            demographics=demographics,
            economy=economy,
            politics=politics,
            military=military,
            leader=leader,
            infrastructure=infrastructure,
        )
