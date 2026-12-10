"""SOV App handlers and stdio JSON-RPC MCP server for packs/manual-smith."""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

from sov_manual.book_render import write_book_bundle
from sov_manual.drift_verify import verify_markdown_against_factpack
from sov_manual.local import LocalManualPort
from sov_manual.nova_extract import extract_factpack
from sov_manual.verdict import Verdict

_SAFE_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,63}$")
_SAFE_REPO_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,95}$")


class ManualSmithApp:
    """Deterministic tool surface for the manual-smith SOV App pack."""

    def __init__(
        self,
        *,
        repos_root: Path | None = None,
        library_dir: Path | None = None,
    ) -> None:
        raw_root = os.environ.get("SOV_REPOS_ROOT", "").strip()
        self.repos_root = (
            Path(repos_root).resolve()
            if repos_root is not None
            else (Path(raw_root).expanduser().resolve() if raw_root else Path(__file__).resolve().parents[2])
        )
        raw_lib = os.environ.get("SOV_MANUAL_LIBRARY_DIR", "").strip()
        self.library_dir = (
            Path(library_dir).resolve()
            if library_dir is not None
            else (Path(raw_lib).expanduser().resolve() if raw_lib else Path("./manuals_library").resolve())
        )
        self._port = LocalManualPort()

    def _resolve_repo(self, name: str) -> Path:
        if not _SAFE_REPO_RE.fullmatch(name):
            raise ValueError(f"Invalid repository name: {name!r}")
        cand = (self.repos_root / name).resolve()
        try:
            cand.relative_to(self.repos_root)
        except ValueError as exc:
            raise ValueError(f"Repository path escapes root: {name!r}") from exc
        if not cand.is_dir():
            raise ValueError(f"Repository not found under {self.repos_root}: {name!r}")
        return cand

    def list_books(self) -> dict[str, Any]:
        books: list[dict[str, Any]] = []
        if self.library_dir.is_dir():
            for mf in sorted(self.library_dir.glob("*/manifest.json")):
                if mf.is_symlink() or not mf.is_file():
                    continue
                try:
                    data = json.loads(mf.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    continue
                books.append(
                    {
                        "slug": data.get("slug", mf.parent.name),
                        "title": data.get("title", mf.parent.name),
                        "profile": data.get("profile", "unknown"),
                        "generated_at": data.get("generated_at", ""),
                        "verdict": data.get("verification", {}).get("verdict")
                        or Verdict.UNKNOWN.value,
                        "html_path": str(mf.parent / "index.html"),
                    }
                )
        return {"ok": True, "library_dir": str(self.library_dir), "books": books}

    def extract_factpack(self, repos: list[str]) -> dict[str, Any]:
        paths = [self._resolve_repo(r) for r in repos]
        return extract_factpack(paths)

    def inspect_repo(self, repo: str) -> dict[str, Any]:
        path = self._resolve_repo(repo)
        with tempfile.TemporaryDirectory(prefix="sov_manual_inspect_") as td:
            return self._port.inspect(str(path), output=td)

    def verify_drift(
        self, *, book_slug: str, markdown: str, repos: list[str]
    ) -> dict[str, Any]:
        if not _SAFE_SLUG_RE.fullmatch(book_slug):
            raise ValueError(f"Invalid book_slug: {book_slug!r}")
        fp = self.extract_factpack(repos)
        res = verify_markdown_against_factpack(markdown, fp)
        return {**res, "book_slug": book_slug, "factpack_sha256": fp["factpack_sha256"]}

    def render_book(
        self,
        *,
        book_slug: str,
        title: str,
        profile: str,
        markdown: str,
        subtitle: str = "",
        repos: list[str] | None = None,
    ) -> dict[str, Any]:
        if not _SAFE_SLUG_RE.fullmatch(book_slug):
            raise ValueError(f"Invalid book_slug: {book_slug!r}")
        verification: dict[str, Any] = {"verdict": Verdict.UNKNOWN.value, "ok": False}
        if repos:
            verification = self.verify_drift(book_slug=book_slug, markdown=markdown, repos=repos)
            if verification.get("verdict") == Verdict.FAIL.value:
                raise ValueError(f"Drift verification failed ({len(verification['drifts'])} drifts)")
        out_dir = (self.library_dir / book_slug).resolve()
        out_dir.relative_to(self.library_dir)
        return write_book_bundle(
            markdown,
            output_dir=out_dir,
            slug=book_slug,
            title=title,
            profile=profile,
            subtitle=subtitle,
            verification=verification,
        )

    def _call_render_book(self, args: dict[str, Any]) -> dict[str, Any]:
        raw_repos = args.get("repos")
        repos = list(raw_repos) if isinstance(raw_repos, list) and raw_repos else None
        return self.render_book(
            book_slug=str(args.get("book_slug") or ""),
            title=str(args.get("title") or ""),
            profile=str(args.get("profile") or "nova"),
            markdown=str(args.get("markdown") or ""),
            subtitle=str(args.get("subtitle") or ""),
            repos=repos,
        )

    def dispatch(self, tool: str, args: dict[str, Any]) -> dict[str, Any]:
        handlers = {
            "manual.list_books": lambda a: self.list_books(),
            "manual.extract_factpack": lambda a: self.extract_factpack(list(a.get("repos") or [])),
            "manual.inspect_repo": lambda a: self.inspect_repo(str(a.get("repo") or "")),
            "manual.verify_drift": lambda a: self.verify_drift(
                book_slug=str(a.get("book_slug") or ""),
                markdown=str(a.get("markdown") or ""),
                repos=list(a.get("repos") or []),
            ),
            "manual.render_book": self._call_render_book,
        }
        fn = handlers.get(tool)
        if fn is None:
            raise ValueError(f"Unknown manual-smith tool: {tool!r}")
        return fn(args)


def _run_stdio_loop() -> None:
    app = ManualSmithApp()
    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        req_id: Any = None
        try:
            msg = json.loads(line)
            has_id = "id" in msg
            req_id = msg.get("id")
            method = msg.get("method", "")
            params = msg.get("params") or {}
            if not has_id:
                continue
            if method == "initialize":
                res: Any = {
                    "protocolVersion": "2024-11-05",
                    "serverInfo": {"name": "manual-smith", "version": "0.2.0"},
                    "capabilities": {"tools": {}},
                }
            elif method == "tools/call":
                out = app.dispatch(str(params.get("name", "")), dict(params.get("arguments") or {}))
                res = {"content": [{"type": "text", "text": json.dumps(out)}]}
            else:
                res = {"ok": True}
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": req_id, "result": res}) + "\n")
            sys.stdout.flush()
        except Exception as exc:
            err = {"code": -32000, "message": str(exc)}
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": req_id, "error": err}) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    _run_stdio_loop()
