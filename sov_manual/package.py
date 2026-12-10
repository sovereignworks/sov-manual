"""Artifact manifest. `completed` is derived — never written by an agent."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def required_output_paths(build_dir: Path, product_name: str) -> dict[str, Path]:
    out = build_dir / "output"
    return {
        "markdown": out / f"{product_name}-users-guide.md",
        "html": out / f"{product_name}-users-guide.html",
        "screen-pdf": out / f"{product_name}-users-guide-screen.pdf",
        "print-pdf": out / f"{product_name}-users-guide-print.pdf",
    }


def _artifact(path: Path, required: bool) -> dict:
    exists = path.is_file() and path.stat().st_size > 0
    rec = {
        "path": str(path.as_posix().split(path.anchor)[-1] if False else _rel(path)),
        "media_type": _media(path),
        "required": required,
        "present": exists,
    }
    if exists:
        rec["sha256"] = sha256_file(path)
        rec["bytes"] = path.stat().st_size
    else:
        rec["sha256"] = None
        rec["bytes"] = 0
    return rec


def _rel(path: Path) -> str:
    # Prefer path relative to build dir if we can
    return path.name if path.parent.name == "output" else str(path).replace("\\", "/")


def _media(path: Path) -> str:
    return {
        ".pdf": "application/pdf",
        ".md": "text/markdown",
        ".html": "text/html",
        ".json": "application/json",
    }.get(path.suffix, "application/octet-stream")


def write_manifest(
    build_dir: Path,
    *,
    product_map: dict,
    pin: dict,
    claims: list[dict],
    extra_required: list[Path] | None = None,
    replay: dict | None = None,
    require_replay: bool = False,
    visuals: dict | None = None,
    require_visuals: bool = False,
    lint: dict | None = None,
) -> dict:
    name = product_map["product"]["name"]
    outputs = required_output_paths(build_dir, name)
    required_files = [
        (outputs["markdown"], True),
        (outputs["screen-pdf"], True),
        (outputs["print-pdf"], True),
        (outputs["html"], False),
        (build_dir / "questions.md", True),
        (build_dir / "limitations.md", True),
        (build_dir / "evidence" / "product-map.json", True),
        (build_dir / "evidence" / "claims.jsonl", True),
    ]
    for p in extra_required or []:
        required_files.append((p, True))

    artifacts = []
    for path, req in required_files:
        rec = {
            "path": str(path.relative_to(build_dir)).replace("\\", "/"),
            "media_type": _media(path),
            "required": req,
            "present": path.is_file() and path.stat().st_size > 0,
        }
        if rec["present"]:
            rec["sha256"] = sha256_file(path)
            rec["bytes"] = path.stat().st_size
        else:
            rec["sha256"] = None
            rec["bytes"] = 0
        artifacts.append(rec)

    missing = [a for a in artifacts if a["required"] and not a["present"]]
    unresolved = [c for c in claims if c.get("status") == "unresolved"]
    observed = sum(1 for c in claims if c.get("status") == "observed")
    supported = sum(1 for c in claims if c.get("status") == "supported")

    if replay is None:
        replay_row = {
            "name": "procedure-replay",
            "status": "unknown",
            "reason": "execute_product is off or exercise did not run",
        }
    elif replay.get("ok"):
        replay_row = {
            "name": "procedure-replay",
            "status": "passed",
            "taught_count": replay.get("taught_count"),
            "isolation": replay.get("isolation"),
        }
    else:
        replay_row = {
            "name": "procedure-replay",
            "status": "failed",
            "failed": replay.get("failed") or [],
            "reason": replay.get("reason") or "taught command exited non-zero",
        }
    validators = [
        {
            "name": "required-artifacts",
            "status": "passed" if not missing else "failed",
            "missing": [a["path"] for a in missing],
        },
        {
            "name": "no-unresolved-as-facts",
            "status": "passed" if not unresolved else "failed",
            "count": len(unresolved),
        },
        replay_row,
    ]
    if visuals is None:
        vis_row = {
            "name": "observed-transcripts",
            "status": "unknown",
            "reason": "execute_product is off or no terminal transcripts were captured",
        }
    elif visuals.get("invented"):
        vis_row = {
            "name": "observed-transcripts",
            "status": "failed",
            "invented": visuals.get("invented") or [],
            "reason": visuals.get("reason") or "invented screenshot",
        }
    elif visuals.get("status") == "passed":
        vis_row = {
            "name": "observed-transcripts",
            "status": "passed",
            "captured": visuals.get("captured") or [],
        }
    elif visuals.get("status") == "unknown":
        vis_row = {
            "name": "observed-transcripts",
            "status": "unknown",
            "reason": visuals.get("reason") or "no terminal transcripts were captured",
        }
    else:
        vis_row = {
            "name": "observed-transcripts",
            "status": "failed",
            "missing": visuals.get("missing") or [],
            "unmatched": visuals.get("unmatched") or [],
            "reason": visuals.get("reason") or "observed transcript missing from the composed manual",
        }
    validators.append(vis_row)
    if lint is None:
        lint_row = {
            "name": "galaxy-lint",
            "status": "unknown",
            "reason": "lint did not run",
        }
    elif lint.get("status") == "passed":
        lint_row = {
            "name": "galaxy-lint",
            "status": "passed",
            "warn": len(lint.get("warn") or []),
        }
    else:
        lint_row = {
            "name": "galaxy-lint",
            "status": "failed",
            "fail": lint.get("fail") or [],
            "reason": "heuristic Galaxy lint failed",
        }
    validators.append(lint_row)

    def _validator_ok(v: dict) -> bool:
        if v["status"] == "passed":
            return True
        if v["name"] == "procedure-replay" and not require_replay:
            return True
        if v["name"] == "observed-transcripts":
            if v["status"] == "failed":
                return False
            if v["status"] == "unknown" and not require_visuals:
                return True
            return v["status"] == "passed"
        if v["name"] == "galaxy-lint":
            return v["status"] != "failed"
        return False

    required_ok = all(_validator_ok(v) for v in validators)
    completed = bool(required_ok and not missing and not unresolved)

    qa = build_dir / "qa"
    qa.mkdir(parents=True, exist_ok=True)
    (qa / "validators.json").write_text(json.dumps(validators, indent=2) + "\n", encoding="utf-8")

    manifest = {
        "schema_version": 1,
        "product": {
            "name": name,
            "version": pin.get("describe") or pin.get("short_sha"),
            "repository_ref": pin["sha"],
        },
        "manual": {
            "edition": "1.0",
            "status": "verified-draft" if completed else "incomplete",
            "platforms": ["builder-host"],
            "locale": "en-US",
        },
        "artifacts": artifacts,
        "validators": validators,
        "evidence": {
            "actionable_claims": len(claims),
            "observed": observed,
            "supported": supported,
            "unresolved": len(unresolved),
        },
        "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "completed": completed,
    }
    path = build_dir / "manual-manifest.json"
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    report = build_dir / "build-report.md"
    report.write_text(
        f"# Build report\n\n"
        f"Product: {name}\n\n"
        f"Revision: `{pin['sha']}`\n\n"
        f"completed: `{completed}` (derived)\n\n"
        f"Missing required artifacts: {', '.join(a['path'] for a in missing) or 'none'}\n",
        encoding="utf-8",
    )
    return manifest


def verify_manifest(build_dir: Path) -> dict:
    path = build_dir / "manual-manifest.json"
    if not path.is_file():
        return {
            "ok": False,
            "completed": False,
            "error": "missing_manifest",
            "message": "manual-manifest.json is absent",
        }
    stored = json.loads(path.read_text(encoding="utf-8"))
    mismatches = []
    for art in stored.get("artifacts") or []:
        p = build_dir / art["path"]
        present = p.is_file() and p.stat().st_size > 0
        if art.get("required") and not present:
            mismatches.append({"path": art["path"], "reason": "missing"})
            continue
        if present and art.get("sha256"):
            now = sha256_file(p)
            if now != art["sha256"]:
                mismatches.append({"path": art["path"], "reason": "hash_mismatch"})
    completed = stored.get("completed") is True and not mismatches
    # Re-derive: stored completed is untrusted if hashes fail
    return {
        "ok": not mismatches and stored.get("completed") is True,
        "completed": completed,
        "mismatches": mismatches,
        "status": stored.get("manual", {}).get("status"),
        "stored_completed": stored.get("completed"),
    }
