---
name: video-assembler
description: 当用户需要将生成的视频片段与字幕文件合并为最终成品时触发。使用 ffmpeg 将 SRT/ASS 字幕烧录到视频帧中，输出带字幕的最终视频文件。支持样式配置，保持原始视频的分辨率和帧率。
---

# video-assembler

## 何时使用

- "把字幕烧录到视频里"
- "合并视频和字幕"
- "生成最终成片"
- "ffmpeg 字幕合成"
- 检测到视频片段和字幕文件均已就绪

## 快速判断

- 适用于：需要将视频片段 + SRT/ASS 字幕合并为最终视频
- 适用于：需要调整字幕样式（字体、大小、颜色、位置）
- 不适用于：视频片段未生成（应先完成 libtv-adapter 或 wan27-adapter）
- 不适用于：字幕文件未生成（应先完成 dialogue-prep）
- 关键约束：输出视频保持原始分辨率和帧率；SRT 强制 UTF-8 编码

## 创建流程

### 第 1 步：确认输入完整

1. 读取 `assets/<project-id>/raw/videos/<文件名>.mp4`（各平台生成的原始视频片段）
2. 读取 `assets/<project-id>/subtitles/<文件名>.srt`（字幕文件）
3. 读取 `config.yaml` 中的 subtitle.default_style（字幕样式配置）
4. 确认视频和字幕文件均存在

### 第 2 步：字幕编码检查

1. 检查字幕文件编码是否为 UTF-8
2. 若非 UTF-8，使用 `iconv` 或 Python 转换
3. 记录编码转换日志

### 第 3 步：组装 ffmpeg 命令

**基础命令（SRT + force_style）：**
```bash
ffmpeg -i input.mp4 -vf "subtitles=subtitle.srt:force_style='FontName=Microsoft YaHei,FontSize=24,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=2,Shadow=0,Alignment=2,MarginV=30'" -c:a copy output.mp4
```

**ASS 样式模式（若使用 ASS 文件）：**
```bash
ffmpeg -i input.mp4 -vf "ass=subtitle.ass" -c:a copy output.mp4
```

### 第 4 步：执行烧录

1. 调用 ffmpeg 执行字幕烧录
2. 记录处理日志（命令、参数、耗时、输入输出文件大小）
3. 保存最终视频到 `assets/<project-id>/assembled/videos/final_ep<编号>_<project-id>.mp4`
4. 调用 `scripts/asset-manager.py register` 登记成片资产到 `assets/<project-id>/meta.json`

### 第 5 步：质量检查

- [ ] 最终视频可正常播放
- [ ] 字幕清晰可读，无乱码
- [ ] 字幕位置不遮挡关键画面内容
- [ ] 输出视频分辨率与原始视频一致
- [ ] 输出视频帧率与原始视频一致
- [ ] 烧录过程日志完整记录

## 输出文件

- `assets/<project-id>/assembled/videos/final_ep<编号>_<project-id>.mp4`
- `assets/<project-id>/meta.json`（更新登记）
- `logs/video-assembler/<project-id>_ep<编号>.log`

## 错误码

| 错误码 | 含义 | 触发场景 | 处理建议 |
|--------|------|---------|---------|
| VA001 | 视频输入缺失 | 视频片段不存在 | 提示先完成平台适配 |
| VA002 | 字幕输入缺失 | 字幕文件不存在 | 提示先完成 dialogue-prep |
| VA003 | 字幕编码错误 | SRT 非 UTF-8 编码 | 转换编码后重试 |
| VA004 | ffmpeg 执行失败 | 命令返回非 0 | 检查日志，排查参数错误 |
| VA005 | 输出视频损坏 | 最终视频无法播放 | 检查输入文件完整性 |

## 交付要求

完成视频组装后，至少汇报：

- 输入视频文件路径
- 输入字幕文件路径
- 使用的字幕样式配置
- 输出最终视频路径
- 视频分辨率、帧率、时长
- 烧录处理日志路径
- 最终成品就绪

## 渐进披露指引

详细资料请按需读取：
- **ffmpeg 参数参考**：`references/ffmpeg-params.md`
- **评估样例**：`evals/evals.json`
