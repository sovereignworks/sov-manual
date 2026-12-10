"""Pin a repository to an exact revision. Never silently eat a dirty tree."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from sov_manual.errors import Refusal


def _git(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


def git_toplevel(path: Path) -> Path:
    proc = _git(["rev-parse", "--show-toplevel"], path)
    if proc.returncode != 0:
        raise Refusal(
            "not_a_repository",
            f"{path} is not inside a git repository",
            detail=(proc.stderr or proc.stdout or "").strip(),
            remedy="Pass a git checkout, or git init the fixture first.",
        )
    return Path(proc.stdout.strip())


def pin_repository(repository: str | Path, *, ref: str | None = None, dirty_policy: str = "fail") -> dict:
    """Resolve identity. Does not mutate the source repository."""
    root = git_toplevel(Path(repository).resolve())
    requested = ref or "HEAD"
    rev = _git(["rev-parse", requested], root)
    if rev.returncode != 0:
        raise Refusal(
            "unknown_ref",
            f"cannot resolve ref {requested!r}",
            detail=(rev.stderr or "").strip(),
        )
    sha = rev.stdout.strip()
    short = _git(["rev-parse", "--short", sha], root).stdout.strip() or sha[:12]
    porcelain = _git(["status", "--porcelain"], root)
    dirty_text = porcelain.stdout or ""
    dirty = bool(dirty_text.strip())
    if dirty and dirty_policy == "fail":
        raise Refusal(
            "dirty_worktree",
            "working tree is dirty; refusing to guess which files belong in the manual",
            detail=dirty_text.strip()[:2000],
            remedy="Commit or stash, or set source.dirty_worktree to 'record' (not silent).",
        )
    describe = _git(["describe", "--tags", "--always", sha], root)
    return {
        "repository": str(root),
        "requested_ref": requested,
        "sha": sha,
        "short_sha": short,
        "dirty": dirty,
        "dirty_policy": dirty_policy,
        "describe": (describe.stdout or "").strip(),
        "status_porcelain": dirty_text,
    }


def write_pin(build_dir: Path, pin: dict) -> None:
    build_dir.mkdir(parents=True, exist_ok=True)
    (build_dir / "evidence").mkdir(exist_ok=True)
    (build_dir / "evidence" / "pin.json").write_text(
        json.dumps(pin, indent=2) + "\n", encoding="utf-8"
    )
