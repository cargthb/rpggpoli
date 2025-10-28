"""Command line interface for running a quick POLITY simulation."""
from __future__ import annotations

import argparse
import json
from typing import Any

from .config import DIFFICULTIES, Pace
from .game import Game


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run a POLITY simulation prototype.")
    parser.add_argument("--difficulty", choices=DIFFICULTIES.keys(), default="Normal")
    parser.add_argument("--pace", choices=[p.value for p in Pace], default=Pace.TURN_BASED.value)
    parser.add_argument("--turns", type=int, default=12)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--ai", type=int, default=4, help="Number of AI polities to generate")
    parser.add_argument("--json", action="store_true", help="Output summary as JSON instead of text")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    pace = Pace(args.pace)
    game = Game.new_game(
        difficulty_name=args.difficulty,
        pace=pace,
        seed=args.seed,
        num_ai_polities=args.ai,
    )
    summaries: list[str] = []
    for _ in range(args.turns):
        game.run_turn()
        victory = game.victory_check()
        summaries.append(game.summary())
        if victory:
            summaries.append(f"Victory achieved: {victory}")
            break
    if args.json:
        payload: list[dict[str, Any]] = []
        for tick, summary in enumerate(summaries, start=1):
            payload.append({"tick": tick, "summary": summary})
        print(json.dumps(payload, indent=2))
    else:
        print("\n".join(summaries))


if __name__ == "__main__":
    main()
