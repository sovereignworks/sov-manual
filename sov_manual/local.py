"""In-process ManualPort."""

from __future__ import annotations

from sov_manual import __version__, engine
from sov_manual.port import ManualPort
from sov_manual.skew import version_skew


class LocalManualPort(ManualPort):
    def health(self, deep: bool = False) -> dict:
        body = {"ok": True, "service": "sov-manual", "version": __version__}
        if deep:
            skew = version_skew()
            body["skew_status"] = skew["status"]
            body["source_readable"] = skew["source"] is not None
        return body

    def skew(self) -> dict:
        return version_skew()

    def inspect(self, repository: str, *, ref=None, config=None, output=None) -> dict:
        return engine.inspect(repository, ref=ref, config=config, output=output)

    def plan(self, repository: str, *, ref=None, config=None, output=None) -> dict:
        return engine.plan(repository, ref=ref, config=config, output=output)

    def build(self, repository: str, *, ref=None, config=None, output=None) -> dict:
        return engine.build(repository, ref=ref, config=config, output=output)

    def verify(self, build_directory: str) -> dict:
        return engine.verify(build_directory)

    def render(self, build_directory: str, *, fmt: str = "markdown") -> dict:
        return engine.render(build_directory, fmt=fmt)

    def exercise(self, repository: str, *, ref=None, config=None, output=None) -> dict:
        return engine.exercise(repository, ref=ref, config=config, output=output)

    def rules_index(self) -> dict:
        from sov_manual.rules import rules_index

        return rules_index()

    def rules_search(self, query: str, *, limit: int = 8) -> dict:
        from sov_manual.rules import rules_search

        return rules_search(query, limit=limit)

    def rules_get(self, section_id: str) -> dict:
        from sov_manual.rules import rules_get

        return rules_get(section_id)

    def rules_example(self, kind: str) -> dict:
        from sov_manual.rules import rules_example

        return rules_example(kind)

    def writer_brief(self) -> dict:
        from sov_manual.rules import writer_brief

        return writer_brief()

    def get_evidence(self, build_directory: str, name: str) -> dict:
        from sov_manual.chapters import get_evidence

        return get_evidence(build_directory, name)

    def list_sources(self, build_directory: str) -> dict:
        from sov_manual.chapters import list_sources

        return list_sources(build_directory)

    def put_chapter(self, build_directory: str, chapter_id: str, markdown: str) -> dict:
        from sov_manual.chapters import put_chapter

        return put_chapter(build_directory, chapter_id, markdown)

    def lint(self, build_directory: str) -> dict:
        from sov_manual.lint import lint_build

        return lint_build(build_directory)
