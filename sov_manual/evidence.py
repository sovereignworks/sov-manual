"""Claim ledger. Unresolved never rendered as fact."""

from __future__ import annotations

import json
from pathlib import Path


def claims_from_map(product_map: dict, *, repository_ref: str) -> list[dict]:
    claims = []
    n = 0
    name = product_map["product"]["name"]
    n += 1
    claims.append(
        {
            "claim_id": f"CLM-{n:04d}",
            "claim": f"{name} is a {product_map['product']['primary_surface']} product.",
            "manual_location": "front.welcome",
            "status": "supported",
            "source": {"kind": "manifest", "repository_ref": repository_ref},
        }
    )
    for sc in product_map["product"].get("subcommands") or []:
        n += 1
        claims.append(
            {
                "claim_id": f"CLM-{n:04d}",
                "claim": f"The program accepts the {sc} command.",
                "manual_location": f"cookbook.{sc}",
                "status": "supported",
                "source": {"kind": "argparse", "repository_ref": repository_ref},
            }
        )
    for c in product_map.get("conflicts") or []:
        n += 1
        claims.append(
            {
                "claim_id": f"CLM-{n:04d}",
                "claim": (
                    f"README command {c['readme']!r} is stale; "
                    f"implemented commands are {c['implemented']}."
                ),
                "manual_location": "evidence.conflicts",
                "status": "supported",
                "source": {"kind": "conflict", "repository_ref": repository_ref},
            }
        )
        n += 1
        claims.append(
            {
                "claim_id": f"CLM-{n:04d}",
                "claim": f"Do not tell the reader to run {c['token']!r}.",
                "manual_location": "cookbook",
                "status": "supported",
                "source": {"kind": "conflict", "repository_ref": repository_ref},
            }
        )
    return claims


def write_claims(build_dir: Path, claims: list[dict]) -> None:
    path = build_dir / "evidence" / "claims.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(c) + "\n" for c in claims), encoding="utf-8"
    )
    conflicts = [c for c in claims if c["source"]["kind"] == "conflict"]
    (build_dir / "evidence" / "conflicts.md").write_text(
        "# Conflicts\n\n"
        + (
            "\n".join(f"- {c['claim']}" for c in conflicts) + "\n"
            if conflicts
            else "No evidence conflicts.\n"
        ),
        encoding="utf-8",
    )


def unresolved_as_facts(claims: list[dict]) -> list[dict]:
    return [c for c in claims if c.get("status") == "unresolved"]
