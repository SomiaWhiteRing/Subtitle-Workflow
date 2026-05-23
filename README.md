# Subtitle Workflow

一个用于把 YouTube 字幕整理成“适合中文翻译”的 SRT 的 Python 命令行工具。

这个项目的目标不是做播放器显示用字幕，而是做翻译底稿。它会避开 YouTube 自动字幕下载出来的滚动窗口式 SRT，改为下载 `json3` 字幕轨，重建逐词时间轴，然后输出正文保持单行、按句子或高置信语言边界切分的 SRT。

## 为什么需要它

YouTube 自动字幕直接下载成 SRT 时，经常会在直播字幕窗口滚动的位置断开，例如：

```text
there
are thousands...
```

这类断法对翻译很不友好。本项目采用：

- `yt-dlp`：查找并下载 YouTube 的 `json3` 字幕轨。
- `PySBD`：做基于规则的英文句子边界识别。
- `spaCy`：做词性、依存句法和名词短语识别。
- SRT 输出：每条 cue 的正文保持单行，不做视觉换行。

长句只有在超过设定字符数时才会拆分。拆分时会避开名词短语、功能词附着结构、助动词/论元结构，以及冠词、介词、系动词等弱结尾。

整体原则与 DCMP、BBC、Netflix 等字幕规范中的通用思路一致：优先选择自然语言边界，不为了视觉均衡切坏语法结构。

## 安装

```powershell
cd "C:\Users\旻\Documents\GitHub\Subtitle Workflow"
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
python -m pip install -e .[dev]
python -m spacy download en_core_web_sm
```

如果 PowerShell 阻止激活虚拟环境，可以先运行：

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 一步处理 YouTube 视频

```powershell
subtitle-workflow youtube "https://www.youtube.com/watch?v=kdDmDXxGH2U" --language en --output-dir output
```

会生成：

- `output/<标题> [视频ID].en-orig.json3`
- `output/<标题> [视频ID].translation-ready.srt`

## 处理已有 json3 字幕

```powershell
subtitle-workflow normalize "path\to\caption.en-orig.json3" -o "path\to\translation-ready.srt"
```

适合在已经下载过字幕后，重新调整分句参数并生成 SRT。

## 检查 SRT

```powershell
subtitle-workflow inspect "path\to\translation-ready.srt"
```

检查结果包括 cue 数量、最长 cue 字符数、多行正文数量，以及时间顺序问题。

## 常用参数

```powershell
subtitle-workflow normalize caption.json3 `
  --max-chars 190 `
  --preferred-chars 160 `
  --min-chars-before-split 55
```

默认参数偏向翻译底稿：

- `--max-chars 190`：只有 cue 过长时才拆。
- `--preferred-chars 160`：长句选择断点时的目标长度。
- `--min-chars-before-split 55`：避免拆出过短碎片。
- 不在 cue 内做视觉换行。

## 当前限制

- 语言学分句策略目前主要面向英文字幕。
- `youtube` 命令依赖 YouTube 暴露 `json3` 字幕轨。
- 自动字幕本身可能有识别错误；本工具处理的是时间轴和文本分组，不负责修正 ASR 内容。

## 开发

```powershell
python -m pytest
```
