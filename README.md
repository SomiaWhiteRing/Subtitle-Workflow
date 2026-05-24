# Subtitle Workflow

一个用于把 YouTube 字幕整理成“适合中文翻译”的 SRT，并辅助制作双语硬字幕的工作流。

这个项目的核心目标是做翻译底稿，而不是直接生成播放器显示用字幕。它会避开 YouTube 自动字幕下载出来的滚动窗口式 SRT，改为下载 `json3` 字幕轨，重建逐词时间轴，然后输出正文保持单行、优先按句号和逗号等自然语言边界切分的 SRT。

后续流程可以在翻译完成后，把英文与中文整理成 ASS 双语字幕，再用 `ffmpeg`/`libass` 硬嵌进视频。硬嵌流程强调固定字号、逐条处理极端长句，而不是为了少数超长字幕缩小整片字号。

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

## 推荐流水线

1. 下载或准备英文 `json3` 字幕。
2. 用本工具生成适合翻译的英文 SRT。
3. 人工或借助翻译工具修正 ASR 错听、标点和术语。
4. 必要时用 `resegment-srt` 在修正文案基础上重新切分英文 cue。
5. 将英文 SRT 送入翻译工具，得到时间轴一致的中文字幕。
6. 检查中英文 cue 数量、时间轴和超长行。
7. 生成 ASS 双语字幕，并用 `ffmpeg` 硬嵌。

经验上，先把英文断句做对，再翻译成中文，比翻译后再修分段更稳定。中文对断句位置更敏感，英文里只是略长的半句，翻译后可能会变成很别扭的中文断裂。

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
subtitle-workflow youtube "https://www.youtube.com/watch?v=<video-id>" --language en --output-dir output
```

会生成：

- `output/<标题> [视频ID].en-orig.json3`
- `output/<标题> [视频ID].translation-ready.srt`

## 处理已有 json3 字幕

```powershell
subtitle-workflow normalize "path\to\caption.en-orig.json3" -o "path\to\translation-ready.srt"
```

适合在已经下载过字幕后，重新调整分句参数并生成 SRT。

如果已经有人工修正过的字幕文本，优先保留原始时间轴，再重新生成 SRT。这样可以把 ASR 错听修正和断句优化分开处理：文本修正负责“说了什么”，本工具负责“在哪里切 cue”。

## 重切已有英文 SRT

```powershell
subtitle-workflow resegment-srt "path\to\english.srt" -o "path\to\english.short.srt"
```

适合在已经完成错听修正后，只想把英文 cue 重新切短。这个命令会保留原有文字，只在每条原 cue 内按当前语言学规则重切，并按词长比例估算新时间点；不会跨原 cue 重新合并文本。

如果希望尽量减少硬截断，可以调大长度参数，让工具优先按句号、问号、感叹号、逗号、分号等标点边界拆分。只有在没有合适标点且文本超过硬上限时，才退回语言学断点。

## 检查 SRT

```powershell
subtitle-workflow inspect "path\to\translation-ready.srt"
```

检查结果包括 cue 数量、最长 cue 字符数、多行正文数量，以及时间顺序问题。

翻译前后建议分别检查一次。双语硬嵌前，中英文 SRT 应满足：

- cue 数量一致。
- 每条 cue 的开始和结束时间一致或只存在毫秒级误差。
- 中文正文没有手工换行。
- 占位符、专名、数字等不会在翻译中丢失。

## 双语硬字幕

硬嵌双语字幕建议使用 ASS，而不是直接使用 SRT。SRT 很难可靠控制“中文不换行、英文单行优先、两种语言分层、固定字号、描边阴影、逐条字号覆盖”等细节。

推荐布局：

- 中文在上，英文在下。
- 中文禁止自动换行，使用 `{\q2}`。
- 英文默认也保持单行；只有确实需要时才人工换行或逐条降字号。
- 中文和英文分别用独立 ASS style，便于设置不同字号、颜色、边距和描边。
- `PlayResX/PlayResY` 固定为目标视频分辨率，例如 1080p 使用 `1920x1080`。

示例样式：

```ass
[Script Info]
ScriptType: v4.00+
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709
PlayResX: 1920
PlayResY: 1080

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: ZH,DengXian,56,&H00FFFFFF,&H00FFFFFF,&H00000000,&H99000000,-1,0,0,0,100,100,0,0,1,4.6,0.8,2,40,40,108,1
Style: EN,DengXian,38,&H00E6E6E6,&H00E6E6E6,&H00000000,&H99000000,-1,0,0,0,100,100,0,0,1,3.6,0.7,2,40,40,44,1
```

ASS 事件示例：

```ass
Dialogue: 0,0:00:01.00,0:00:04.00,EN,,0,0,0,,{\q2}English subtitle text.
Dialogue: 1,0:00:01.00,0:00:04.00,ZH,,0,0,0,,{\q2}中文字幕文本。
```

## 自动字号策略

不要为了极少数超长字幕把整片字号调小。更好的做法是：

1. 选择常规字幕看起来舒服的基础字号。
2. 用 `ffmpeg` 的 `ass` + `bbox` 在黑底上测量真实渲染宽度。
3. 找到基础字号下“最短越界文本”的长度，把阈值设为它的长度减一。
4. 只有超过阈值的字幕才参与降字号。
5. 对超阈值字幕逐条测试较小字号，选择不越界的最大字号。
6. 在该条 ASS 事件前加 `{\fsN}`，而不是修改全局 style。

例如：

```ass
Dialogue: 1,0:10:00.00,0:10:05.00,ZH,,0,0,0,,{\q2\fs42}这是一条过长但仍需要保持单行的中文字幕。
```

字体会显著影响宽度。更换字体、字号、描边、左右边距或分辨率后，都应该重新测量阈值。常见经验：

- 中文通常比英文更需要禁止换行，因为中文换行位置会直接破坏语义节奏。
- 英文应“单行优先”，不要把允许两行误用成主动拆两行。
- 长句降字号是兜底，不是主要排版手段；如果少数句子需要降得过小，优先考虑压缩译文。
- 字幕描边比阴影更重要，复杂背景上应保证描边足够厚。
- 做硬字幕前抽取几张高压力帧检查：最长中文、最长英文、复杂 UI 背景、黑底或高亮背景。

## 硬嵌视频

使用 `ffmpeg` 的 `ass` 滤镜硬嵌：

```powershell
ffmpeg -i "path\to\input.mp4" `
  -vf "ass=filename='path/to/bilingual.ass'" `
  -c:v libx264 -crf 18 -preset medium `
  -c:a copy `
  "path\to\output.bilingual.mp4"
