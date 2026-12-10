"""Refusals. Callers branch on `code`, not on English prose."""

from __future__ import annotations


class ManualError(Exception):
    def __init__(self, code: str, message: str, *, detail: str = "", remedy: str = ""):
        super().__init__(message)
        self.code = code
        self.message = message
        self.detail = detail
        self.remedy = remedy

    def as_dict(self) -> dict:
        body = {"error": self.code, "message": self.message}
        if self.detail:
            body["detail"] = self.detail
        if self.remedy:
            body["remedy"] = self.remedy
        return body


class Refusal(ManualError):
    """The package declined. Nothing was run against the product."""


class NotFound(ManualError):
    pass
