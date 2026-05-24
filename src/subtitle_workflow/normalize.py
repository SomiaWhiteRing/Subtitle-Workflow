from __future__ import annotations

import re
from dataclasses import dataclass

import pysbd
import spacy
from spacy.tokens import Doc

from .models import Cue, Token


@dataclass(frozen=True)
class NormalizeOptions:
    preferred_chars: int = 72
    max_chars: int = 96
    hard_max_chars: int = 140
    min_chars_before_split: int = 28
    min_duration: float = 0.9
    sentence_gap_seconds: float = 1.7


PROTECTED_ABBREVIATIONS = {
    "Mr.",
    "Mrs.",
    "Ms.",
    "Dr.",
    "Prof.",
    "Sr.",
    "Jr.",
    "St.",
    "Co.",
    "Inc.",
    "Ltd.",
    "U.S.",
    "U.K.",
    "p.m.",
    "a.m.",
    "etc.",
}

WEAK_END_WORDS = {
    "a",
    "an",
    "the",
    "of",
    "to",
    "in",
    "for",
    "with",
    "and",
    "but",
    "or",
    "so",
    "is",
    "are",
    "was",
    "were",
    "be",
    "been",
    "being",
}


class SubtitleNormalizer:
    def __init__(self, options: NormalizeOptions | None = None, model: str = "en_core_web_sm") -> None:
        self.options = options or NormalizeOptions()
        self.segmenter = pysbd.Segmenter(language="en", clean=False, char_span=True)
        self.model = model
        self._nlp = None
        self._parse_cache: dict[tuple[str, ...], Doc] = {}

    def normalize(self, tokens: list[Token]) -> list[Cue]:
        spans = self.build_sentence_spans(tokens)
        groups = self.split_to_translation_groups(spans)
        return self.groups_to_cues(groups)

    def build_sentence_spans(self, tokens: list[Token]) -> list[list[Token]]:
        transcript, ranges = self.spaced_text_with_token_ranges(tokens)
        if not transcript.strip():
            return []

        spans: list[list[Token]] = []
        used = set()
        for sentence in self.segmenter.segment(transcript):
            group = []
            for index, start, end in ranges:
                if index in used:
                    continue
                if end > sentence.start and start < sentence.end:
                    group.append(tokens[index])
                    used.add(index)
            if clean_joined_text(group):
                spans.append(group)

        missing = [tokens[index] for index in range(len(tokens)) if index not in used]
        if missing:
            spans.extend(fallback_sentence_spans(missing))
        return spans or fallback_sentence_spans(tokens)

    def spaced_text_with_token_ranges(self, tokens: list[Token]) -> tuple[str, list[tuple[int, int, int]]]:
        parts = []
        ranges = []
        cursor = 0

        for index, token in enumerate(tokens):
            text = token.text.strip()
            if not text:
                continue
            if parts:
                parts.append(" ")
                cursor += 1
            start = cursor
            parts.append(text)
            cursor += len(text)
            ranges.append((index, start, cursor))

        return "".join(parts), ranges

    def split_to_translation_groups(self, spans: list[list[Token]]) -> list[list[Token]]:
        subtitles: list[list[Token]] = []
        for span in spans:
            for timed_span in self.split_long_gaps([span]):
                subtitles.extend(self.split_span_for_translation(timed_span))
        return subtitles

    def split_long_gaps(self, spans: list[list[Token]]) -> list[list[Token]]:
        refined: list[list[Token]] = []
        for span in spans:
            current: list[Token] = []
            for token in span:
                if (
                    current
                    and token.start - current[-1].start > self.options.sentence_gap_seconds
                    and len(current) >= 4
                ):
                    refined.append(current)
                    current = [token]
                else:
                    current.append(token)
            if current:
                refined.append(current)
        return refined

    def split_span_for_translation(self, tokens: list[Token]) -> list[list[Token]]:
        text = clean_joined_text(tokens)
        if len(text) <= self.options.max_chars:
            return [tokens]

        split_index = self.choose_punctuation_split_index(tokens)
        if split_index is None and len(text) > self.options.hard_max_chars:
            split_index = self.choose_linguistic_split_index(tokens)
        if split_index is None:
            return [tokens]

        return (
            self.split_span_for_translation(tokens[:split_index])
            + self.split_span_for_translation(tokens[split_index:])
        )

    def choose_punctuation_split_index(self, tokens: list[Token]) -> int | None:
        text = clean_joined_text(tokens)
        target = min(len(text) / 2, self.options.preferred_chars)

        for boundary_type in ("sentence", "clause"):
            candidates = []
            for split_index in range(1, len(tokens)):
                previous_text = tokens[split_index - 1].text.strip()
                if boundary_type == "sentence":
                    if not is_sentence_end(previous_text):
                        continue
                elif not is_clause_end(previous_text):
                    continue

                left = clean_joined_text(tokens[:split_index])
                right = clean_joined_text(tokens[split_index:])
                if len(left) < self.options.min_chars_before_split or len(right) < self.options.min_chars_before_split:
                    continue

                score = abs(len(left) - target)
                overflow = max(0, len(left) - self.options.hard_max_chars) + max(
                    0,
                    len(right) - self.options.hard_max_chars,
                )
                score += overflow * 10
                candidates.append((score, split_index))

            if candidates:
                return min(candidates)[1]

        return None

    def choose_linguistic_split_index(self, tokens: list[Token]) -> int | None:
        # DCMP、BBC、Netflix 等字幕规范都倾向于按自然语言边界断句，
        # 而不是为了视觉均衡强行居中。这里的输出是翻译底稿，所以会把
        # 长句切短，但仍避开名词短语、功能词附着结构、助动词/论元结构。
        words = [token.text.strip() for token in tokens if token.text.strip()]
        if len(words) < 2:
            return None

        text = " ".join(words)
        doc = self.parsed_doc_from_words(words)
        protected = protected_boundaries(doc)
        target = min(len(text) / 2, self.options.preferred_chars)
        candidates = []

        for split_index in range(1, len(tokens)):
            left = clean_joined_text(tokens[:split_index])
            right = clean_joined_text(tokens[split_index:])
            if len(left) < self.options.min_chars_before_split or len(right) < self.options.min_chars_before_split:
                continue
            if split_index in protected and not tokens[split_index - 1].text.strip().endswith((",", ";", ":")):
                continue

            score = self.boundary_score(doc, tokens, split_index, left, right, target)
            if score is not None:
                candidates.append((score, split_index))

        if not candidates:
            return None
        return min(candidates)[1]

    def parsed_doc_from_words(self, words: list[str]) -> Doc:
        key = tuple(words)
        if key in self._parse_cache:
            return self._parse_cache[key]

        nlp = self.get_nlp()
        doc = Doc(nlp.vocab, words=words)
        for _name, pipe in nlp.pipeline:
            doc = pipe(doc)

        self._parse_cache[key] = doc
        return doc

    def get_nlp(self):
        if self._nlp is None:
            try:
                self._nlp = spacy.load(self.model)
            except OSError as exc:
                raise RuntimeError(
                    f"需要 spaCy 模型 {self.model!r}。安装命令："
                    f"python -m spacy download {self.model}"
                ) from exc
        return self._nlp

    def boundary_score(
        self,
        doc: Doc,
        tokens: list[Token],
        split_index: int,
        left: str,
        right: str,
        target: float,
    ) -> float | None:
        prev = doc[split_index - 1]
        current = doc[split_index]
        prev_word = prev.text.lower().strip('"\'()[]')
        current_word = current.text.lower().strip('"\'()[]')

        if prev_word in WEAK_END_WORDS:
            return None
        if current_word in {"are", "is", "am", "was", "were", "be", "been", "being"}:
            return None
        if current.dep_ in {"pobj", "dobj", "attr", "acomp", "xcomp", "ccomp"} and prev.dep_ in {
            "prep",
            "aux",
            "cop",
        }:
            return None
        if current.dep_ in {"det", "amod", "aux", "neg"}:
            return None

        score = abs(len(left) - target)
        overflow = max(0, len(left) - self.options.max_chars) + max(0, len(right) - self.options.max_chars)
        score += overflow * 12

        if prev.text in {",", ";", ":"} or prev.text.rstrip().endswith((",", ";", ":")):
            score -= 90
        if current.lower_ in {"and", "but", "or", "because", "so", "although", "while", "when", "if"}:
            score -= 45
            if current.lower_ in {"and", "or"}:
                score += 30
        if current.pos_ == "ADP":
            score -= 20
        if current.dep_ in {"cc", "mark", "advcl", "relcl"}:
            score -= 30
        if current.dep_ == "prep" and current.head.i < current.i:
            score -= 10

        gap = tokens[split_index].start - tokens[split_index - 1].end
        if gap > 0.75:
            score -= 15

        return score

    def groups_to_cues(self, groups: list[list[Token]]) -> list[Cue]:
        cues = []
        previous_end = 0.0

        for group in groups:
            if not group:
                continue
            text = normalize_space(clean_joined_text(group).replace("\r", " ").replace("\n", " "))
            start = max(group[0].start, previous_end)
            end = max(group[-1].end, start + self.options.min_duration)
            previous_end = end
            cues.append(Cue(start=start, end=end, text=text))

        return cues