```

如果机器有 NVIDIA 显卡，可以把编码交给 NVENC：

```powershell
ffmpeg -i "path\to\input.mp4" `
  -vf "ass=filename='path/to/bilingual.ass'" `
  -c:v h264_nvenc -preset p5 -tune hq -rc vbr -cq 19 -b:v 0 `
  -spatial-aq 1 -aq-strength 8 -bf 3 -b_ref_mode middle `
  -pix_fmt yuv420p -c:a copy -movflags +faststart `
  "path\to\output.bilingual.mp4"
```

注意：`ass/libass` 字幕绘制本身通常仍在 CPU 上完成。硬件编码可以显著减少最终编码时间，但强行使用硬件解码不一定更快，因为字幕滤镜往往需要 CPU 帧；是否启用硬解应以实际测速为准。

## 常用参数

```powershell
subtitle-workflow normalize caption.json3 `
  --max-chars 96 `
  --preferred-chars 72 `
  --min-chars-before-split 28
```

默认参数偏向较短的翻译底稿：

- `--max-chars 96`：超过该长度后进行语言学拆分。
- `--preferred-chars 72`：长句选择断点时的目标长度。
- `--min-chars-before-split 28`：避免拆出过短碎片。
- 不在 cue 内做视觉换行。

如果要生成更接近整句的长翻译底稿，可以手动调大这些参数，例如 `--max-chars 190 --preferred-chars 160 --min-chars-before-split 55`。

## 当前限制

- 语言学分句策略目前主要面向英文字幕。
- `youtube` 命令依赖 YouTube 暴露 `json3` 字幕轨。
- 自动字幕本身可能有识别错误；本工具处理的是时间轴和文本分组，不负责修正 ASR 内容。
- 双语 ASS 生成和自动字号测量目前是工作流步骤，还没有封装成稳定 CLI 子命令。

## 开发

```powershell
python -m pytest
```
