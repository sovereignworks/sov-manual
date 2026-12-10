"""Three-valued verdict. bool is forbidden — UNKNOWN never PASS."""

from __future__ import annotations

from enum import Enum


class Verdict(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    UNKNOWN = "UNKNOWN"

    def __bool__(self) -> bool:  # noqa: D105
        raise TypeError(
            "Verdict is three-valued; compare to Verdict.PASS / FAIL / UNKNOWN. "
            "UNKNOWN is never a pass."
        )
