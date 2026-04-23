# 消息组装规则

> 版本: v1.0.0 | 日期: 2026-04-19

---

## 一、GenerationPrompt → LibTV 自然语言消息

### 输入字段映射

| GenerationPrompt 字段 | LibTV 消息位置 | 示例 |
|----------------------|---------------|------|
| `shot_size` | 镜头描述 | "全景" |
| `camera_movement` | 镜头描述 | "缓慢推进" |
| `action_description` | 场景描述 | "林则徐站在虎门海滩" |
| `location` | 场景描述 | "海滩销烟池" |
| `emotional_tone` | 情感基调 | "悲壮、坚定" |
| `character_positions` | 角色描述 | "中央偏左站立" |
| `dialogue_text` | 台词 | "若鸦片一日未绝，本大臣一日不回" |
| `image_references` | 参考图 | OSS URL |

### 组装顺序

1. 场景（ era + location + action_description ）
2. 镜头（ shot_size + camera_movement ）
3. 角色（ character_positions + appearance ）
4. 情感（ emotional_tone ）
5. 台词（ dialogue_text ）
6. 参考图（ image_references ）

---

## 二、传话不创作原则

### ✅ 正确做法

- 原样传达上游 skill 的产出
- 仅做格式转换，不做内容修改
- 用户说"生成这个分镜的视频"，就直接提交分镜描述

### ❌ 错误做法

- 自行扩写 prompt（如添加"超写实风格，电影级光影"）
- 自行拆解任务（如把多镜头拆成多次请求）
- 自行编排剧情或镜头描述

---

## 三、多镜头处理

LibTV 后端 Agent 支持一句话生成多镜头内容。用户侧只需：

1. 将所有 ShotPlan 按顺序组装为一条消息
2. 用自然语言描述镜头序列
3. 后端会自动拆解为多个镜头生成

示例：
```
生成一段短剧视频，包含以下 3 个镜头：
镜头 1：全景，海滩上人群聚集，林则徐站在高台... 参考图：{oss1}
镜头 2：中景，林则徐挥手示意开始销烟... 参考图：{oss2}
镜头 3：特写，林则徐面部坚毅表情... 参考图：{oss3}
```
