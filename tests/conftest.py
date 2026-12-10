from __future__ import annotations

import shutil
from pathlib import Path

import subprocess

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "hello-cli"


def git_repo(tmp_path: Path, *, dirty: bool = False) -> Path:
    dest = tmp_path / "app"
    shutil.copytree(FIXTURE, dest)
    subprocess.run(["git", "init", "-b", "main"], cwd=dest, check=True, capture_output=True)
    subprocess.run(["git", "add", "-A"], cwd=dest, check=True, capture_output=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.email=sov-manual@test",
            "-c",
            "user.name=sov-manual",
            "commit",
            "-m",
            "fixture",
        ],
        cwd=dest,
        check=True,
        capture_output=True,
    )
    if dirty:
        (dest / "dirt.txt").write_text("uncommitted\n", encoding="utf-8")
    return dest
