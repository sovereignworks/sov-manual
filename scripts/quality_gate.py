"""AST statement budget & complexity gate for sov-manual."""

from __future__ import annotations

import ast
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NEW_MODULES = (
    "sov_manual/nova_extract.py",
    "sov_manual/drift_verify.py",
    "sov_manual/book_render.py",
    "sov_manual/sov_app.py",
    "sov_manual/demo_render.py",
    "sov_manual/demo_runner.py",
)


def _count_stmts(tree: ast.AST) -> int:
    return sum(1 for n in ast.walk(tree) if isinstance(n, ast.stmt))


def main() -> int:
    cfg = tomllib.loads((ROOT / "sov_budget.toml").read_text(encoding="utf-8"))["budget"]
    total = 0
    violations: list[str] = []
    for d in cfg["source_dirs"]:
        for py in sorted((ROOT / d).rglob("*.py")):
            tree = ast.parse(py.read_text(encoding="utf-8"), filename=str(py))
            stmts = _count_stmts(tree)
            total += stmts
            rel = py.relative_to(ROOT).as_posix()
            if rel in NEW_MODULES and stmts > int(cfg["max_file_statements"]):
                violations.append(f"{rel}: {stmts} statements > {cfg['max_file_statements']}")
    if total > int(cfg["total_statements"]):
        violations.append(f"total statements {total} > {cfg['total_statements']}")
    print(f"quality_gate: {total}/{cfg['total_statements']} statements, {len(violations)} violations")
    for v in violations:
        print(f"  VIOLATION: {v}")
    return 1 if violations else 0


if __name__ == "__main__":
    raise SystemExit(main())
