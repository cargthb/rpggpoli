# POLITY by C.RELLA

This repository hosts a playable **prototype** of the POLITY concept: a systems-heavy political RPG-sim where states, economies, cultures, and militaries evolve in parallel. The implementation focuses on delivering a deterministic sandbox that demonstrates the interplay between core pillars (world, populations, politics, economy, warfare, automation, and events) while remaining approachable from the command line.

## Features

- **Procedural world generation** with tiles that capture biomes, fertility, elevation, rivers, and coasts.
- **Autonomous polities** with leaders, demographics, political institutions, economic indicators, militaries, and historical logs.
- **Layered economy** spanning resource stockpiles, multi-sector production chains, infrastructure megaprojects, and financial feedback loops.
- **Dynamic politics** featuring factions, cabinets, corruption, elections, propaganda, and civil liberties that feed back into demographic sentiment.
- **Military logistics** tracking morale, readiness, reserve mobilization, doctrine, logistics hubs, and intelligence networks across army, navy, and air forces.
- **Social simulation** covering health systems, migration corridors, urbanization pressure, cohort satisfaction, and radicalization trends.
- **Infrastructure management** that monitors housing, transit, sanitation, power reliability, pollution, and rewilding efforts.
- **Process automation** where specialized AI bureaus steward the economy, politics, population welfare, military posture, and infrastructure priorities with tunable rulebooks.
- **Living world layer** with evolving climate trends, sea-level changes, disaster risks, and biome-level pollution that react to industrial output and rewilding.
- **Narrative events** that apply contextual modifiers—both boons and crises—to keep the simulation reactive across economic, ecological, and military fronts.
- **Victory checks** for Survival and Economic Dominance, with the scaffolding to expand to additional conditions.

## Getting Started

The project is written in Python 3.11+. Install dependencies (the prototype is standard-library only) and run the command-line interface:

```bash
python -m polity.cli --turns 8 --difficulty Hard --seed 42
```

Add `--json` to output structured summaries for downstream tooling or analytics.

To execute a quick, in-code playthrough, call the helper function:

```python
from polity.game import quick_playthrough

for snapshot in quick_playthrough(turns=6, seed=7):
    print(snapshot)
```

## Project Structure

```
polity/
├── __init__.py
├── automation.py
├── cli.py
├── config.py
├── economy.py
├── events.py
├── game.py
├── military.py
├── polity.py
├── politics.py
├── population.py
└── world.py
```

Each module encapsulates a major pillar of the simulation, making it easier to expand systems independently (e.g., adding new resources, political laws, or military doctrines).

## Roadmap

This prototype establishes the foundation for future work:

- Expand the world generator with climate bands, hydrology, and infrastructure networks.
- Model diplomacy, treaties, and AI grand strategies across polities.
- Flesh out city planning, logistics chains, modding hooks, and accessibility tooling.
- Build a visualization/UI layer showcasing dashboards, heatmaps, and ministerial automation controls.

Created by C.RELLA.