def normalize_space(text: str) -> str:
    text = text.replace("\u00a0", " ")
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s+([,.?!;:])", r"\1", text)
    text = re.sub(r"\[\s+__\s+\]", "[__]", text)
    text = re.sub(r"(\[__\])(?=[A-Z])", r"\1 ", text)
    text = re.sub(r"(\[__\]) (?=[A-Z])", r"\1. ", text)
    return text.strip()


def clean_joined_text(tokens: list[Token]) -> str:
    return normalize_space("".join(token.text for token in tokens))


def fallback_sentence_spans(tokens: list[Token]) -> list[list[Token]]:
    spans = []
    current = []
    for token in tokens:
        current.append(token)
        text = token.text.strip()
        if is_sentence_end(text):
            spans.append(current)
            current = []
    if current:
        spans.append(current)
    return spans


def is_sentence_end(text: str) -> bool:
    if not text:
        return False
    stripped = text.strip()
    if stripped in PROTECTED_ABBREVIATIONS:
        return False
    if re.fullmatch(r"\d+\.", stripped):
        return False
    return bool(re.search(r'[.?!]["\')\]]?$', stripped))


def is_clause_end(text: str) -> bool:
    if not text:
        return False
    return bool(re.search(r'[,;:]["\')\]]?$', text.strip()))


def protected_boundaries(doc: Doc) -> set[int]:
    protected = set()
    for chunk in doc.noun_chunks:
        for index in range(chunk.start + 1, chunk.end):
            protected.add(index)

    for token in doc:
        if token.i + 1 >= len(doc):
            continue
        next_token = doc[token.i + 1]
        if token.dep_ in {"det", "amod", "compound", "poss", "aux", "auxpass", "mark", "neg"}:
            protected.add(token.i + 1)
        if token.pos_ == "ADP":
            protected.add(token.i + 1)
        if token.lower_ == "out" and next_token.lower_ == "there":
            protected.add(token.i + 1)
        if token.lower_ in {"there", "as", "not", "just", "rather"}:
            protected.add(token.i + 1)
        if next_token.dep_ in {"pobj", "dobj", "attr", "acomp", "xcomp", "ccomp"} and token.dep_ in {
            "prep",
            "aux",
            "cop",
        }:
            protected.add(token.i + 1)
        if token.dep_ == "cc" and next_token.lower_ in {"as", "rather"}:
            protected.add(token.i + 1)

    return {point for point in protected if 0 < point < len(doc)}
