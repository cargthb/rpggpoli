"""Population and demographic simulation."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Mapping


@dataclass
class PopulationCohort:
    """Represents a socio-economic cohort within a polity."""

    name: str
    size: int
    satisfaction: float
    radicalization: float
    wealth: float

    def tick(self, modifiers: Dict[str, float]) -> Dict[str, float]:
        """Advance the cohort by one simulation day."""

        economic_pressure = modifiers.get("economic_pressure", 0.0)
        liberties = modifiers.get("civil_liberties", 0.5)
        propaganda = modifiers.get("propaganda", 0.0)
        welfare = modifiers.get("welfare", 0.0)
        health_delta = modifiers.get("healthcare", 0.0)
        self.satisfaction = max(
            0.0,
            min(
                1.0,
                self.satisfaction
                + 0.01 * (liberties - economic_pressure)
                + 0.02 * propaganda
                + 0.015 * welfare,
            ),
        )
        self.radicalization = max(
            0.0,
            min(
                1.0,
                self.radicalization
                + 0.01 * (economic_pressure - liberties)
                - 0.02 * propaganda
                + 0.001 * (0.5 - self.satisfaction)
                - 0.01 * welfare,
            ),
        )
        self.wealth = max(0.0, self.wealth * (1 + modifiers.get("economic_growth", 0.0)))
        health_contribution = max(0.0, min(1.0, modifiers.get("health", 0.5) + health_delta))
        return {"satisfaction": self.satisfaction, "radicalization": self.radicalization, "health": health_contribution}


@dataclass
class HealthProfile:
    """Aggregated health statistics for the population."""

    life_expectancy: float = 68.0
    disease_prevalence: float = 0.2
    healthcare_capacity: float = 0.6

    def tick(self, healthcare_spending: float, unrest: float) -> Dict[str, float]:
        self.healthcare_capacity = max(0.1, min(1.2, self.healthcare_capacity + healthcare_spending * 0.1 - unrest * 0.02))
        self.disease_prevalence = max(0.0, min(0.9, self.disease_prevalence - healthcare_spending * 0.05 + unrest * 0.01))
        self.life_expectancy = max(40.0, min(95.0, self.life_expectancy + healthcare_spending * 1.5 - self.disease_prevalence))
        health_index = max(0.3, min(1.0, self.healthcare_capacity - self.disease_prevalence))
        return {"health_index": health_index, "life_expectancy": self.life_expectancy}


@dataclass
class MigrationRoute:
    """Tracks migration flows influenced by policy."""

    name: str
    inflow: float
    outflow: float
    security: float

    def tick(self, incentives: float, unrest: float) -> float:
        shift = incentives * 0.05 - unrest * 0.03
        self.inflow = max(0.0, self.inflow + shift)
        self.outflow = max(0.0, self.outflow - shift * 0.5)
        self.security = max(0.0, min(1.0, self.security + incentives * 0.01 - unrest * 0.01))
        return self.inflow - self.outflow


@dataclass
class Demographics:
    """Container for demographic groups and aggregate metrics."""

    cohorts: List[PopulationCohort] = field(default_factory=list)
    health: HealthProfile = field(default_factory=HealthProfile)
    migration_routes: List[MigrationRoute] = field(default_factory=list)
    urbanization: float = 0.55
    population: int = 0

    def happiness_index(self) -> float:
        if not self.cohorts:
            return 0.0
        total_population = sum(c.size for c in self.cohorts)
        weighted = sum(c.size * c.satisfaction for c in self.cohorts)
        return weighted / max(1, total_population)

    def unrest_level(self) -> float:
        if not self.cohorts:
            return 0.0
        total_population = sum(c.size for c in self.cohorts)
        weighted = sum(c.size * c.radicalization for c in self.cohorts)
        return weighted / max(1, total_population)

    def tick(self, modifiers: Dict[str, float]) -> Dict[str, float]:
        cohort_reports = [cohort.tick(modifiers) for cohort in self.cohorts]
        happiness = self.happiness_index()
        unrest = self.unrest_level()
        cohort_health = 0.0
        total_population = sum(c.size for c in self.cohorts) or 1
        for cohort, report in zip(self.cohorts, cohort_reports):
            cohort_health += cohort.size * report.get("health", 0.5)
        cohort_health /= total_population
        healthcare_spend = modifiers.get("population:healthcare_spend", 0.03)
        health_report = self.health.tick(healthcare_spend, unrest)
        incentives = modifiers.get("population:immigration_incentives", 0.0)
        net_migration = sum(route.tick(incentives, unrest) for route in self.migration_routes)
        birth_rate = modifiers.get("birth_rate", 0.012)
        death_rate = modifiers.get("death_rate", 0.009 + self.health.disease_prevalence * 0.01)
        population_growth = int(self.population * (birth_rate - death_rate + net_migration * 0.001))
        self.population = max(1, self.population + population_growth)
        self.urbanization = max(0.2, min(0.95, self.urbanization + modifiers.get("urbanization_shift", 0.0)))
        return {
            "happiness": happiness,
            "unrest": unrest,
            "population": float(self.population),
            "health": (health_report["health_index"] + cohort_health) / 2,
            "life_expectancy": health_report["life_expectancy"],
            "net_migration": net_migration * 0.01,
            "urbanization": self.urbanization,
        }

    @classmethod
    def baseline(cls, population: int) -> "Demographics":
        """Create a default distribution of cohorts."""

        middle = int(population * 0.6)
        workers = int(population * 0.3)
        elites = population - middle - workers
        routes = [
            MigrationRoute("Northern Corridor", inflow=2.0, outflow=1.5, security=0.6),
            MigrationRoute("Coastal Ferries", inflow=1.0, outflow=1.2, security=0.5),
        ]
        return cls(
            cohorts=[
                PopulationCohort("Middle Class", middle, 0.6, 0.2, 1.0),
                PopulationCohort("Workers", workers, 0.5, 0.3, 0.6),
                PopulationCohort("Elites", elites, 0.7, 0.1, 2.5),
            ],
            migration_routes=routes,
            population=population,
        )

    def apply_directives(self, directives: Mapping[str, float]) -> None:
        if "population:festival_budget" in directives:
            for cohort in self.cohorts:
                cohort.satisfaction = min(1.0, cohort.satisfaction + directives["population:festival_budget"])
        if "population:healthcare_spend" in directives:
            boost = directives["population:healthcare_spend"]
            self.health.healthcare_capacity = min(1.5, self.health.healthcare_capacity + boost)
        if "population:immigration_incentives" in directives:
            for route in self.migration_routes:
                route.security = min(1.0, route.security + directives["population:immigration_incentives"])
