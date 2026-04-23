# 字幕样式规范

> 版本: v1.0.0 | 日期: 2026-04-19

---

## 一、SRT 格式规范

### 标准结构

```
序号
起始时间 --> 结束时间
字幕文本（可多行）

空行
```

### 时间戳格式

```
HH:MM:SS,mmm --> HH:MM:SS,mmm
```

- HH：小时（00-99）
- MM：分钟（00-59）
- SS：秒（00-59）
- mmm：毫秒（000-999）
- 分隔符：逗号（,）

### 编码要求

- **强制 UTF-8 编码**
- 文件末尾留一个空行
- 每段字幕之间用一个空行分隔

---

## 二、ASS 与 SRT 对比

| 特性 | SRT | ASS |
|------|-----|-----|
| 格式复杂度 | 简单 | 复杂 |
| 样式控制 | 无（靠 ffmpeg force_style） | 内置样式系统 |
| 位置控制 | 无 | 精确位置 |
| 特效支持 | 无 | 动画、特效 |
| 短剧适用性 | ✅ 推荐 | ⚠️ 复杂度过高 |

**本项目决策**：优先使用 SRT + ffmpeg `force_style` 参数控制样式。

---

## 三、ffmpeg 字幕样式参数

```bash
ffmpeg -i input.mp4 -vf "subtitles=subtitle.srt:force_style='FontName=Microsoft YaHei,FontSize=24,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=2,Alignment=2'" -c:a copy output.mp4
```

### 常用 force_style 参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| FontName | 字体名称 | Arial |
| FontSize | 字体大小 | 24 |
| PrimaryColour | 主色（BGR 格式） | &H00FFFFFF（白色） |
| OutlineColour | 描边色（BGR 格式） | &H00000000（黑色） |
| Outline | 描边宽度 | 2 |
| Shadow | 阴影深度 | 0 |
| Alignment | 对齐方式（1-9） | 2（底部居中） |
| MarginV | 垂直边距 | 30 |

### Alignment 值含义

```
7 8 9
4 5 6
1 2 3
```

- 2 = 底部居中（竖屏短剧推荐）
- 5 = 画面正中（特殊效果）

---

## 四、竖屏短剧字幕特殊考量

### 位置
- 字幕放在画面底部 1/4 处
- 避免遮挡人物面部（竖屏人物通常居中偏上）

### 字数控制
- 每行不超过 12 个字
- 每段字幕不超过 2 行
- 单句台词过长时拆分为多段

### 显示时长
- 每行至少显示 2 秒
- 阅读速度按 3-4 字/秒计算
