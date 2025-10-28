"""Economic simulation primitives."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Mapping


RESOURCE_TYPES = [
    "food",
    "timber",
    "ore",
    "stone",
    "oil",
    "rare_earths",
    "textiles",
    "electronics",
]


@dataclass
class ResourceStockpile:
    """Represents holdings of a resource."""

    kind: str
    quantity: float = 0.0

    def adjust(self, delta: float) -> None:
        self.quantity = max(0.0, self.quantity + delta)


@dataclass
class EconomicIndicator:
    """Tracks economic metrics for dashboards."""

    gdp: float
    inflation: float
    unemployment: float
    debt: float
    innovation: float = 0.3

    def tick(self, productivity: float, scarcity: float, interest_rate: float, tax_rate: float) -> None:
        growth_modifier = productivity - scarcity - interest_rate * 0.5
        self.gdp = max(0.0, self.gdp * (1 + 0.01 * growth_modifier))
        self.inflation = max(0.0, min(0.25, self.inflation + 0.004 * (scarcity - 0.4)))
        self.unemployment = max(0.01, min(0.4, self.unemployment + 0.002 * (scarcity - productivity) + tax_rate * 0.001))
        self.debt = max(0.0, self.debt * (1 + 0.003 - productivity * 0.0015 + interest_rate * 0.002))
        self.innovation = max(0.0, min(1.0, self.innovation + 0.01 * (productivity - interest_rate)))


@dataclass
class TradeRoute:
    """Simplified trade route representation."""

    name: str
    throughput: float
    tariff_rate: float
    smuggling_risk: float
    digital: bool = False

    def tick(self, governance: float, infrastructure_bonus: float) -> float:
        effective_tariff = self.tariff_rate * (1 - governance)
        leak = self.throughput * self.smuggling_risk * (1 - governance)
        bonus = 0.07 if self.digital else 0.05
        self.throughput = max(0.0, self.throughput + governance * bonus + infrastructure_bonus - leak)
        self.tariff_rate = max(0.0, min(0.5, effective_tariff))
        return self.throughput


@dataclass
class ProductionSector:
    """Describes an industrial sector with its own productivity cycle."""

    name: str
    efficiency: float
    employment: float
    automation_level: float
    stock_usage: Dict[str, float]

    def tick(self, economy: "Economy", policy_modifiers: Mapping[str, float]) -> Dict[str, float]:
        demand = policy_modifiers.get("demand", 1.0)
        innovation = economy.indicators.innovation
        automation_push = policy_modifiers.get("economy:automation", 0.0)
        self.automation_level = max(0.0, min(1.0, self.automation_level + automation_push))
        effective_efficiency = self.efficiency + innovation * 0.1 + self.automation_level * 0.05
        output = effective_efficiency * demand * self.employment
        for resource, usage in self.stock_usage.items():
            economy.stockpiles[resource].adjust(-usage * demand)
        spillover = {
            "output": output,
            "employment": self.employment,
            "automation": self.automation_level,
        }
        self.efficiency = max(0.2, min(2.5, self.efficiency + 0.02 * (innovation - 0.4)))
        self.employment = max(0.1, min(1.5, self.employment + policy_modifiers.get("employment_shift", 0.0)))
        return spillover


@dataclass
class InfrastructureProject:
    """Long-running project that modulates economic behaviour."""

    name: str
    progress: float = 0.0
    investment: float = 0.05
    payoff: float = 0.1

    def tick(self, budget: float) -> float:
        investment_power = budget * self.investment
        self.progress = max(0.0, min(1.0, self.progress + investment_power))
        if self.progress >= 1.0:
            self.progress = 0.2
            return self.payoff
        return 0.0


@dataclass
class Economy:
    """Aggregate state of a polity's economy."""

    stockpiles: Dict[str, ResourceStockpile] = field(default_factory=dict)
    indicators: EconomicIndicator = field(
        default_factory=lambda: EconomicIndicator(gdp=1_000.0, inflation=0.03, unemployment=0.08, debt=500.0)
    )
    trade_routes: List[TradeRoute] = field(default_factory=list)
    sectors: List[ProductionSector] = field(default_factory=list)
    projects: List[InfrastructureProject] = field(default_factory=list)
    tax_rate: float = 0.15
    interest_rate: float = 0.03
    subsidies: float = 0.05
    research_budget: float = 0.04

    def __post_init__(self) -> None:
        for kind in RESOURCE_TYPES:
            self.stockpiles.setdefault(kind, ResourceStockpile(kind, quantity=100.0))
        if not self.trade_routes:
            self.trade_routes.extend(
                [
                    TradeRoute("Silk Meridian", throughput=120.0, tariff_rate=0.08, smuggling_risk=0.1),
                    TradeRoute("Ocean Belt", throughput=80.0, tariff_rate=0.1, smuggling_risk=0.12),
                    TradeRoute("Quantum Exchange", throughput=60.0, tariff_rate=0.05, smuggling_risk=0.05, digital=True),
                ]
            )
        if not self.sectors:
            self.sectors.extend(
                [
                    ProductionSector("Agriculture", efficiency=1.0, employment=0.8, automation_level=0.2, stock_usage={"food": 1.0}),
                    ProductionSector(
                        "Manufacturing", efficiency=1.1, employment=0.6, automation_level=0.35, stock_usage={"ore": 0.7, "rare_earths": 0.3}
                    ),
                    ProductionSector(
                        "Services", efficiency=1.3, employment=0.9, automation_level=0.4, stock_usage={"electronics": 0.2}
                    ),
                ]
            )
        if not self.projects:
            self.projects.append(InfrastructureProject("Mega Rail"))

    def tick(self, policy_modifiers: Dict[str, float]) -> Dict[str, float]:
        productivity = policy_modifiers.get("productivity", 1.0) + self.research_budget * 0.4
        scarcity = policy_modifiers.get("scarcity", 1.0) - self.subsidies * 0.5
        governance = policy_modifiers.get("governance", 0.5)
        infrastructure_bonus = policy_modifiers.get("infrastructure_bonus", 0.0)
        route_throughput: List[float] = []
        for route in self.trade_routes:
            route_throughput.append(route.tick(governance, infrastructure_bonus))
        sector_outputs = [sector.tick(self, policy_modifiers) for sector in self.sectors]
        project_bonus = sum(project.tick(self.subsidies + self.research_budget) for project in self.projects)
        productivity += sum(out["output"] for out in sector_outputs) * 0.001 + project_bonus
        scarcity = max(0.2, scarcity + self._consume_inputs(policy_modifiers))
        self.indicators.tick(productivity, scarcity, self.interest_rate, self.tax_rate)
        summary = {
            "gdp": self.indicators.gdp,
            "inflation": self.indicators.inflation,
            "unemployment": self.indicators.unemployment,
            "debt": self.indicators.debt,
            "innovation": self.indicators.innovation,
            "tax_rate": self.tax_rate,
            "interest_rate": self.interest_rate,
            "trade_throughput": sum(route_throughput),
            "stockpile_value": self.total_stockpile_value(),
        }
        return summary

    def _consume_inputs(self, policy_modifiers: Mapping[str, float]) -> float:
        demand_multiplier = policy_modifiers.get("demand", 1.0)
        scarcity_pressure = 0.0
        for stockpile in self.stockpiles.values():
            usage = 5.0 * demand_multiplier
            stockpile.adjust(-usage)
            if stockpile.quantity < 20:
                scarcity_pressure += 0.05
        return scarcity_pressure

    def total_stockpile_value(self) -> float:
        return sum(stockpile.quantity for stockpile in self.stockpiles.values())

    def apply_directives(self, directives: Mapping[str, float]) -> None:
        if "economy:tax_rate" in directives:
            self.tax_rate = max(0.05, min(0.45, self.tax_rate + directives["economy:tax_rate"] - self.tax_rate))
        if "economy:interest_rate" in directives:
            self.interest_rate = max(0.0, min(0.2, self.interest_rate + directives["economy:interest_rate"]))
        if "economy:subsidy_shift" in directives:
            self.subsidies = max(0.0, min(0.2, self.subsidies + directives["economy:subsidy_shift"]))
        if "economy:research_budget" in directives:
            self.research_budget = max(0.0, min(0.2, self.research_budget + directives["economy:research_budget"]))
        if "economy:price_controls" in directives:
            self.indicators.inflation = max(0.0, self.indicators.inflation - directives["economy:price_controls"])

