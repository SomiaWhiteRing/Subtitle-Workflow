from __future__ import annotations

from collections.abc import Iterable

from .models import Cue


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
