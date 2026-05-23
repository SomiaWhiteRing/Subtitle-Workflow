from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import Token


def load_json3(path: Path) -> list[Token]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return extract_tokens(data.get("events", []))


def extract_tokens(events: list[dict[str, Any]]) -> list[Token]:
    tokens: list[Token] = []
    pending_space = ""

    for event in events:
        if not event.get("segs") or not event.get("dDurationMs"):
            continue

        event_start = event.get("tStartMs", 0)
        event_end = event_start + event.get("dDurationMs", 0)

        for segment in event["segs"]:
            text = segment.get("utf8", "")
            if text == "\n":
                pending_space = " "
                continue

            if event.get("aAppend") == 1:
                continue

            if pending_space and tokens:
                gap = (event_start + segment.get("tOffsetMs", 0)) / 1000 - tokens[-1].start
                if gap > 1.0 and not tokens[-1].text.endswith(" "):
                    previous = tokens[-1]
                    tokens[-1] = Token(previous.start, previous.end, previous.text + " ")

            start = event_start + segment.get("tOffsetMs", 0)
            tokens.append(Token(start=start / 1000, end=event_end / 1000, text=pending_space + text))
            pending_space = ""

    adjusted: list[Token] = []
    for index, token in enumerate(tokens):
        if index + 1 < len(tokens):
            end = min(token.end, max(token.start + 0.08, tokens[index + 1].start))
            adjusted.append(Token(token.start, end, token.text))
        else:
            adjusted.append(token)

    return adjusted
