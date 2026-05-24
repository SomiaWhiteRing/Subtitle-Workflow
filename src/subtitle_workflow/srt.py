from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
import re

from .models import Cue


def parse_srt_time(value: str) -> float:
    match = re.fullmatch(r"(\d{2}):(\d{2}):(\d{2}),(\d{3})", value.strip())
    if not match:
        raise ValueError(f"无效 SRT 时间戳：{value!r}")
    hours, minutes, seconds, millis = (int(part) for part in match.groups())
    return hours * 3600 + minutes * 60 + seconds + millis / 1000


def format_srt_time(seconds: float) -> str:
    ms = max(0, round(seconds * 1000))
    hours, rem = divmod(ms, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, millis = divmod(rem, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"


def write_srt(cues: Iterable[Cue]) -> str:
    blocks = []
    for index, cue in enumerate(cues, 1):
        text = cue.text.replace("\r", " ").replace("\n", " ").strip()
        blocks.append(
            f"{index}\n"
            f"{format_srt_time(cue.start)} --> {format_srt_time(cue.end)}\n"
            f"{text}"
        )
    return "\n\n".join(blocks) + "\n"


def read_srt(path: Path) -> list[Cue]:
    text = path.read_text(encoding="utf-8-sig")
    blocks = [block for block in re.split(r"\n\s*\n", text.strip()) if block.strip()]
    cues: list[Cue] = []

    for block in blocks:
        lines = [line.rstrip() for line in block.splitlines()]
        if len(lines) < 3 or "-->" not in lines[1]:
            continue
        start_text, end_text = [part.strip() for part in lines[1].split("-->", 1)]
        # 读入已有 SRT 时允许多行正文；重新写出时仍统一压回单行。
        cue_text = " ".join(line.strip() for line in lines[2:] if line.strip())
        cues.append(Cue(parse_srt_time(start_text), parse_srt_time(end_text), cue_text))

    return cues
