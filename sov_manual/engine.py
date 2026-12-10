"""Inspect / plan / build / render — the library brain."""

from __future__ import annotations

import json
from pathlib import Path

from sov_manual.draft import draft_markdown, write_markdown
from sov_manual.errors import Refusal
from sov_manual.evidence import claims_from_map, write_claims
from sov_manual.exercise import execute_mode, exercise_product, require_core_replay
from sov_manual.html import write_html
from sov_manual.inspect import inspect_repository, write_inspect
from sov_manual.lint import lint_build
from sov_manual.package import required_output_paths, verify_manifest, write_manifest
from sov_manual.pdf import write_pdfs
from sov_manual.pin import pin_repository, write_pin
from sov_manual.replay import mark_observed, replay_manual
from sov_manual.rules import write_brief
from sov_manual.storyboard import storyboard, write_storyboard
from sov_manual.transcripts import check_visuals, load_transcripts, publish_screens, write_transcripts


def _cfg(config: dict | None) -> dict:
    return config or {}


def _dirty_policy(config: dict | None) -> str:
    src = (_cfg(config).get("source") or {})
    return src.get("dirty_worktree") or "fail"


def _build_dir(repository: Path, output: str | None, config: dict | None) -> Path:
    if output:
        return Path(output).resolve()
    out = (_cfg(config).get("output") or {}).get("directory")
    if out:
        return Path(out).resolve()
    return (repository / "manual-build").resolve()


def inspect(repository: str, *, ref: str | None = None, config: dict | None = None, output: str | None = None) -> dict:
    root = Path(repository).resolve()
    pin = pin_repository(root, ref=ref, dirty_policy=_dirty_policy(config))
    root = Path(pin["repository"])
    dest = _build_dir(root, output, config)
    dest.mkdir(parents=True, exist_ok=True)
    write_pin(dest, pin)
    product_map = inspect_repository(root)
    write_inspect(dest, product_map)
    claims = claims_from_map(product_map, repository_ref=pin["sha"])
    write_claims(dest, claims)
    write_brief(dest)
    return {
        "build_directory": str(dest),
        "pin": pin,
        "product": product_map["product"],
        "conflicts": product_map.get("conflicts") or [],
        "jobs": product_map.get("jobs") or [],
    }


def plan(repository: str, *, ref: str | None = None, config: dict | None = None, output: str | None = None) -> dict:
    info = inspect(repository, ref=ref, config=config, output=output)
    dest = Path(info["build_directory"])
    product_map = json.loads((dest / "evidence" / "product-map.json").read_text(encoding="utf-8"))
    board = storyboard(product_map)
    write_storyboard(dest, board)
    info["storyboard"] = {"spreads": len(board["spreads"]), "cookbook_count": board["cookbook_count"]}
    return info


