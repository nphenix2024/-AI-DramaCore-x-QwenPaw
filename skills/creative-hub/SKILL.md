---
name: creative-hub
description: 当用户想创作短剧、生成剧本、策划短剧项目，或需要完成从需求到文字剧本的完整创作链路时触发。包含需求解析、选题策划、人设世界观、分集规划、剧本生成、一致性检查、审阅辅助 7 个节点。不负责分镜拆解、图片生成、视频生成与字幕烧录。
---

# creative-hub

## 何时使用

- "帮我做一个短剧"
- "开始创作一个新短剧"
- "根据这个需求生成剧本"
- "策划一个短剧项目"
- "写一个家庭伦理逆袭短剧的剧本"
- "帮我完善这个角色设定"
- "检查剧本人设是否一致"

## 快速判断

- 适用于：用户表达了短剧创作意图，需要从需求到剧本的完整链路
- 适用于：需要解析自然语言需求、生成选题、创建角色/世界观、编写分集大纲、生成场次剧本
- 适用于：需要对已生成剧本进行一致性检查或审阅辅助
- 不适用于：已有完整剧本后需要分镜拆解（交给 shot-planning-skill）
- 不适用于：需要生成参考图片或关键帧（交给 image-generation-skill）
- 不适用于：需要调用 AIGC 平台生成视频（交给 libtv-adapter 或 wan27-adapter）
- 不适用于：需要烧录字幕或拼接视频（交给 video-assembler-skill）
- 关键约束：每个关键节点必须人工确认后才进入下游，不允许跳过

## 创建流程

### 第 1 步：确认创作意图与前置条件

1. 读取用户输入的自然语言需求
2. 确认 `data/projects/<project-id>/` 目录存在（如不存在，先创建 ProjectMeta）
3. 检查当前项目状态，确认应从哪个节点开始：
   - 无 `creative-task.md` -> 从节点 1 开始
   - 有 `creative-task.md` 但状态非 approved -> 从当前未完成节点继续
   - 有 `scenes.md` 且状态 approved -> 提示用户创作链路已完成，可进入 shot-planning

### 第 2 步：按节点顺序执行创作链路

7 个节点必须顺序执行，不可跳过：

```
节点1 需求解析 -> 节点2 选题策划 -> 节点3 人设世界观 -> 节点4 分集规划 -> 节点5 剧本生成 -> 节点6 一致性检查 -> 节点7 审阅辅助
```

**节点1：需求解析（parse-demand）**

- 解析用户自然语言需求为结构化 `CreativeTask`
- 必填字段：genre, target_platforms, audience_profile, style_preference, duration_constraint, core_appeal
- **平台选择**：询问用户打算使用哪个 AIGC 平台生成视频（LibTV / Wan 2.7 / 混合模式），记录到 `generation_platform`
  - `libtv`：全部镜头使用 LibTV 生成（agent-im 会话式，适合复杂镜头）
  - `wan27`：全部镜头使用 Wan 2.7 生成（REST API，支持多提供商切换）
  - `mixed`：不同镜头可使用不同平台（在 shot-planning 阶段分配）
- 缺失字段标记到 `missing_fields`，给出澄清建议
- 查询 `data/knowledge/internal/requirements/` 推荐相似模板
- 输出：`data/projects/<project-id>/creative-task.md`
- 同步更新：`data/projects/<project-id>/pipeline-config.json`（记录 generation_platform 和默认参数）
- 状态：draft -> 人工确认 -> approved

**节点2：选题策划（generate-topics）**

- 前置条件：`creative-task.md` 状态为 approved
- 生成 3~5 个 `TopicOption`
- 每个 TopicOption 含：title, positioning, selling_points, platform_fit, audience_score, risk_notes, reference_cases
- 查询 `data/knowledge/internal/topics/` 和 `data/knowledge/external/competitor-analysis/`
- 输出：`data/projects/<project-id>/topic-options.md`
- 状态：candidate -> 用户选定 -> selected（其余 discarded）

**节点3：人设与世界观（create-character）**

- 前置条件：有 selected 状态的 TopicOption
- 创建 `CharacterProfile`：basic_info, personality_tags, language_style, behavior_pattern, relationship_map
- 创建 `WorldSetting`：era, scene_rules, taboos, special_settings
- 查询 `data/knowledge/internal/characters/` 推荐 3 个相似模板
- 修改核心性格标签时标记 `is_major_revision = true`
- 输出：`characters.md` + `world-settings.md`
- 状态：draft -> 人工确认 -> approved

**节点4：分集规划（plan-episodes）**

- 前置条件：`characters.md` 和 `world-settings.md` 状态 approved
- 基于人设、世界观和故事主线拆分为分集结构
- 每集 EpisodeOutline 含：episode_number, title, scenes, core_conflict, ending_hook, emotional_curve
- 查询 `data/knowledge/external/methodologies/` 获取创作方法论
- 检查相邻集节奏衔接和叙事弧线
- 输出：`data/projects/<project-id>/episodes.md`
- 状态：draft -> 人工确认 -> approved

