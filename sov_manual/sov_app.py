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
                        "verdict": data.get("verification", {}).get("verdict", "VERIFIED"),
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
    ) -> dict[str, Any]:
        if not _SAFE_SLUG_RE.fullmatch(book_slug):
            raise ValueError(f"Invalid book_slug: {book_slug!r}")
        out_dir = (self.library_dir / book_slug).resolve()
        out_dir.relative_to(self.library_dir)
        result = write_book_bundle(
            markdown,
            output_dir=out_dir,
            slug=book_slug,
            title=title,
            profile=profile,
            subtitle=subtitle,
        )
        return {**result, "changeset_id": f"book:{book_slug}"}

    def dispatch(self, tool: str, args: dict[str, Any]) -> dict[str, Any]:
        if tool == "manual.list_books":
            return self.list_books()
        if tool == "manual.extract_factpack":
            return self.extract_factpack(list(args.get("repos") or []))
        if tool == "manual.inspect_repo":
            return self.inspect_repo(str(args.get("repo") or ""))
        if tool == "manual.verify_drift":
            return self.verify_drift(
                book_slug=str(args.get("book_slug") or ""),
                markdown=str(args.get("markdown") or ""),
                repos=list(args.get("repos") or []),
            )
        if tool == "manual.render_book":
            return self.render_book(
                book_slug=str(args.get("book_slug") or ""),
                title=str(args.get("title") or ""),
                profile=str(args.get("profile") or "nova"),
                markdown=str(args.get("markdown") or ""),
                subtitle=str(args.get("subtitle") or ""),
            )
        raise ValueError(f"Unknown manual-smith tool: {tool!r}")


def _run_stdio_loop() -> None:
    app = ManualSmithApp()
    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        req_id: Any = None
        try:
            msg = json.loads(line)
            req_id = msg.get("id")
            method = msg.get("method", "")
            params = msg.get("params") or {}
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
