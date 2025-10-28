"""Automation layer modeling AI assistants executing policy queues."""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Mapping, MutableMapping


AutomationContext = MutableMapping[str, float]


@dataclass
class AutomationRule:
    """If-then rule executed by an autonomous agent."""

    description: str
    condition: Callable[[Mapping[str, float]], bool]
    action: Callable[[AutomationContext], None]
    weight: float = 1.0

    def evaluate(self, context: AutomationContext, reliability: float) -> bool:
        """Evaluate the rule and execute the action if the condition passes."""

        if random.random() > reliability:
            return False
        if self.condition(context):
            self.action(context)
            return True
        return False


@dataclass
class AutomationAgent:
    """An autonomous official that manages a subsystem."""

    name: str
    reliability: float
    rules: List[AutomationRule] = field(default_factory=list)

    def tick(self, context: AutomationContext) -> List[str]:
        log: List[str] = []
        for rule in self.rules:
            if rule.evaluate(context, self.reliability):
                log.append(rule.description)
        if log:
            context.setdefault("automation_log", 0.0)
            context["last_agent"] = float(hash(self.name) % 10_000)
        return log


@dataclass
class ProcessAutomation(AutomationAgent):
    """Automation tuned for a specific governance process."""

    process: str = "general"
    cadence: int = 1
    cooldown: int = 0
    backlog: List[str] = field(default_factory=list)

    def tick(self, context: AutomationContext) -> List[str]:
        if self.cooldown > 0:
            self.cooldown -= 1
            return []
        executed = super().tick(context)
        if executed:
            self.backlog.extend(executed[-8:])
            context.setdefault(f"automation:{self.process}", 0.0)
            self.cooldown = self.cadence
        return executed


@dataclass
class AutomationDirector:
    """Coordinates domain automation agents and aggregates their directives."""

    agents: Dict[str, List[ProcessAutomation]]

    def tick(self, context: AutomationContext) -> Dict[str, List[str]]:
        reports: Dict[str, List[str]] = {}
        for process, agents in self.agents.items():
            process_reports: List[str] = []
            for agent in agents:
                process_reports.extend(agent.tick(context))
            if process_reports:
                reports[process] = process_reports
        return reports


def _make_rule(description: str, condition: Callable[[Mapping[str, float]], bool], action: Callable[[AutomationContext], None], weight: float = 1.0) -> AutomationRule:
    return AutomationRule(description=description, condition=condition, action=action, weight=weight)


def economic_rulebook() -> List[AutomationRule]:
    rules: List[AutomationRule] = []

    def boost_research(context: Mapping[str, float]) -> bool:
        return context.get("economy:gdp", 0.0) > 1_500 and context.get("economy:innovation", 0.0) < 0.6

    def boost_research_action(context: AutomationContext) -> None:
        context["economy:research_budget"] = context.get("economy:research_budget", 0.05) + 0.02

    rules.append(_make_rule("Fund research during boom", boost_research, boost_research_action))

    def austerity_condition(context: Mapping[str, float]) -> bool:
        return context.get("treasury", 0.0) < 200 and context.get("economy:debt", 0.0) > 800

    def austerity_action(context: AutomationContext) -> None:
        context["economy:tax_rate"] = context.get("economy:tax_rate", 0.15) + 0.01
        context["economy:subsidy_shift"] = -0.03

    rules.append(_make_rule("Trigger austerity", austerity_condition, austerity_action))

    def stabilize_prices_condition(context: Mapping[str, float]) -> bool:
        return context.get("economy:inflation", 0.0) > 0.08

    def stabilize_prices_action(context: AutomationContext) -> None:
        context["economy:interest_rate"] = context.get("economy:interest_rate", 0.03) + 0.01
        context["economy:price_controls"] = 0.05

    rules.append(_make_rule("Stabilize prices", stabilize_prices_condition, stabilize_prices_action))

    return rules


def political_rulebook() -> List[AutomationRule]:
    rules: List[AutomationRule] = []

    def expand_liberties_condition(context: Mapping[str, float]) -> bool:
        return context.get("politics:approval", 0.0) > 0.65 and context.get("unrest", 0.0) < 0.3

    def expand_liberties_action(context: AutomationContext) -> None:
        context["politics:liberties_delta"] = context.get("politics:liberties_delta", 0.0) + 0.05

    rules.append(_make_rule("Expand civil liberties", expand_liberties_condition, expand_liberties_action))

    def propaganda_condition(context: Mapping[str, float]) -> bool:
        return context.get("unrest", 0.0) > 0.55

    def propaganda_action(context: AutomationContext) -> None:
        context["politics:propaganda_delta"] = context.get("politics:propaganda_delta", 0.0) + 0.1

    rules.append(_make_rule("Escalate propaganda", propaganda_condition, propaganda_action))

    def anti_corruption_condition(context: Mapping[str, float]) -> bool:
        return context.get("politics:corruption", 0.0) > 0.45

    def anti_corruption_action(context: AutomationContext) -> None:
        context["politics:commission"] = 1.0

    rules.append(_make_rule("Launch anti-corruption drive", anti_corruption_condition, anti_corruption_action))

    return rules


