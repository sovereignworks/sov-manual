"""Turn a product map into a spread plan. Jobs, not repository folders."""

from __future__ import annotations

import json
from pathlib import Path


def storyboard(product_map: dict) -> dict:
    name = product_map["product"]["name"]
    jobs = product_map.get("jobs") or []
    cookbook = [j for j in jobs if j.get("kind") == "cookbook"][:15]
    spreads = [
        {"id": "welcome", "kind": "front", "title": f"Welcome to {name}", "outcome": "know what this is for"},
        {"id": "routes", "kind": "front", "title": "How to use this manual", "outcome": "pick a route"},
        {"id": "meet", "kind": "tutorial", "title": f"Meet {name}", "outcome": "install or open it"},
        {"id": "first-success", "kind": "tutorial", "title": "Your first success", "outcome": "complete one real task"},
    ]
    for j in cookbook:
        spreads.append(
            {
                "id": j["id"],
                "kind": "cookbook",
                "title": j["outcome"],
                "outcome": j["outcome"],
                "command": j.get("command"),
            }
        )
    spreads.extend(
        [
            {"id": "how", "kind": "concept", "title": "How it works", "outcome": "predict where work lives"},
            {"id": "care", "kind": "care", "title": "Care and recovery", "outcome": "stop, update, or remove safely"},
            {"id": "glossary", "kind": "back", "title": "Glossary", "outcome": "look up a term"},
        ]
    )
    return {
        "edition": "standard",
        "spreads": spreads,
        "cookbook_count": len(cookbook),
    }


def write_storyboard(build_dir: Path, board: dict) -> None:
    src = build_dir / "source"
    src.mkdir(parents=True, exist_ok=True)
    (src / "manual.yml").write_text(
        json.dumps(board, indent=2) + "\n", encoding="utf-8"
    )
