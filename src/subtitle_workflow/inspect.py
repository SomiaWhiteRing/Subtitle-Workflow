from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SrtReport:
    cue_count: int
    max_chars: int
    multiline_blocks: int
    time_order_issues: int


def inspect_srt(path: Path) -> SrtReport:
    text = path.read_text(encoding="utf-8")
    blocks = [block for block in text.strip().split("\n\n") if block.strip()]
    lengths = []
    multiline_blocks = 0
    time_order_issues = 0
    previous_end = "00:00:00,000"

    for block in blocks:
        lines = block.splitlines()
        if len(lines) != 3:
            multiline_blocks += 1
        if len(lines) >= 2 and "-->" in lines[1]:
            start, end = [part.strip() for part in lines[1].split("-->")]
            if start < previous_end:
                time_order_issues += 1
            previous_end = end
        if len(lines) >= 3:
            lengths.append(len(" ".join(lines[2:]).strip()))

    return SrtReport(
        cue_count=len(blocks),
        max_chars=max(lengths, default=0),
        multiline_blocks=multiline_blocks,
        time_order_issues=time_order_issues,
    )
