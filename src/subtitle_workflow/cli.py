from __future__ import annotations

import argparse
from pathlib import Path

from .inspect import inspect_srt
from .json3 import load_json3
from .models import Cue, Token
from .normalize import NormalizeOptions, SubtitleNormalizer
from .srt import read_srt, write_srt
from .youtube import download_json3_subtitle, safe_filename


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="subtitle-workflow",
        description="下载 YouTube 字幕，并整理成适合翻译的 SRT。",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    youtube = subparsers.add_parser("youtube", help="下载 YouTube json3 字幕并生成 SRT。")
    youtube.add_argument("url", help="YouTube 视频 URL 或 ID。")
    youtube.add_argument("-l", "--language", default="en", help="字幕语言，默认：en。")
    youtube.add_argument("-o", "--output-dir", type=Path, default=Path("output"), help="输出目录。")
    add_normalize_options(youtube)
    youtube.set_defaults(func=run_youtube)

    normalize = subparsers.add_parser("normalize", help="从已有 YouTube json3 文件生成 SRT。")
    normalize.add_argument("json3", type=Path, help="输入 .json3 文件。")
    normalize.add_argument("-o", "--output", type=Path, help="输出 .srt 路径。")
    add_normalize_options(normalize)
    normalize.set_defaults(func=run_normalize)

    resegment = subparsers.add_parser("resegment-srt", help="把已有英文 SRT 按当前规则重新切短。")
    resegment.add_argument("srt", type=Path, help="输入 .srt 文件。")
    resegment.add_argument("-o", "--output", type=Path, help="输出 .srt 路径。")
    add_normalize_options(resegment)
    resegment.set_defaults(func=run_resegment_srt)

    inspect_cmd = subparsers.add_parser("inspect", help="检查生成后的 SRT。")
    inspect_cmd.add_argument("srt", type=Path, help="要检查的 SRT 文件。")
    inspect_cmd.set_defaults(func=run_inspect)

    return parser


def add_normalize_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--preferred-chars", type=int, default=72, help="长 cue 选择断点时的目标长度。")
    parser.add_argument("--max-chars", type=int, default=96, help="超过该长度后才进行语言学拆分。")
    parser.add_argument("--hard-max-chars", type=int, default=140, help="没有合适标点断点时才使用的硬长度上限。")
    parser.add_argument("--min-chars-before-split", type=int, default=28, help="断点两侧保留的最少字符数。")
    parser.add_argument("--min-duration", type=float, default=0.9, help="cue 最短持续时间，单位秒。")
    parser.add_argument("--sentence-gap-seconds", type=float, default=1.7, help="可用于拆分句子的语音停顿秒数。")
    parser.add_argument("--spacy-model", default="en_core_web_sm", help="spaCy 英文模型名称。")


def run_youtube(args: argparse.Namespace) -> int:
    downloaded = download_json3_subtitle(args.url, args.output_dir, args.language)
    srt_path = args.output_dir / f"{safe_filename(downloaded.title)} [{downloaded.video_id}].translation-ready.srt"
    write_normalized_srt(downloaded.path, srt_path, args)
    print(f"json3: {downloaded.path}")
    print(f"srt:   {srt_path}")
    return 0


def run_normalize(args: argparse.Namespace) -> int:
    output = args.output
    if output is None:
        output = args.json3.with_name(args.json3.name.replace(".json3", ".translation-ready.srt"))
    write_normalized_srt(args.json3, output, args)
    print(f"srt: {output}")
    return 0


def run_resegment_srt(args: argparse.Namespace) -> int:
    output = args.output
    if output is None:
        output = args.srt.with_name(args.srt.stem + ".short.srt")
    options = build_resegment_options(args)
    normalizer = SubtitleNormalizer(options, model=args.spacy_model)
    cues = read_srt(args.srt)
    normalized = []
    for cue in cues:
        normalized.extend(normalizer.normalize(cue_to_tokens(cue)))
    normalized = prevent_overlaps(normalized)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(write_srt(normalized), encoding="utf-8")
    print(f"srt: {output}")
    return 0


def write_normalized_srt(json3_path: Path, srt_path: Path, args: argparse.Namespace) -> None:
    options = build_normalize_options(args)
    tokens = load_json3(json3_path)
    cues = SubtitleNormalizer(options, model=args.spacy_model).normalize(tokens)
    srt_path.parent.mkdir(parents=True, exist_ok=True)
    srt_path.write_text(write_srt(cues), encoding="utf-8")


def build_normalize_options(args: argparse.Namespace) -> NormalizeOptions:
    return NormalizeOptions(
        preferred_chars=args.preferred_chars,
        max_chars=args.max_chars,
        hard_max_chars=args.hard_max_chars,
        min_chars_before_split=args.min_chars_before_split,
        min_duration=args.min_duration,
        sentence_gap_seconds=args.sentence_gap_seconds,
    )


def build_resegment_options(args: argparse.Namespace) -> NormalizeOptions:
    return NormalizeOptions(
        preferred_chars=args.preferred_chars,
        max_chars=args.max_chars,
        hard_max_chars=args.hard_max_chars,
        min_chars_before_split=args.min_chars_before_split,
        min_duration=0.0,
        sentence_gap_seconds=args.sentence_gap_seconds,
    )


def cue_to_tokens(cue: Cue) -> list[Token]:
    words = cue.text.split()
    if not words:
        return []

    weights = [max(len(word), 1) for word in words]
    total = sum(weights)
    elapsed = 0
    tokens = []
    for index, word in enumerate(words):
        start = cue.start + (cue.end - cue.start) * elapsed / total
        elapsed += weights[index]
        end = cue.start + (cue.end - cue.start) * elapsed / total
        prefix = " " if index else ""
        tokens.append(Token(start=start, end=end, text=prefix + word))
    return tokens


def prevent_overlaps(cues: list[Cue]) -> list[Cue]:
    fixed: list[Cue] = []
    for cue in sorted(cues, key=lambda item: (item.start, item.end)):
        start = cue.start
        if fixed and start < fixed[-1].end:
            start = fixed[-1].end
        end = max(cue.end, start)
        fixed.append(Cue(start=start, end=end, text=cue.text))
    return fixed


def run_inspect(args: argparse.Namespace) -> int:
    report = inspect_srt(args.srt)
    print(f"cue_count: {report.cue_count}")
    print(f"max_chars: {report.max_chars}")
    print(f"multiline_blocks: {report.multiline_blocks}")
    print(f"time_order_issues: {report.time_order_issues}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
