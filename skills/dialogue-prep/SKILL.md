---
name: dialogue-prep
description: 当用户需要为分镜任务提取台词、生成字幕文件或准备镜头级台词片段时触发。从 SceneScript 提取台词，按 ShotPlan 拆分为镜头级台词片段，生成带时间戳的 SRT 字幕文件。输出供 platform-adapter 引用的 DialogueSegment 和字幕文件。
---

# dialogue-prep

## 何时使用

- "给这个分镜配字幕"
- "提取台词生成字幕文件"
- "按镜头拆分台词"
- "准备 SRT 字幕"
- 检测到 `shot-plans.json` 和 `scenes.md` 状态为 approved 且需要字幕

## 快速判断

- 适用于：需要为 ShotPlan 生成镜头级台词片段
- 适用于：需要生成带时间戳的字幕文件（SRT 格式）
- 不适用于：剧本尚未确认（应先完成 creative-hub）
- 不适用于：分镜尚未确认（应先完成 shot-planning）
- 关键约束：字幕时间戳与 ShotPlan 预估时长对齐，SRT 使用 UTF-8 编码

## 创建流程

### 第 1 步：确认输入完整

1. 读取 `data/projects/<project-id>/scenes.md`（已确认的剧本）
2. 读取 `data/projects/<project-id>/shot-plans.json`（已确认的分镜）
3. 读取 `config.yaml` 中的 subtitle.default_style（字幕样式配置）
4. 确认所有输入文件状态为 approved

### 第 2 步：台词提取与拆分

1. 从 SceneScript.content 中提取所有 `type: dialogue` 元素
2. 按 ShotPlan 的 shot_number 将台词拆分为镜头级片段：
   - 根据台词在剧本中的位置和 ShotPlan 的 action_description 进行匹配
   - 每个 DialogueSegment 对应一个 ShotPlan 条目
3. 每个 DialogueSegment 包含：
   - `character_id` / `character_name`：说话角色
   - `lines`：台词文本列表
   - `start_time` / `end_time`：SRT 时间戳格式（`00:00:00,000`）
   - `emotion`：情感标注
   - `subtitle_index`：在 SRT 文件中的序号

### 第 3 步：时间戳生成

1. 按 ShotPlan 的出场顺序累计时长，计算每个镜头的起始时间
2. 将 DialogueSegment 的台词均匀分配到镜头时长内
3. 时间戳格式：`HH:MM:SS,mmm`
4. 偏差控制：
   - 理想场景：SRT 时间戳总和与 ShotPlan 预估时长偏差 <= 3 秒
   - 容忍场景：偏差 <= 10%

### 第 4 步：SRT 文件生成

1. 读取 `config.yaml` 中的字幕样式配置
2. 生成标准 SRT 格式文件：
   ```
   1
   00:00:00,000 --> 00:00:05,000
   台词内容

   2
   00:00:05,500 --> 00:00:08,000
   台词内容
   ```
3. 保存到 `assets/<project-id>/subtitles/<project-id>_ep<编号>.srt`
4. 强制使用 UTF-8 编码

### 第 5 步：质量检查

- [ ] SRT 文件可被 ffmpeg 正确解析
- [ ] 时间戳精度正确（毫秒级）
- [ ] 字幕时间戳总和与 ShotPlan 预估时长偏差 <= 3 秒（理想）或 <= 10%（容忍）
- [ ] 台词与角色匹配正确
- [ ] 字幕样式与 config.yaml 配置一致

## 输出文件

- `data/projects/<project-id>/dialogue-segments.md`
- `assets/<project-id>/subtitles/<project-id>_ep<编号>.srt`

## 错误码

| 错误码 | 含义 | 触发场景 | 处理建议 |
|--------|------|---------|---------|
| DP001 | 剧本输入缺失 | scenes.md 不存在或状态非 approved | 提示先完成 creative-hub 剧本生成 |
| DP002 | 分镜输入缺失 | shot-plans.json 不存在或状态非 approved | 提示先完成 shot-planning |
| DP003 | 时间戳偏差过大 | SRT 时间戳总和与预估时长偏差 > 10% | 检查台词分配逻辑和 ShotPlan 时长 |
| DP004 | 字幕编码错误 | SRT 文件非 UTF-8 编码 | 重新生成并强制 UTF-8 |

## 交付要求

完成台词预处理后，至少汇报：

- 提取了多少条台词
- 拆分为多少个 DialogueSegment
- SRT 文件路径和时长
- 时间戳偏差检查结果
- 下一步：可进入 platform-adapter（与 image-generation 并行）

## 渐进披露指引

详细资料请按需读取：
- **字幕样式规范**：`references/subtitle-style-guide.md`
- **SRT 模板**：`templates/subtitle-srt-template.txt`
- **ASS 样式模板**：`templates/subtitle-ass-style.ass`
- **评估样例**：`evals/evals.json`
