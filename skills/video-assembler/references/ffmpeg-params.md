# ffmpeg 字幕烧录参数参考

> 版本: v1.0.0 | 日期: 2026-04-19

---

## 一、SRT + force_style 模式

### 基础命令

```bash
ffmpeg -i input.mp4 -vf "subtitles=subtitle.srt:force_style='FontName=Microsoft YaHei,FontSize=24,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=2,Shadow=0,Alignment=2,MarginV=30'" -c:a copy output.mp4
```

### force_style 参数大全

| 参数 | 说明 | 默认值 | 常用值 |
|------|------|--------|--------|
| FontName | 字体名称 | Arial | Microsoft YaHei, Noto Sans CJK SC |
| FontSize | 字体大小 | 24 | 20-32 |
| PrimaryColour | 主色（BGRA） | &H00FFFFFF | &H00FFFFFF（白） |
| SecondaryColour | 次色（BGRA） | &H000000FF | &H000000FF |
| OutlineColour | 描边色（BGRA） | &H00000000 | &H00000000（黑） |
| BackColour | 背景色（BGRA） | &H00000000 | &H00000000 |
| Bold | 粗体 | 0 | 0/1 |
| Italic | 斜体 | 0 | 0/1 |
| Underline | 下划线 | 0 | 0/1 |
| StrikeOut | 删除线 | 0 | 0/1 |
| ScaleX | 水平缩放 | 100 | 100 |
| ScaleY | 垂直缩放 | 100 | 100 |
| Spacing | 字间距 | 0 | 0 |
| Angle | 旋转角度 | 0 | 0 |
| BorderStyle | 边框样式 | 1 | 1（描边）/ 3（背景框） |
| Outline | 描边宽度 | 2 | 1-3 |
| Shadow | 阴影深度 | 0 | 0-2 |
| Alignment | 对齐方式 | 2 | 2（底部居中） |
| MarginL | 左边距 | 10 | 10 |
| MarginR | 右边距 | 10 | 10 |
| MarginV | 垂直边距 | 30 | 20-50 |

### Alignment 值含义

```
7 8 9
4 5 6
1 2 3
```

- 2 = 底部居中（竖屏短剧推荐）
- 5 = 画面正中

---

## 二、ASS 模式

```bash
ffmpeg -i input.mp4 -vf "ass=subtitle.ass" -c:a copy output.mp4
```

ASS 文件中定义样式，无需 force_style。

---

## 三、竖屏短剧特殊优化

### 字幕位置

竖屏（9:16）中人物通常居中偏上，字幕应放在底部 1/4 处：

```bash
MarginV=50  # 增加底部边距，避免遮挡人物
```

### 字体大小

竖屏宽度较窄，字体不宜过大：

```bash
FontSize=22  # 比横屏稍小
```

### 描边优化

竖屏压缩后字幕可能模糊，适当增加描边：

```bash
Outline=2.5
```

---

## 四、常见错误处理

| 错误 | 原因 | 解决 |
|------|------|------|
| `Subtitle codec not found` | ffmpeg 未编译字幕支持 | 使用本项目的 ffmpeg（已编译完整支持） |
| `Invalid UTF-8` | SRT 编码错误 | 强制 UTF-8 编码 |
| `subtitles filter needs path` | 字幕文件路径含特殊字符 | 使用绝对路径或转义 |
| 字幕不显示 | 字幕流时间戳与视频不匹配 | 检查 SRT 时间戳范围 |
