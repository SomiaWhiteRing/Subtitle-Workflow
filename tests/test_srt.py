from subtitle_workflow.inspect import inspect_srt
from subtitle_workflow.models import Cue
from subtitle_workflow.srt import format_srt_time, write_srt


def test_format_srt_time():
    # SRT 时间戳需要固定为 HH:MM:SS,mmm。
    assert format_srt_time(3723.456) == "01:02:03,456"


def test_write_and_inspect_srt(tmp_path):
    # 写出的 SRT 应能被检查器识别为单行正文、时间顺序正常。
    path = tmp_path / "sample.srt"
    path.write_text(write_srt([Cue(0.08, 1.2, "One line only.")]), encoding="utf-8")

    report = inspect_srt(path)

    assert report.cue_count == 1
    assert report.max_chars == len("One line only.")
    assert report.multiline_blocks == 0
    assert report.time_order_issues == 0
