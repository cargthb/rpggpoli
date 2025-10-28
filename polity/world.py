"""World generation and terrain simulation systems."""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Iterable, List, Sequence


class Biome(Enum):
    """Simple biome taxonomy for the prototype."""

    OCEAN = "ocean"
    PLAINS = "plains"
    FOREST = "forest"
    DESERT = "desert"
    TUNDRA = "tundra"
    MOUNTAIN = "mountain"
    SWAMP = "swamp"
    JUNGLE = "jungle"


@dataclass
class Tile:
    """Represents a map tile and its derived properties."""

    x: int
    y: int
    biome: Biome
    fertility: float
    elevation: float
    has_river: bool = False
    has_coast: bool = False
    pollution: float = 0.0

    def climate_score(self) -> float:
        """Estimate agricultural viability."""

        base = self.fertility - abs(self.elevation - 0.5)
        if self.biome in {Biome.DESERT, Biome.TUNDRA}:
            base *= 0.5
        if self.has_river:
            base += 0.25
        if self.pollution > 0.6:
            base *= 0.8
        return max(0.0, min(1.0, base))


@dataclass
class ClimateState:
    """Tracks evolving climate conditions across the world."""

    temperature_trend: float = 0.0
    sea_level: float = 0.0
    pollution_index: float = 0.3
    biodiversity: float = 0.7

    def tick(self, industrial_output: float, rewilding: float) -> dict[str, float]:
        self.temperature_trend += industrial_output * 0.0002 - rewilding * 0.0005
        self.sea_level = max(0.0, self.sea_level + self.temperature_trend * 0.02)
        self.pollution_index = max(0.0, min(1.0, self.pollution_index + industrial_output * 0.0005 - rewilding * 0.001))
        self.biodiversity = max(0.1, min(1.0, self.biodiversity - self.pollution_index * 0.02 + rewilding * 0.01))
        return {
            "temperature_trend": self.temperature_trend,
            "sea_level": self.sea_level,
            "pollution_index": self.pollution_index,
            "biodiversity": self.biodiversity,
        }


@dataclass
class DisasterTracker:
    """Keeps records of recent disasters to influence policy."""

    drought_risk: float = 0.2
    flood_risk: float = 0.2
    seismic_activity: float = 0.1
    last_event: str | None = None

    def tick(self, climate: ClimateState, difficulty: float) -> dict[str, float]:
        risk_multiplier = 0.8 + difficulty * 0.4
        self.drought_risk = max(0.0, min(1.0, self.drought_risk + climate.temperature_trend * 0.01 * risk_multiplier))
        self.flood_risk = max(0.0, min(1.0, self.flood_risk + climate.sea_level * 0.05))
        self.seismic_activity = max(0.0, min(1.0, self.seismic_activity + random.uniform(-0.02, 0.02)))
        roll = random.random()
        self.last_event = None
        if roll < self.drought_risk * 0.05:
            self.last_event = "Drought"
        elif roll < self.drought_risk * 0.05 + self.flood_risk * 0.05:
            self.last_event = "Flood"
        return {
            "drought_risk": self.drought_risk,
            "flood_risk": self.flood_risk,
            "seismic_activity": self.seismic_activity,
            "last_event": 1.0 if self.last_event else 0.0,
        }


@dataclass
class World:
    """Stores the procedurally generated world state."""

    width: int
    height: int
    tiles: List[Tile] = field(default_factory=list)
    climate: ClimateState = field(default_factory=ClimateState)
    disasters: DisasterTracker = field(default_factory=DisasterTracker)

    def neighbors(self, tile: Tile) -> Iterable[Tile]:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = tile.x + dx, tile.y + dy
            if 0 <= nx < self.width and 0 <= ny < self.height:
                yield self.tiles[ny * self.width + nx]

    def climatic_zones(self) -> Sequence[Tile]:
        """Return representative tiles for climate dashboards."""

        step = max(1, len(self.tiles) // 16)
        return self.tiles[::step]

    def tick(self, industrial_output: float, rewilding: float, difficulty: float) -> dict[str, float]:
        climate_report = self.climate.tick(industrial_output, rewilding)
        disaster_report = self.disasters.tick(self.climate, difficulty)
        for tile in self.tiles:
            tile.pollution = max(0.0, min(1.0, tile.pollution + climate_report["pollution_index"] * 0.01 - rewilding * 0.02))
        climate_report.update(disaster_report)
        climate_report["coast_access"] = self.coast_access_ratio()
        return climate_report

    def coast_access_ratio(self) -> float:
        coastal_tiles = sum(1 for tile in self.tiles if tile.has_coast and tile.biome != Biome.MOUNTAIN)
        return coastal_tiles / max(1, len(self.tiles))


def generate_world(width: int, height: int, seed: int | None = None) -> World:
    """Generate a coarse-grained world using deterministic randomness."""

    rng = random.Random(seed)
    tiles: List[Tile] = []
    for y in range(height):
        for x in range(width):
            latitude = y / max(1, height - 1)
            biome = _pick_biome(latitude, rng)
            fertility = rng.uniform(0.2, 0.9)
            elevation = rng.uniform(0.0, 1.0)
            has_river = rng.random() < 0.1
            has_coast = y in {0, height - 1} or x in {0, width - 1}
            tiles.append(
                Tile(
                    x=x,
                    y=y,
                    biome=biome,
                    fertility=fertility,
                    elevation=elevation,
                    has_river=has_river,
                    has_coast=has_coast,
                )
            )
    _seed_mountain_ranges(tiles, width, height, rng)
    return World(width=width, height=height, tiles=tiles)


def _pick_biome(latitude: float, rng: random.Random) -> Biome:
    if latitude < 0.1 or latitude > 0.9:
        weights = [0.1, 0.1, 0.1, 0.05, 0.5, 0.1, 0.05, 0.0]
    elif latitude < 0.3 or latitude > 0.7:
        weights = [0.1, 0.2, 0.3, 0.05, 0.1, 0.1, 0.1, 0.05]
    else:
        weights = [0.2, 0.25, 0.2, 0.1, 0.05, 0.05, 0.05, 0.1]
    choice = rng.uniform(0, sum(weights))
    cumulative = 0.0
    for biome, weight in zip(Biome, weights):
        cumulative += weight
        if choice <= cumulative:
            return biome
    return Biome.PLAINS


def _seed_mountain_ranges(tiles: List[Tile], width: int, height: int, rng: random.Random) -> None:
    """Introduce rough mountain ridges for chokepoints."""

    for _ in range(max(1, width * height // 200)):
        start = rng.choice(tiles)
        length = rng.randint(3, max(3, min(width, height) // 2))
        direction = rng.choice([(1, 0), (-1, 0), (0, 1), (0, -1)])
        current = start
        for _ in range(length):
            current.biome = Biome.MOUNTAIN
            current.elevation = min(1.0, current.elevation + 0.4)
            nx = current.x + direction[0]
            ny = current.y + direction[1]
            if not (0 <= nx < width and 0 <= ny < height):
                break
            current = tiles[ny * width + nx]