def build(repository: str, *, ref: str | None = None, config: dict | None = None, output: str | None = None) -> dict:
    info = plan(repository, ref=ref, config=config, output=output)
    dest = Path(info["build_directory"])
    product_map = json.loads((dest / "evidence" / "product-map.json").read_text(encoding="utf-8"))
    pin = json.loads((dest / "evidence" / "pin.json").read_text(encoding="utf-8"))
    board = json.loads((dest / "source" / "manual.yml").read_text(encoding="utf-8"))
    source = Path(pin["repository"])
    summary = exercise_product(source, dest, product_map, config=config)
    claims = [
        json.loads(line)
        for line in (dest / "evidence" / "claims.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if summary and summary.get("ok"):
        claims = mark_observed(claims, summary)
        write_claims(dest, claims)
        write_transcripts(dest, summary)
    transcripts = load_transcripts(dest)
    md = draft_markdown(product_map, board, pin, transcripts=transcripts)
    write_markdown(dest, product_map, md)
    publish_screens(dest)
    write_html(dest, product_map, md)
    write_pdfs(dest, product_map, md)
    replay = None
    if summary and summary.get("ok"):
        replay = replay_manual(dest, markdown=md, product_map=product_map, summary=summary)
    elif execute_mode(config) != "off":
        replay = {
            "ok": False,
            "failed": [],
            "reason": (summary or {}).get("reason") or "exercise failed",
            "taught_count": 0,
            "isolation": (summary or {}).get("isolation"),
        }
        qa = dest / "qa"
        qa.mkdir(parents=True, exist_ok=True)
        (qa / "procedure-replay.json").write_text(
            json.dumps(replay, indent=2) + "\n", encoding="utf-8"
        )
    require = require_core_replay(config)
    visuals = check_visuals(md, dest, transcripts=transcripts, require=require)
    lint = lint_build(str(dest))
    manifest = write_manifest(
        dest,
        product_map=product_map,
        pin=pin,
        claims=claims,
        replay=replay,
        require_replay=require,
        visuals=visuals,
        require_visuals=require,
        lint=lint,
    )
    info["exercise"] = {
        "mode": execute_mode(config),
        "ok": None if summary is None else summary.get("ok"),
        "isolation": None if summary is None else summary.get("isolation"),
    }
    info["manifest"] = {
        "completed": manifest["completed"],
        "status": manifest["manual"]["status"],
        "path": str(dest / "manual-manifest.json"),
    }
    info["outputs"] = {k: str(v) for k, v in required_output_paths(dest, product_map["product"]["name"]).items()}
    return info


def exercise(
    repository: str, *, ref: str | None = None, config: dict | None = None, output: str | None = None
) -> dict:
    info = inspect(repository, ref=ref, config=config, output=output)
    dest = Path(info["build_directory"])
    product_map = json.loads((dest / "evidence" / "product-map.json").read_text(encoding="utf-8"))
    pin = json.loads((dest / "evidence" / "pin.json").read_text(encoding="utf-8"))
    summary = exercise_product(Path(pin["repository"]), dest, product_map, config=config)
    if summary and summary.get("ok"):
        write_transcripts(dest, summary)
    info["exercise"] = summary or {"mode": "off"}
    return info


def verify(build_directory: str) -> dict:
    dest = Path(build_directory).resolve()
    if not dest.is_dir():
        raise Refusal("missing_build", f"{dest} is not a build directory")
    return verify_manifest(dest)


def _composed_markdown(dest: Path, product_map: dict, board: dict, pin: dict, transcripts: dict | None) -> str:
    custom = dest / "source" / "chapters" / "users-guide.md"
    if custom.is_file() and custom.stat().st_size > 0:
        return custom.read_text(encoding="utf-8")
    return draft_markdown(product_map, board, pin, transcripts=transcripts)


def render(build_directory: str, *, fmt: str = "markdown") -> dict:
    dest = Path(build_directory).resolve()
    product_map = json.loads((dest / "evidence" / "product-map.json").read_text(encoding="utf-8"))
    pin = json.loads((dest / "evidence" / "pin.json").read_text(encoding="utf-8"))
    board = json.loads((dest / "source" / "manual.yml").read_text(encoding="utf-8"))
    transcripts = load_transcripts(dest)
    md = _composed_markdown(dest, product_map, board, pin, transcripts)
    if fmt in ("markdown", "md"):
        path = write_markdown(dest, product_map, md)
        return {"format": "markdown", "path": str(path)}
    if fmt == "html":
        write_markdown(dest, product_map, md)
        path = write_html(dest, product_map, md)
        return {"format": "html", "path": str(path)}
    if fmt in ("screen-pdf", "print-pdf", "pdf"):
        write_markdown(dest, product_map, md)
        write_html(dest, product_map, md)
        pdfs = write_pdfs(dest, product_map, md)
        key = "screen" if fmt != "print-pdf" else "print"
        return {"format": fmt, "path": str(pdfs[key])}
    if fmt == "spread-proof":
        raise Refusal(
            "unknown_format",
            "spread-proof is UNKNOWN in this slice (not implemented)",
            remedy="Use screen-pdf or print-pdf.",
        )
    raise Refusal("unknown_format", f"unknown format {fmt!r}")
