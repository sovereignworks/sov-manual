"""ManualPort — one brain, three surfaces."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class ManualPort(ABC):
    """Everything a caller can ask sov-manual to do.

    Library, HTTP, and MCP wrap this ABC. Add a verb here, not on one surface.
    """

    @abstractmethod
    def health(self, deep: bool = False) -> dict:
        ...

    @abstractmethod
    def skew(self) -> dict:
        ...

    @abstractmethod
    def inspect(
        self,
        repository: str,
        *,
        ref: str | None = None,
        config: dict | None = None,
        output: str | None = None,
    ) -> dict:
        ...

    @abstractmethod
    def plan(
        self,
        repository: str,
        *,
        ref: str | None = None,
        config: dict | None = None,
        output: str | None = None,
    ) -> dict:
        ...

    @abstractmethod
    def build(
        self,
        repository: str,
        *,
        ref: str | None = None,
        config: dict | None = None,
        output: str | None = None,
    ) -> dict:
        ...

    @abstractmethod
    def verify(self, build_directory: str) -> dict:
        ...

    @abstractmethod
    def render(self, build_directory: str, *, fmt: str = "markdown") -> dict:
        ...

    @abstractmethod
    def exercise(
        self,
        repository: str,
        *,
        ref: str | None = None,
        config: dict | None = None,
        output: str | None = None,
    ) -> dict:
        ...

    @abstractmethod
    def rules_index(self) -> dict:
        ...

    @abstractmethod
    def rules_search(self, query: str, *, limit: int = 8) -> dict:
        ...

    @abstractmethod
    def rules_get(self, section_id: str) -> dict:
        ...

    @abstractmethod
    def rules_example(self, kind: str) -> dict:
        ...

    @abstractmethod
    def writer_brief(self) -> dict:
        ...

    @abstractmethod
    def get_evidence(self, build_directory: str, name: str) -> dict:
        ...

    @abstractmethod
    def list_sources(self, build_directory: str) -> dict:
        ...

    @abstractmethod
    def put_chapter(self, build_directory: str, chapter_id: str, markdown: str) -> dict:
        ...

    @abstractmethod
    def lint(self, build_directory: str) -> dict:
        ...