**节点5：剧本生成（write-script）**

- 前置条件：`episodes.md` 状态 approved
- 逐集逐场生成 `SceneScript`
- 每个场次含：scene_number, location, time, indoor, content（action/dialogue/direction/transition）
- 台词风格 MUST 匹配对应角色档案的 language_style
- 输出：`data/projects/<project-id>/scenes.md`
- 状态：draft -> 人工确认 -> approved

**节点6：一致性检查（consistency-check）**

- 前置条件：`scenes.md` 状态 approved
- 检查维度：人设一致性、剧情一致性、世界观一致性
- 输出 `ConsistencyReport`，每条问题含：type, severity, location, description, suggested_fix
- 输出：`data/projects/<project-id>/consistency-reports.md`
- 状态：draft -> 人工审阅 -> resolved（或 approved 如无问题）

**节点7：审阅辅助（review-assist）**

- 前置条件：一致性检查完成
- 支持通过/驳回操作
- 驳回时生成结构化 `ReviewComment`：target_type, target_id, target_version, reviewer, comment_type, position, content, decision
- 高亮相邻版本差异
- 输出：`data/projects/<project-id>/review-history.md`
- 关键节点人工确认完整率 MUST = 100%

### 第 3 步：知识资产自动采集

每个节点产出在状态变为 approved 后，自动采集到知识库：

| 产物 | 资产类型 | 存储路径 |
|------|---------|---------|
| CreativeTask | requirement_template | `data/knowledge/internal/requirements/<主题>.md` |
| TopicOption | topic_template | `data/knowledge/internal/topics/<主题>.md` |
| CharacterProfile | character_template | `data/knowledge/internal/characters/<角色名>.md` |
| WorldSetting | world_template | `data/knowledge/internal/worlds/<世界观名>.md` |
| EpisodeOutline | episode_template | `data/knowledge/internal/episodes/<剧名>_ep<编号>.md` |
| SceneScript | dialogue_reference | `data/knowledge/internal/dialogues/<剧名>_台词参考.md` |

采集规则：
- 仅在 approved 时触发
- 文件名使用中文描述
- 内容包含完整实体 JSON + 简要说明
- 同名资产追加版本号后缀，不覆盖旧版本

### 第 4 步：质量检查

执行完每个节点后，Agent 必须确认：

- [ ] CreativeTask 必填字段完整率 >= 90%
- [ ] TopicOption 中至少 1 个被评为"可用"的比例 >= 70%
- [ ] 10 集以上连续创作中，一致性检查通过率 >= 85%
- [ ] 关键节点人工确认流程完整率 = 100%
- [ ] 可沉淀资产自动采集率 = 100%

### 第 5 步：状态更新与下游触发

- 更新 `meta.json` 中的 `current_phase` 和 `phases` 状态
- 当 `scenes.md` 和 `review-history.md` 全部 approved 后，提示用户可进入 shot-planning

## 错误码

| 错误码 | 含义 | 触发场景 | 处理建议 |
|--------|------|---------|---------|
| CH001 | 需求字段缺失 | CreativeTask 必填字段为空 | 标记 missing_fields，给出澄清建议 |
| CH002 | 选题生成失败 | 基于 CreativeTask 无法生成有效选题 | 检查需求是否过于模糊，引导用户补充 |
| CH003 | 角色冲突 | 关系图谱中存在循环依赖或矛盾设定 | 提示用户检查 relationship_map |
| CH004 | 分集结构不合理 | 集数与总时长不匹配，或叙事弧线断裂 | 提示调整 episode_count 或 per_episode_seconds |
| CH005 | 一致性检查未通过 | ConsistencyReport 中存在 high 级别问题 | 列出 high 级别问题，要求编剧先修正 |
| CH006 | 审阅被驳回 | ReviewComment 的 decision 为 rejected | 高亮版本差异，等待修改后重新提交 |

## 交付要求

完成 creative-hub 链路的一个或多个节点后，至少汇报：

- 当前执行到哪个节点
- 产出了哪些 JSON 文件及其路径
- 各实体的当前状态（draft/approved 等）
- 是否有人工确认待处理
- 已采集到知识库的资产列表
- 下一步建议：继续当前节点、进入下一节点、或触发下游 shot-planning

## 渐进披露指引

本 SKILL.md 为 creative-hub 主指令，包含触发场景、节点流程和质量检查。

详细资料请按需读取：
- **提示词模板**：`references/prompt-templates/01-parse-demand.md` ~ `07-review-assist.md`
- **数据模板**：`templates/` 目录下的各实体标准模板
- **故事结构参考**：`references/story-structures.md`
- **质量标准**：`references/quality-rubric.md`
- **评估样例**：`evals/evals.json`
