from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import yt_dlp


@dataclass(frozen=True)
class DownloadedSubtitle:
    video_id: str
    title: str
    language: str
    path: Path


def video_id_from_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.hostname in {"youtu.be", "www.youtu.be"}:
        return parsed.path.strip("/")
    if parsed.hostname and "youtube.com" in parsed.hostname:
        query_id = parse_qs(parsed.query).get("v", [""])[0]
        if query_id:
            return query_id
        match = re.search(r"/(?:shorts|embed)/([^/?#]+)", parsed.path)
        if match:
            return match.group(1)
    return url


def safe_filename(name: str, max_length: int = 120) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" .")
    return (cleaned or "video")[:max_length]


def download_json3_subtitle(url: str, output_dir: Path, language: str = "en") -> DownloadedSubtitle:
    output_dir.mkdir(parents=True, exist_ok=True)

    ydl_opts = {
        "skip_download": True,
        "quiet": True,
        "no_warnings": True,
        "writesubtitles": False,
        "writeautomaticsub": False,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)
        video_id = info["id"]
        title = info.get("title") or video_id
        subtitle_url = find_subtitle_url(info, language)

        response = ydl.urlopen(subtitle_url)
        body = response.read()

    path = output_dir / f"{safe_filename(title)} [{video_id}].{language}-orig.json3"
    path.write_bytes(body)
    validate_json3(path)
    return DownloadedSubtitle(video_id=video_id, title=title, language=language, path=path)


def find_subtitle_url(info: dict, language: str) -> str:
    tracks = []
    for source in ("subtitles", "automatic_captions"):
        for lang, entries in (info.get(source) or {}).items():
            if lang == language or lang.startswith(f"{language}-"):
                tracks.extend(entries)

    json3_tracks = [track for track in tracks if track.get("ext") == "json3" and track.get("url")]
    if json3_tracks:
        return json3_tracks[0]["url"]

    available = sorted((info.get("subtitles") or {}).keys() | (info.get("automatic_captions") or {}).keys())
    raise RuntimeError(
        f"找不到语言 {language!r} 的 json3 字幕轨。"
        f"可用语言：{', '.join(available) if available else '无'}"
    )


def validate_json3(path: Path) -> None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"下载到的字幕不是有效 json3：{path}") from exc
    if "events" not in data:
        raise RuntimeError(f"下载到的字幕没有 events 数组：{path}")
