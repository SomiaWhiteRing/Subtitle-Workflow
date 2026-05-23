from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Token:
    start: float
    end: float
    text: str


@dataclass(frozen=True)
class Cue:
    start: float
    end: float
    text: str