def population_rulebook() -> List[AutomationRule]:
    rules: List[AutomationRule] = []

    def healthcare_condition(context: Mapping[str, float]) -> bool:
        return context.get("population:health", 0.0) < 0.55

    def healthcare_action(context: AutomationContext) -> None:
        context["population:healthcare_spend"] = context.get("population:healthcare_spend", 0.04) + 0.02

    rules.append(_make_rule("Increase healthcare spending", healthcare_condition, healthcare_action))

    def festival_condition(context: Mapping[str, float]) -> bool:
        return context.get("population:happiness", 0.0) < 0.45 and context.get("treasury", 0.0) > 300

    def festival_action(context: AutomationContext) -> None:
        context["population:festival_budget"] = context.get("population:festival_budget", 0.0) + 0.02

    rules.append(_make_rule("Sponsor festivals", festival_condition, festival_action))

    def migration_condition(context: Mapping[str, float]) -> bool:
        return context.get("population:net_migration", 0.0) < -0.02

    def migration_action(context: AutomationContext) -> None:
        context["population:immigration_incentives"] = 0.03

    rules.append(_make_rule("Offer immigration incentives", migration_condition, migration_action))

    return rules


def military_rulebook() -> List[AutomationRule]:
    rules: List[AutomationRule] = []

    def resupply_condition(context: Mapping[str, float]) -> bool:
        return context.get("military:logistics", 0.0) < 0.5

    def resupply_action(context: AutomationContext) -> None:
        context["military:logistics_boost"] = context.get("military:logistics_boost", 0.0) + 0.1

    rules.append(_make_rule("Boost logistics", resupply_condition, resupply_action))

    def conscription_condition(context: Mapping[str, float]) -> bool:
        return context.get("military:army_strength", 0.0) < 70

    def conscription_action(context: AutomationContext) -> None:
        context["military:conscription_quota"] = context.get("military:conscription_quota", 0.0) + 2.0

    rules.append(_make_rule("Raise conscription", conscription_condition, conscription_action))

    def naval_focus_condition(context: Mapping[str, float]) -> bool:
        return context.get("military:navy_morale", 0.0) < 0.4 and context.get("world:coast_access", 0.0) > 0.2

    def naval_focus_action(context: AutomationContext) -> None:
        context["military:naval_investment"] = context.get("military:naval_investment", 0.0) + 0.05

    rules.append(_make_rule("Invest in navy", naval_focus_condition, naval_focus_action))

    return rules


def infrastructure_rulebook() -> List[AutomationRule]:
    rules: List[AutomationRule] = []

    def housing_push_condition(context: Mapping[str, float]) -> bool:
        return context.get("infrastructure:housing", 0.0) < 0.5

    def housing_push_action(context: AutomationContext) -> None:
        context["infrastructure:housing_budget"] = context.get("infrastructure:housing_budget", 0.03) + 0.02

    rules.append(_make_rule("Expand housing", housing_push_condition, housing_push_action))

    def clean_energy_condition(context: Mapping[str, float]) -> bool:
        return context.get("infrastructure:pollution", 0.0) > 0.6

    def clean_energy_action(context: AutomationContext) -> None:
        context["infrastructure:clean_energy"] = context.get("infrastructure:clean_energy", 0.0) + 0.04

    rules.append(_make_rule("Invest in clean energy", clean_energy_condition, clean_energy_action))

    def transit_condition(context: Mapping[str, float]) -> bool:
        return context.get("infrastructure:transit", 0.0) < 0.45 and context.get("population:urbanization", 0.0) > 0.55

    def transit_action(context: AutomationContext) -> None:
        context["infrastructure:transit_budget"] = context.get("infrastructure:transit_budget", 0.02) + 0.02

    rules.append(_make_rule("Improve transit", transit_condition, transit_action))

    return rules


def default_director(reliability: float) -> AutomationDirector:
    """Construct a director with automation for every major process."""

    agents = {
        "economy": [ProcessAutomation(name="Treasury Board", reliability=reliability, rules=economic_rulebook(), process="economy", cadence=2)],
        "politics": [ProcessAutomation(name="Cabinet Secretariat", reliability=reliability * 0.95, rules=political_rulebook(), process="politics", cadence=3)],
        "population": [ProcessAutomation(name="Social Welfare Directorate", reliability=reliability * 0.9, rules=population_rulebook(), process="population", cadence=2)],
        "military": [ProcessAutomation(name="High Command", reliability=reliability * 0.85, rules=military_rulebook(), process="military", cadence=1)],
        "infrastructure": [ProcessAutomation(name="Urban Planning Bureau", reliability=reliability * 0.92, rules=infrastructure_rulebook(), process="infrastructure", cadence=4)],
    }
    return AutomationDirector(agents=agents)


def default_rulebook() -> List[AutomationRule]:
    """Kept for backward compatibility with older prototypes."""

    rules: List[AutomationRule] = []

    def tax_hike_condition(ctx: Mapping[str, float]) -> bool:
        return ctx.get("treasury", 0.0) < 100 and ctx.get("unrest", 0.0) < 0.4

    def tax_hike_action(ctx: AutomationContext) -> None:
        ctx["sales_tax"] = ctx.get("sales_tax", 0.05) + 0.01

    rules.append(_make_rule("Raise taxes if treasury low", tax_hike_condition, tax_hike_action))

    def calm_unrest_condition(ctx: Mapping[str, float]) -> bool:
        return ctx.get("unrest", 0.0) > 0.6

    def calm_unrest_action(ctx: AutomationContext) -> None:
        ctx["propaganda_budget"] = ctx.get("propaganda_budget", 0.1) + 0.05

    rules.append(_make_rule("Increase propaganda during unrest", calm_unrest_condition, calm_unrest_action))

    return rules
