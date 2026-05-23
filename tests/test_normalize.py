from subtitle_workflow.models import Token
from subtitle_workflow.normalize import NormalizeOptions, SubtitleNormalizer


class FakeToken:
    def __init__(self, text, dep_, pos_="NOUN", lower=None, head=None):
        self.text = text
        self.dep_ = dep_
        self.pos_ = pos_
        self.lower_ = lower or text.lower()
        self.i = 0
        self.head = head or self


def make_tokens(text: str) -> list[Token]:
    tokens = []
    time = 0.0
    for word in text.split():
        tokens.append(Token(start=time, end=time + 0.2, text=(" " if tokens else "") + word))
        time += 0.2
    return tokens


def test_generated_srt_cues_are_single_line():
    # 翻译底稿不做视觉换行，每条 cue 正文应保持单行。
    text = "This is a short sentence. This is another short sentence."
    normalizer = SubtitleNormalizer()
    normalizer.get_nlp = lambda: None
    cues = normalizer.normalize(make_tokens(text))

    assert len(cues) == 2
    assert all("\n" not in cue.text for cue in cues)


def test_linguistic_split_does_not_break_there_are_or_visual_novels():
    # 长句拆分不能切开常见语法结构，例如 there are 和 visual novels。
    text = (
        "They are a very simple and accessible medium and as such there are thousands and thousands "
        "of visual novels out there and it's a lot more productive to think of them not as just "
        "video games but rather as a creative medium in their own right in the same vein as things "
        "like you know movies, TV shows, books and video games because this way it becomes a lot "
        "more clear what makes them distinct as a medium."
    )
    normalizer = SubtitleNormalizer(NormalizeOptions(max_chars=190))
    cues = normalizer.normalize(make_tokens(text))
    cue_texts = [cue.text for cue in cues]

    assert not any(cue.endswith("there") for cue in cue_texts)
    assert not any(cue.endswith("visual") for cue in cue_texts)
    assert not any(cue.startswith("are ") for cue in cue_texts)
    assert not any(cue.startswith("novels ") for cue in cue_texts)
    assert any("visual novels" in cue for cue in cue_texts)
