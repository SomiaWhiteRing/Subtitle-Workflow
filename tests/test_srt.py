from subtitle_workflow.inspect import inspect_srt
from subtitle_workflow.models import Cue
from subtitle_workflow.srt import format_srt_time, parse_srt_time, read_srt, write_srt


def test_format_srt_time():
    # SRT 时间戳需要固定为 HH:MM:SS,mmm。
    assert format_srt_time(3723.456) == "01:02:03,456"
    assert parse_srt_time("01:02:03,456") == 3723.456


def test_write_and_inspect_srt(tmp_path):
    # 写出的 SRT 应能被检查器识别为单行正文、时间顺序正常。
    path = tmp_path / "sample.srt"
    path.write_text(write_srt([Cue(0.08, 1.2, "One line only.")]), encoding="utf-8")

    report = inspect_srt(path)

    assert report.cue_count == 1
    assert report.max_chars == len("One line only.")
    assert report.multiline_blocks == 0
    assert report.time_order_issues == 0


def test_read_srt_accepts_multiline_text(tmp_path):
    # 读取旧 SRT 时允许正文多行，重写时再压回单行，便于重切已有文件。
    path = tmp_path / "sample.srt"
    path.write_text("1\n00:00:00,080 --> 00:00:01,200\nOne line\ncontinued.\n", encoding="utf-8")

    cues = read_srt(path)

    assert cues == [Cue(0.08, 1.2, "One line continued.")]
