# Lessons in Love / AiNiee 术语准备

这些文件为 AiNiee + DeepSeek 翻译字幕准备。目标是把 Lessons in Love 本作内的人名、地名、系统名稳定保留英文，同时让外部作品名、作者名、平台名按中文语境采用通行译名或自然译法。

## 文件

- `ainiee_prompt_dictionary_lessons_in_love.json`：AI 术语表，字段为 `src` / `dst` / `info`。Lessons in Love 本作词多数保持英文；外部作品和通用术语给推荐中文译法。
- `ainiee_exclusion_list_lessons_in_love.json`：AI 禁翻表，字段为 `markers` / `info` / `regex`，格式与 AiNiee 自带“导出_禁翻表.json”一致。只用于 Lessons in Love 本作内部专名和少量必须保留的格式。
- `ainiee_config_fragment_lessons_in_love.json`：可参考合并到 AiNiee `Resource/config.json` 的配置片段。已关闭译前替换；建议优先用软件界面导入，不要直接覆盖整个 config。
- CSV 文件：同内容的表格版本，便于人工检查和编辑。

## AiNiee 使用建议

1. 在 AiNiee 中打开“术语表”，导入 `ainiee_prompt_dictionary_lessons_in_love.json`。
2. 打开“禁翻表”，导入 `ainiee_exclusion_list_lessons_in_love.json`。
3. 不要启用“译前替换”。当前使用的 `output/lessons.translation-ready.asr-corrected.final.srt` 已经完成错听修正。
4. 确认“术语表”、“禁翻表”开关已启用。
5. 使用 DeepSeek 翻译时，建议打开术语检查；翻译后用 AiNiee 的术语检查扫一遍。

不要直接用 `ainiee_config_fragment_lessons_in_love.json` 覆盖整个 `D:\Programs\AiNiee\Resource\config.json`。这个文件只是方便对照字段；优先使用 AiNiee 界面导入。

如果从项目目录选择文件不方便，已经额外复制到 `D:\Programs\AiNiee\导入_术语表_Lessons_in_Love.json` 和 `D:\Programs\AiNiee\导入_禁翻表_Lessons_in_Love.json`，可直接在 AiNiee 导入。

译前替换已从干净资源中移除。只有在重新从原始未修正英文字幕翻译时，才需要另行准备译前替换。

## 策略

- Lessons in Love 本作内角色名、地点名、系统名：保持英文，例如 `Ami`、`Maya`、`Sensei`、`Kumon-mi`、`Happy Events`。
- 外部作品/角色/作者：不放入禁翻表，放入术语表给通行中文译名，例如 `Saya no Uta` -> `《沙耶之歌》`、`MiSide` -> `《米塔》`、`Doki Doki Literature Club!` -> `《心跳文学部！》`、`Monika` -> `莫妮卡`。
- 外部平台名：不强制禁翻；术语表给推荐写法，例如 `SubscribeStar`、`Patreon`、`Ko-fi` 通常保留原文。
- `Sensei`：作为 Lessons in Love 主角称呼保持 `Sensei`，不要译成“老师”，避免和普通 teacher 混淆。
- `Kumon-mi`：保持 `Kumon-mi`。字幕中的 `Kuman Mi`、`Kumani`、`Kuman Mei` 按 ASR 误识别处理。
- `Ammy`、`Amy`、`Chica`、`Ayanne`：按字幕 ASR 误识别处理，分别规范为 `Ami`、`Ami`、`Chika`、`Ayane`。
- `Sori`：字幕上下文为 DDLC 的 “cheerful childhood friend / character file”，译前规范为 `Sayori`，术语表建议译为 `纱世里`。
- `Dokyoki Literature Club`、`Doyoki Literature Club`、`Deltaroon`、`Kidopet` 等错听已经写入最终英文 SRT；本资源只负责翻译阶段术语约束。
- `visual novel`、`dating sim`、`meta horror` 等通用类型词不放入禁翻表，只在术语表中给推荐译法，避免中文译文生硬。
- 字幕 ASR 误识别如 `Celabus`、`Celibus`、`Selus`、`syllabus` 已在最终英文 SRT 中修正为 `Selebus`。

## 来源

- AiNiee 本地 `Resource/config.json` 与 `Resource/Localization/TableSettings.json`：确认配置键为 `prompt_dictionary_data`、`exclusion_list_data`、`pre_translation_data`，术语表界面为原文/译文/描述，禁翻表界面为标记符/备注/正则，译前替换会在翻译开始前从上到下依次替换。
- AiNiee Wiki：术语表条目会按当前文本命中后注入提示，禁翻表用于保持特殊词和模式。
- Lessons in Love Wiki：主页面、Main Cast、Side Cast、角色页面。
- 当前视频最终英文字幕文本：补充实际出现的作品/平台名和翻译阶段术语。

参考链接：

- AiNiee 术语表说明：https://github-wiki-see.page/m/NEKOparapa/AiNiee/wiki/%E8%A1%A8%E6%A0%BC%E2%80%90AI%E6%9C%AF%E8%AF%AD%E8%A1%A8%E4%BB%8B%E7%BB%8D
- AiNiee 禁翻表说明：https://github-wiki-see.page/m/NEKOparapa/AiNiee/wiki/%E8%A1%A8%E6%A0%BC%E2%80%90AI%E7%A6%81%E7%BF%BB%E8%A1%A8%E4%BB%8B%E7%BB%8D
- Lessons in Love 主页面：https://www.lessonsinlove.wiki/index.php?title=Lessons_In_Love
- Lessons in Love Main Cast：https://lessonsinlove.wiki/index.php?title=Main_Cast
- Lessons in Love Side Cast：https://lessonsinlove.wiki/index.php?title=Category%3ASide_Cast
- Lessons in Love Characters 分类：https://lessonsinlove.wiki/index.php?title=Category%3ACharacters

条目数：术语表 214 条；禁翻表 117 条；译前替换 0 条。
