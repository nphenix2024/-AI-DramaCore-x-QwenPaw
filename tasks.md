# AI-DramaCore 实现任务清单

> 版本: v1.0.0 | 日期: 2026-04-19 | 对应规格: [spec.md](spec.md) | 计划: [plan.md](plan.md)

---

## 任务组织原则

1. **按 Skill 分组**：8 个 skill 逐一实现，每个 skill 包含 `SKILL.md` + `references/` + `templates/` + `scripts/`（如需要）+ `evals/`
2. **依赖先行**：下游 skill 依赖上游 skill 的输出格式，必须先定义契约再实现
3. **评估驱动**：每个 skill 配套 `evals/evals.json`，含代表性请求、预期结果、评审标准
4. **文件驱动**：产出全部是 JSON/Markdown 文件，无数据库、无 Web 框架
5. **知识资产采集**：每个 skill 的 SKILL.md 必须包含"自动采集到知识资产目录"的逻辑描述——明确哪些产出需要采集、采集时机、资产类型标签、存储路径规则，确保创作和生产过程中的可沉淀资产不丢失

---

## 阶段 0：项目骨架与环境准备

### [x] T0.1 创建项目根目录结构
- **优先级**: P0 | **工作量**: XS | **依赖**: 无
- **描述**: 按 plan.md 定义创建 `skills/`、`data/`、`assets/`、`config/` 目录树
- **产出**:
  ```
  ai-dramacore/
  ├── skills/
  ├── data/projects/
  ├── data/knowledge/internal/
  ├── data/knowledge/external/
  ├── assets/images/
  ├── assets/videos/
  ├── assets/subtitles/
  └── config/
  ```
- **验收标准**: `tree` 命令可见全部目录存在

### [x] T0.2 安装 ffmpeg 到工作台 runtime
- **优先级**: P0 | **工作量**: XS | **依赖**: T0.1
- **描述**: 将 ffmpeg 安装到工作台 `runtime/ffmpeg/` 目录下，并在 `runtime/bin/` 创建统一入口包装脚本（参照其他运行时的组织方式：版本目录 + bin 包装脚本）。验证 `runtime/bin/ffmpeg` 可用
- **产出**:
  - `runtime/ffmpeg/<版本>/` — ffmpeg 二进制目录（含 ffmpeg.exe、ffprobe.exe）
  - `runtime/bin/ffmpeg` — 统一入口包装脚本（指向上述版本目录）
  - `runtime/ffmpeg/manifest.json` — 版本与路径元信息
- **验收标准**: `runtime/bin/ffmpeg -version` 返回版本号 ≥ 6.0

### [x] T0.3 创建全局配置模板
- **优先级**: P0 | **工作量**: XS | **依赖**: T0.1
- **描述**: 基于 data-model.md 和 quickstart.md，创建 `config.yaml` 和 `config/accounts.json` 模板
- **产出**: `config.yaml`、`config/accounts.json`（含加密字段占位）
- **验收标准**: YAML 可被 Python `yaml.safe_load()` 解析，JSON 结构符合 data-model.md 中 AIGCPlatformAccount 定义

### [x] T0.4 创建通用工具脚本
- **优先级**: P0 | **工作量**: S | **依赖**: T0.1
- **描述**: 创建所有 skill 共享的基础工具：`scripts/` 目录下放 `json-utils.py`（读写 JSON、版本管理、历史记录）、`encrypt-key.py`（AES-256-GCM 加密/解密）
- **产出**:
  - `scripts/json-utils.py`（支持版本自动递增、history 追加、status 校验）
  - `scripts/encrypt-key.py`（从环境变量 `DRAMACORE_ENCRYPTION_KEY` 读取密钥）
- **验收标准**:
  - `json-utils.py` 的 `update_entity()` 函数能正确更新 version 和 history
  - `encrypt-key.py` 加密后解密与原值一致

### [x] T0.5 创建知识资产目录体系并锁定 data-model
- **优先级**: P0 | **工作量**: XS | **依赖**: T0.1
- **描述**:
  1. 基于 data-model.md §5 的目录结构，创建知识资产完整子目录体系（internal 8 类 + external 5 类）
  2. 审核 data-model.md 当前版本，确认所有实体定义、字段约束、枚举值与 spec.md 一致，锁定为后续实现的数据契约基准
- **产出**:
  - `data/knowledge/internal/requirements/`、`topics/`、`characters/`、`worlds/`、`episodes/`、`dialogues/`、`shots/`、`platform-effects/`
  - `data/knowledge/external/prompt-library/`、`methodologies/`、`platform-rules/`、`competitor-analysis/`、`brand-guides/`
  - `data-model-lock.md`（定稿确认记录：版本、日期、与 spec.md 对齐检查项）
- **验收标准**:
  - `tree data/knowledge/` 可见全部 13 个子目录
  - data-model-lock.md 列出所有实体与 spec.md Key Entities 的对照检查结果

---

## 阶段 1：创作中枢链路（creative-hub-skill）

> 说明: creative-hub-skill 是整个平台的基础，必须先实现。它定义了从需求到剧本的全部数据结构，下游所有 skill 都消费它的产出。

### [x] T1.1 编写 SKILL.md 主指令
- **优先级**: P0 | **工作量**: M | **依赖**: T0.1
- **描述**: 编写 creative-hub 的 SKILL.md，包含触发场景、执行步骤、质量检查、输出格式、错误处理
- **产出**: `skills/creative-hub/SKILL.md`
- **关键内容**:
  - 7 个节点的执行顺序和前置条件
  - 每个节点的人工确认流程（不可跳过）
  - 状态流转规则：`draft` → `consistency_checking` → `reviewing` → `approved`
  - 错误码映射：CH001~CH006
- **验收标准**: SKILL.md 可被 Agent 读取后按步骤执行，节点边界清晰

### [x] T1.2 编写提示词模板（references/prompt-templates/）
- **优先级**: P0 | **工作量**: M | **依赖**: T1.1
- **描述**: 
  1. 联网搜索 LibTV 和 Seedance 2.0 的官方提示词最佳实践（prompt engineering guide、官方推荐写法、社区高赞案例），若资料不足再扩大搜索范围至通用 AIGC 视频生成提示词最佳实践
  2. 联网搜索短剧创作领域的提示词工程最佳实践（创意写作 prompt 设计、角色塑造语言风格控制、剧本结构化输出技巧）
  基于以上调研结果为 7 个节点分别编写提示词模板 Markdown
- **产出**:
  - `skills/creative-hub/references/prompt-templates/01-parse-demand.md`
  - `skills/creative-hub/references/prompt-templates/02-generate-topics.md`
  - `skills/creative-hub/references/prompt-templates/03-create-character.md`
  - `skills/creative-hub/references/prompt-templates/04-plan-episodes.md`
  - `skills/creative-hub/references/prompt-templates/05-write-script.md`
  - `skills/creative-hub/references/prompt-templates/06-consistency-check.md`
  - `skills/creative-hub/references/prompt-templates/07-review-assist.md`
  - `skills/creative-hub/references/prompt-research-notes.md` — 联网调研原始记录（来源 URL、关键发现、引用片段）
- **验收标准**:
  - 每个模板包含明确的输入格式、输出格式、质量标准和示例
  - `prompt-research-notes.md` 包含至少 3 个 LibTV/Seedance 相关来源的调研记录
  - `prompt-research-notes.md` 包含至少 3 个短剧创作提示词工程相关来源的调研记录

### [x] T1.3 编写数据模板（templates/）
- **优先级**: P0 | **工作量**: S | **依赖**: T1.1
- **描述**: 编写各实体的标准模板，确保 Agent 输出结构一致
- **产出**:
  - `skills/creative-hub/templates/creative-task.md`
  - `skills/creative-hub/templates/topic-option.md`
  - `skills/creative-hub/templates/character-profile.md`
  - `skills/creative-hub/templates/world-setting.md`
  - `skills/creative-hub/templates/episode-outline.md`
  - `skills/creative-hub/templates/scene-script.md`
  - `skills/creative-hub/templates/consistency-report.md`
  - `skills/creative-hub/templates/review-comment.md`
- **验收标准**: 每个模板与 data-model.md 中对应实体的 JSON Schema 完全对齐

### [x] T1.4 编写知识参考（references/）
- **优先级**: P1 | **工作量**: S | **依赖**: T1.2
- **描述**: 先联网搜索短剧创作领域的最佳实践（爆款公式、爽点设计、钩子设计、情感曲线模板），优先查找中文短剧行业的公开方法论和案例拆解。基于调研结果编写 story-structures.md 和 quality-rubric.md
- **产出**:
  - `skills/creative-hub/references/story-structures.md`（常见短剧故事结构：三幕式、爽文公式、钩子设计模式）
  - `skills/creative-hub/references/quality-rubric.md`（质量评分标准：选题可用率 ≥70%、一致性通过率 ≥85%）
  - `skills/creative-hub/references/research-notes.md` — 联网调研原始记录（来源 URL、关键发现）
- **验收标准**:
  - 知识文档可被 Agent 在生成时引用
  - `research-notes.md` 包含至少 3 个来源的调研记录

### [x] T1.5 编写 evals
- **优先级**: P1 | **工作量**: S | **依赖**: T1.1~T1.4
- **描述**: 编写代表性评估样例
- **产出**: `skills/creative-hub/evals/evals.json`
- **内容**:
  - 3 组代表性请求（家庭伦理/都市情感/逆袭爽文）
  - 每个请求的预期输出结构和关键字段
  - 评审检查清单（字段完整率、风格一致性、逻辑连贯性）
  - evals.json schema： `{"cases": [{"input": "...", "expected": {...}, "checklist": [...], "pass_threshold": "..."}]}`
- **验收标准**: evals.json 可被用于 Skill 质量自测

### [~] T1.6 端到端测试：走通创作中枢链路
- **优先级**: P0 | **工作量**: M | **依赖**: T1.1~T1.5
- **描述**: 用一个真实短剧需求走完全部 7 个节点，产出完整的 `creative-task.json` → `scenes.json`
- **验收标准**:
  - 全部 JSON 文件可被 Python `json.load()` 正确解析
  - 每个文件符合 data-model.md 的 Schema
  - 历史记录（history）正确记录了版本变更
  - 审阅节点完整率 = 100%

---

## 阶段 2：分镜拆解（shot-planning-skill）

### [x] T2.1 编写 SKILL.md
- **优先级**: P0 | **工作量**: M | **依赖**: T1.6
- **描述**: 编写 shot-planning 的 SKILL.md，定义从 SceneScript 到 ShotPlan[] 的拆解逻辑
- **产出**: `skills/shot-planning/SKILL.md`
- **关键内容**:
  - 镜头类型和景别定义
  - 单镜头时长 ≤ 15 秒的分拆规则
  - 跨集连续性标记规则
  - 错误码：SP001~SP005
- **验收标准**: Agent 读取后可正确执行分镜拆解

### [x] T2.2 编写 references
- **优先级**: P1 | **工作量**: S | **依赖**: T2.1
- **描述**: 先联网搜索 AI 视频分镜/故事板设计的最佳实践（镜头语言、景别衔接规律、视觉节奏控制、AI 生成视频的分镜特殊性），优先查找 LibTV/Seedance 社区的分镜案例和 AIGC 视频的分镜方法论。基于调研结果编写镜头类型参考和视觉节奏指南
- **产出**:
  - `skills/shot-planning/references/shot-types.md`（全景/中景/特写等定义及适用场景）
  - `skills/shot-planning/references/visual-rhythm-guide.md`（景别衔接规律、节奏控制）
  - `skills/shot-planning/references/research-notes.md` — 联网调研原始记录
- **验收标准**:
  - 文档覆盖 spec.md FR-035~FR-039 的要求
  - `research-notes.md` 包含至少 3 个来源的调研记录

### [x] T2.3 编写 templates
- **优先级**: P0 | **工作量**: XS | **依赖**: T2.1
- **描述**: 编写 ShotPlan 标准模板
- **产出**: `skills/shot-planning/templates/shot-plan.md`
- **验收标准**: 与 data-model.md 中 ShotPlan 定义对齐

### [x] T2.4 编写 evals
- **优先级**: P1 | **工作量**: XS | **依赖**: T2.1~T2.3
- **描述**: 评估样例：输入一个 SceneScript，预期输出覆盖全部场次的 ShotPlan[]
- **产出**: `skills/shot-planning/evals/evals.json`
- **验收标准**: 评估覆盖率和时长合规性可通过脚本自动检查

### [x] T2.5 集成测试：创作中枢 → 分镜
- **优先级**: P0 | **工作量**: S | **依赖**: T1.6, T2.1~T2.4
- **描述**: 使用 T1.6 产出的 scenes.json，验证 shot-planning 能正确消费并产出 shot-plans.json
- **验收标准**:
  - 分镜覆盖率 = 100%
  - 单镜头时长 ≤ 15 秒
  - 跨集 continuity_notes 正确标记

---

## 阶段 3：并行生产准备（image-generation + dialogue-prep）

> 说明: image-generation-skill 和 dialogue-prep-skill 互不依赖，可并行实现。

### [x] T3.1 image-generation: 编写 SKILL.md
- **优先级**: P0 | **工作量**: M | **依赖**: T2.5
- **描述**: 编写 image-generation 的 SKILL.md，定义从 ShotPlan 到参考图片的生成逻辑
- **产出**: `skills/image-generation/SKILL.md`
- **关键内容**:
  - 图片生成提示词组装规则
  - 角色视觉一致性锁定策略
  - 构图与分镜描述匹配校验
  - 错误码：IG001~IG004
- **验收标准**: Agent 可输出符合平台要求的图片生成提示词

### [x] T3.2 image-generation: 编写 references
- **优先级**: P1 | **工作量**: S | **依赖**: T3.1
- **描述**: 编写图片生成提示词指南
- **产出**: `skills/image-generation/references/image-prompt-guide.md`
- **内容**: 文生图/图生图提示词结构、角色锁定技巧、风格控制参数
- **验收标准**: 指南覆盖 LibTV 和 Wan 2.7 的参考图输入要求

### [x] T3.3 image-generation: 编写 templates
- **优先级**: P0 | **工作量**: XS | **依赖**: T3.1
- **描述**: 图片生成提示词标准模板
- **产出**: `skills/image-generation/templates/image-prompt-template.md`
- **验收标准**: 模板包含角色描述、场景描述、构图、风格、情绪等必填段落

### [x] T3.4 image-generation: 编写 evals
- **优先级**: P1 | **工作量**: XS | **依赖**: T3.1~T3.3
- **产出**: `skills/image-generation/evals/evals.json`
- **验收标准**: 评估样例包含角色一致性校验项

### [x] T3.5 dialogue-prep: 编写 SKILL.md
- **优先级**: P0 | **工作量**: M | **依赖**: T2.5
- **描述**: 编写 dialogue-prep 的 SKILL.md，定义台词拆分和字幕生成逻辑
- **产出**: `skills/dialogue-prep/SKILL.md`
- **关键内容**:
  - SceneScript 台词提取规则
  - 按 ShotPlan 拆分台词片段
  - SRT 时间戳生成（与预估时长对齐）
  - 字幕样式配置读取
  - 错误码：DP001~DP004
- **验收标准**: Agent 可输出合法 SRT 文件和 dialogue-segments.json

### [x] T3.6 dialogue-prep: 编写 references
- **优先级**: P1 | **工作量**: XS | **依赖**: T3.5
- **描述**: 编写字幕样式规范
- **产出**: `skills/dialogue-prep/references/subtitle-style-guide.md`
- **内容**: SRT 格式规范、ASS 与 SRT 对比、样式参数说明
- **验收标准**: 规范覆盖 spec.md FR-046~FR-048

### [x] T3.7 dialogue-prep: 编写 templates
- **优先级**: P0 | **工作量**: XS | **依赖**: T3.5
- **描述**: 字幕文件模板
- **产出**:
  - `skills/dialogue-prep/templates/subtitle-srt-template.txt`
  - `skills/dialogue-prep/templates/subtitle-ass-style.ass`
- **验收标准**: SRT 模板可被 ffmpeg 正确解析

### [x] T3.8 dialogue-prep: 编写 evals
- **优先级**: P1 | **工作量**: XS | **依赖**: T3.5~T3.7
- **产出**: `skills/dialogue-prep/evals/evals.json`
- **验收标准**: 评估样例包含时间戳精度校验

### [~] T3.9 集成测试：分镜 → 并行生成
- **优先级**: P0 | **工作量**: M | **依赖**: T2.5, T3.1~T3.8
- **描述**: 使用 T2.5 产出的 shot-plans.json，并行执行 image-generation 和 dialogue-prep
- **验收标准**:
  - image-assets.json 与 shot-plans.json 一一对应
  - dialogue-segments.json 与 shot-plans.json 一一对应
  - SRT 文件时间戳总和与 ShotPlan 预估时长偏差 ≤ 3 秒（理想场景）或 ≤ 10%（容忍场景）

---

## 阶段 4：LibTV 平台适配（libtv-adapter-skill）

> **调研来源**：`H:\libtv-skills-main\skills\libtv-skill\`
>
> LibTV 的 API 是 **agent-im 会话式**，用户侧 Agent 通过自然语言消息与后端 Agent 对话。核心工作流：`create_session` → `query_session`（8秒轮询）→ `download_results`。用户侧只做"搬运工"：上传文件、传话、取件。
>
> **设计原则**：libtv-adapter-skill 独立封装 LibTV 的完整调用链路，与 Wan 2.7 完全解耦。未来新增平台时，只需新增对应的 adapter-skill，不影响现有平台。

### [x] T4.1 研读 libtv-skill 并编写 SKILL.md
- **优先级**: P0 | **工作量**: M | **依赖**: T3.9, T7.1a
- **描述**: 仔细研读 `H:\libtv-skills-main\skills\libtv-skill\SKILL.md` 和全部 scripts/，理解 agent-im OpenAPI 的鉴权、会话、上传、轮询、下载完整链路。同步参考 account-manager（T7.1a）对 LibTV 账号机制（accessKey、项目切换、额度限制）的调研结论。基于以上调研编写 libtv-adapter 的 SKILL.md
- **产出**: `skills/libtv-adapter/SKILL.md`
- **关键内容**:
  - 触发场景：用户/上层 Agent 选择 LibTV 作为目标平台时触发
  - 自然语言消息组装规则（将 GenerationPrompt 翻译为后端 Agent 可理解的描述）
  - 参考图上传流程（`upload_file.py` → OSS URL → 嵌入消息）
  - 轮询策略（8秒间隔、增量拉取、3分钟超时、自动下载）
  - 核心原则：只传话不创作，把上游 skill 的产出原样传达给 LibTV 后端
  - 错误码：LA001~LA005
- **验收标准**: Agent 读取 SKILL.md 后可正确执行 LibTV 的完整提交→轮询→下载链路

### [x] T4.2 编写 references
- **优先级**: P0 | **工作量**: M | **依赖**: T4.1
- **描述**: 编写 LibTV agent-im API 的完整参考
- **产出**:
  - `skills/libtv-adapter/references/libtv-api-reference.md`（agent-im OpenAPI 完整参考：鉴权、session 管理、文件上传、消息轮询、结果下载、projectUrl 拼接）
  - `skills/libtv-adapter/references/message-assembly-rules.md`（GenerationPrompt → LibTV 自然语言消息的转换规则）
  - `skills/libtv-adapter/references/research-notes.md`（libtv-skill 调研原始记录）
- **验收标准**: 参考文档与 `H:\libtv-skills-main\skills\libtv-skill\` 的实际实现一致

### [x] T4.3 编写 scripts（复用 + 改造）
- **优先级**: P0 | **工作量**: M | **依赖**: T4.1
- **描述**: 基于 `H:\libtv-skills-main\skills\libtv-skill\scripts\` 进行复用和改造，不重新实现核心 HTTP 逻辑
- **复用策略**：
  - `libtv_api.py` ← 复用 `_common.py`：保留 `create_session()`、`query_session()`、`api_post()`、`api_get()` 等核心 HTTP 函数，改造鉴权方式（从 `os.environ.get("LIBTV_ACCESS_KEY")` 改为从 `config/accounts.json` 读取并解密）
  - `libtv_upload.py` ← 复用 `upload_file.py`：保留 multipart/form-data 上传逻辑和 MIME 类型校验，改造为函数调用形式（原脚本为命令行入口）
  - `libtv_download.py` ← 复用 `download_results.py`：保留消息解析、URL 提取、多线程下载逻辑，改造默认输出目录为 `assets/videos/<project-id>/`
- **自研脚本**：
  - `libtv_submit.py` — 读取 `GenerationPrompt` → 按 `message-assembly-rules.md` 翻译为自然语言消息 → 调用 `libtv_api.create_session()` → 返回 sessionId + projectUuid
- **验收标准**:
  - 复用脚本与 libtv-skill 功能对等，核心 HTTP 请求逻辑不变
  - 鉴权方式统一接入 account-manager 的加密配置体系
  - 全部脚本使用 Python 标准库（与 libtv-skill 一致，无额外依赖）

### [x] T4.4 编写 templates
- **优先级**: P0 | **工作量**: S | **依赖**: T4.1
- **描述**: LibTV 自然语言消息模板 + GenerationPrompt 内部契约模板
- **产出**:
  - `skills/libtv-adapter/templates/libtv-message-template.md` — 自然语言消息模板
  - `skills/libtv-adapter/templates/generation-prompt-template.md` — 内部 JSON 契约模板（复用 data-model.md 定义）
- **验收标准**: 消息模板遵循"传话不创作"原则，直接引用上游 skill 产出

### [x] T4.5 编写 evals
- **优先级**: P1 | **工作量**: S | **依赖**: T4.1~T4.4
- **产出**: `skills/libtv-adapter/evals/evals.json`
- **内容**:
  - 2 组代表性场景：单镜头生成、多镜头连续生成
  - 预期输出：sessionId + projectUuid、轮询完成标志、下载文件列表
  - 评审检查清单：消息是否包含角色/场景/镜头/台词四要素、轮询是否在 3 分钟内终止、下载文件是否完整
  - evals.json schema： `{"cases": [{"input": {"generation_prompt": {...}}, "expected": {"session_created": true, "poll_completed": true, "files_downloaded": [...]}, "checklist": [...]}]}`
- **验收标准**: 评估样例包含消息合规性、轮询超时处理、下载完整性检查

---

## 阶段 5：Wan 2.7 平台适配（wan27-adapter-skill）

> **调研来源**：联网搜索（Segmind API、fal.ai SDK、OpenRouter 接口）
>
> Wan 2.7 是标准 REST API，与 LibTV 的会话式 API 完全不同。支持多种提供商（Segmind、fal.ai、OpenRouter、Together AI、DashScope），计费模式和调用方式各异。
>
> **设计原则**：wan27-adapter-skill 独立封装 Wan 2.7 的 REST API 调用，支持多提供商切换。与 libtv-adapter 完全解耦。

### [x] T5.1 联网调研并编写 SKILL.md
- **优先级**: P0 | **工作量**: L | **依赖**: T3.9
- **描述**:
  1. 联网搜索 Wan 2.7 的实现方式（Segmind API、fal.ai SDK、OpenRouter 接口），获取最新的参数结构、调用模式和最佳实践
  2. 基于调研结果，编写 wan27-adapter 的 SKILL.md
- **产出**: `skills/wan27-adapter/SKILL.md`
- **关键内容**:
  - 触发场景：用户/上层 Agent 选择 Wan 2.7 作为目标平台时触发
  - 提供商选择算法（Segmind 同步 / fal.ai 异步 / OpenRouter 统一路由）
  - 模式选择（t2v / i2v / r2v / videoedit）及对应参数组装
  - 首帧/末帧控制、9宫格输入、参考素材限制（≤5）
  - API 参数组装（prompt / negative_prompt / resolution / duration / ratio / seed / audio_url）
  - 同步 vs 异步调用策略
  - 错误码：WA001~WA006
- **验收标准**: Agent 可正确选择提供商并输出合规的 API 调用参数

### [x] T5.2 编写 references
- **优先级**: P0 | **工作量**: L | **依赖**: T5.1
- **描述**: 编写 Wan 2.7 各提供商的 API 参考和参数组装规则
- **产出**:
  - `skills/wan27-adapter/references/wan-api-reference.md`（Segmind / fal.ai / OpenRouter / Together AI / DashScope 五渠道参数对照表）
  - `skills/wan27-adapter/references/param-assembly-rules.md`（GenerationPrompt → Wan 2.7 结构化参数的转换规则）
  - `skills/wan27-adapter/references/research-notes.md`（联网调研原始记录）
- **验收标准**: 参考文档与联网调研结果一致，覆盖至少 3 个提供商

### [x] T5.3 编写 scripts
- **优先级**: P0 | **工作量**: M | **依赖**: T5.1
- **描述**: 封装 Wan 2.7 各提供商的调用脚本
- **产出**:
  - `skills/wan27-adapter/scripts/wan_submit.py` — 组装 API 参数 → POST → 返回结果或 job_id
  - `skills/wan27-adapter/scripts/wan_poll.py` — 异步模式状态轮询（fal.ai / OpenRouter）
  - `skills/wan27-adapter/scripts/wan_download.py` — 结果下载（处理 URL 过期、本地备份）
- **验收标准**:
  - 支持 Segmind 同步模式和 fal.ai 异步模式
  - Python 标准库实现（与 libtv-adapter 一致）
  - 视频 URL 24 小时内自动下载并本地备份

### [x] T5.4 编写 templates
- **优先级**: P0 | **工作量**: S | **依赖**: T5.1
- **描述**: Wan 2.7 API 参数模板 + GenerationPrompt 内部契约模板
- **产出**:
  - `skills/wan27-adapter/templates/wan-params-template.md` — t2v/i2v/r2v/videoedit 四种模式的参数模板
  - `skills/wan27-adapter/templates/generation-prompt-template.md` — 内部 JSON 契约模板
- **验收标准**: 参数模板覆盖四种模式的必填字段和常用可选字段

### [x] T5.5 编写 evals
- **优先级**: P1 | **工作量**: S | **依赖**: T5.1~T5.4
- **产出**: `skills/wan27-adapter/evals/evals.json`
- **内容**:
  - 2 组代表性场景：Segmind 同步调用、fal.ai 异步调用
  - 预期输出：MP4 文件 或 job_id + 轮询完成标志
  - 评审检查清单：参数是否包含 prompt/resolution/duration/ratio、提供商切换是否正确、异步轮询是否检测到完成状态、下载是否 24h 内完成
  - evals.json schema： `{"cases": [{"input": {"generation_prompt": {...}, "provider": "segmind|fal"}, "expected": {"file_path": "..." / "job_completed": true}, "checklist": [...]}]}`
- **验收标准**: 评估样例包含提供商切换、参数合规性、异步轮询完整性检查

---

## 阶段 6：视频组装（video-assembler-skill）

### [x] T6.1 编写 SKILL.md
- **优先级**: P0 | **工作量**: M | **依赖**: T4.5 或 T5.5
- **描述**: 编写 video-assembler 的 SKILL.md，定义 ffmpeg 字幕烧录流程
- **产出**: `skills/video-assembler/SKILL.md`
- **关键内容**:
  - ffmpeg subtitles filter 使用方法
  - force_style 参数配置
  - 多片段拼接规则
  - 日志记录要求
  - 错误码：VA001~VA006
- **验收标准**: Agent 可生成正确的 ffmpeg 命令并执行

### [x] T6.2 编写 scripts
- **优先级**: P0 | **工作量**: S | **依赖**: T6.1
- **描述**: 封装 ffmpeg 字幕烧录脚本
- **产出**: `skills/video-assembler/scripts/burn-subtitle.sh` / `burn-subtitle.ps1`
- **内容**:
  - 输入: 视频文件路径、字幕文件路径、样式配置 JSON 路径
  - 输出: 带字幕的最终视频
  - 日志: 输出到 `logs/ffmpeg/<project-id>_ep<编号>.log`
- **验收标准**: 脚本可在 Windows PowerShell 和 WSL bash 下运行

### [x] T6.3 编写 references
- **优先级**: P1 | **工作量**: XS | **依赖**: T6.1
- **描述**: ffmpeg 参数速查
- **产出**: `skills/video-assembler/references/ffmpeg-params.md`
- **验收标准**: 覆盖 subtitles filter、force_style 全部常用参数

### [x] T6.4 编写 evals
- **优先级**: P1 | **工作量**: XS | **依赖**: T6.1~T6.3
- **产出**: `skills/video-assembler/evals/evals.json`
- **验收标准**: 评估样例包含字幕样式正确性和视频完整性检查

### [~] T6.5 集成测试：完整生产流水线
- **优先级**: P0 | **工作量**: L | **依赖**: T3.9, (T4.5 或 T5.5), T6.1~T6.4
- **描述**: 使用 mock 视频片段（或真实 API 调用）走通 platform-adapter → video-assembler 完整链路
- **验收标准**:
  - GenerationPrompt 可被正确解析
  - 字幕烧录后视频可正常播放
  - 字幕样式与配置一致
  - ffmpeg 日志完整记录

---

## 阶段 7：账号管理（account-manager-skill）

> 说明: account-manager-skill 贯穿全链路，为 libtv-adapter 和 wan27-adapter 提供统一的账号配置读取、额度监控和溯源链服务。

### [x] T7.1a 调研账号管理机制
- **优先级**: P0 | **工作量**: M | **依赖**: T0.3
- **描述**:
  1. 联网搜索 LibTV 的账号管理、额度查询、项目切换机制（`change_project` 工作原理、多 accessKey 管理、额度上限设置）
  2. 联网搜索 Wan 2.7 各提供商（Segmind、fal.ai、OpenRouter、Together AI、DashScope）的账号管理、计费模式、额度查询方式
  3. 输出调研笔记，包含各平台账号机制对比、关键 API 端点、额度查询方式、项目/工作空间概念差异
- **产出**:
  - `skills/account-manager/research/notes.md`（调研笔记）
  - `skills/account-manager/research/platform-comparison.md`（平台对比表）
- **验收标准**: 调研笔记覆盖 LibTV 和 Wan 2.7 至少 3 个提供商的账号管理机制

### [x] T7.1b 编写 account-manager SKILL.md
- **优先级**: P0 | **工作量**: M | **依赖**: T7.1a
- **描述**: 基于 T7.1a 调研结果，编写 account-manager 的 SKILL.md，定义统一的账号管理和链接持久化逻辑
- **产出**: `skills/account-manager/SKILL.md`
- **关键内容**:
  - 多平台账号配置读取和额度监控（LibTV: LIBTV_ACCESS_KEY + 项目维度；Wan 2.7: 各提供商 API Key + 按量计费）
  - Access Key 加密/解密流程
  - 任务提交状态跟踪（LibTV: sessionId 轮询；Wan 2.7: job_id 或同步返回）
  - 链接持久化和溯源链构建
  - 额度预警规则（LibTV 项目级额度 vs Wan 2.7 账户级余额）
  - 错误码：AM001~AM007
- **验收标准**:
  - Agent 可安全读取加密配置并执行额度检查
  - 支持 LibTV 和 Wan 2.7 两种平台的统一账号管理抽象

### [x] T7.2 编写 references
- **优先级**: P1 | **工作量**: S | **依赖**: T7.1b
- **描述**: 基于 T7.1a 调研笔记整理编写账号配置模板和平台管理参考，不另行联网搜索
- **产出**:
  - `skills/account-manager/references/account-config-template.yaml`（统一账号配置模板）
  - `skills/account-manager/references/libtv-account-guide.md`（LibTV 账号管理：accessKey、项目切换、额度限制、多账号策略）
  - `skills/account-manager/references/wan-account-guide.md`（Wan 2.7 账号管理：各提供商计费对比、额度查询、成本优化）
  - `skills/account-manager/references/research-notes.md`（联网调研原始记录）
- **验收标准**:
  - 模板与 data-model.md 中 AIGCPlatformAccount 定义对齐
  - `research-notes.md` 为 T7.1a 调研笔记的整理归档，不另行联网搜索；包含 LibTV 和 Wan 2.7 至少 3 个来源的调研记录

### [x] T7.3 编写 evals
- **优先级**: P1 | **工作量**: XS | **依赖**: T7.1a~T7.1b, T7.2
- **产出**: `skills/account-manager/evals/evals.json`
- **验收标准**: 评估样例包含额度耗尽切换场景和溯源链完整性检查

### [x] T7.4 加密工具集成测试
- **优先级**: P0 | **工作量**: XS | **依赖**: T0.4, T7.1b
- **描述**: 验证账号配置的加密存储和读取流程
- **验收标准**:
  - `encrypt-key.py` 加密后的配置可被 account-manager 正确解密
  - 日志中不泄漏明文 access_key

---

## 阶段 8：端到端集成与验收

### [~] T8.1 全链路 mock 测试
- **优先级**: P0 | **工作量**: L | **依赖**: 全部前置任务
- **描述**: 不调用真实 AIGC 平台 API，使用 mock 数据走通完整链路
- **步骤**:
  1. 输入自然语言需求
  2. 走通 creative-hub → shot-planning → image-generation + dialogue-prep → libtv-adapter（或 wan27-adapter）→ video-assembler
  3. 使用本地测试视频替代平台生成结果
- **验收标准**: 全部 JSON 文件结构正确，文件依赖关系完整，状态流转无死锁

### [~] T8.2 真实 API 冒烟测试（可选）
- **优先级**: P1 | **工作量**: M | **依赖**: T8.1
- **描述**: 使用真实 LibTV 或 Wan 2.7 API 生成 1 个镜头的视频片段
- **验收标准**:
  - API 调用成功返回 job_id
  - 视频下载成功并本地保存
  - 字幕烧录后视频可正常播放
  - 溯源链完整可追溯

### [ ] T8.3 知识资产自动采集验证
- **优先级**: P1 | **工作量**: S | **依赖**: T8.1
- **描述**: 验证创作过程中各节点产物自动采集到 knowledge/ 目录
- **验收标准**:
  - creative-task → requirements/
  - topic-option → topics/
  - character-profile → characters/
  - 其他类型同理

### [~] T8.4 文档补全与归档
- **资产落档规范 v1.0.0** ✅ 已完成
  - 规范文档：`skills/account-manager/references/asset-archive-spec.md`
  - 统一管理脚本：`scripts/asset-manager.py`（支持 init/register/list/query）
  - 项目级目录结构：`assets/<project-id>/{source,raw,assembled,subtitles}/`
  - 全平台统一命名：`shot_<序号>_<平台>_<模式>_<job_id>.mp4`
  - 跨平台场景：Wan 文生图关键帧 → `raw/images/`，LibTV 视频生成 → `raw/videos/`，统一 meta.json 溯源
  - 改造完成：`libtv-adapter/scripts/download_results.py`、`wan27-adapter/scripts/wan_download.py`
  - 各 SKILL.md 已更新输出路径为项目级目录
- **优先级**: P1 | **工作量**: S | **依赖**: T8.1~T8.3
- **描述**: 更新各 SKILL.md 中的运行日志、已知问题、使用示例
- **产出**: 全部 skill 的 SKILL.md 补充使用说明
- **验收标准**: 新接入的 Agent 仅凭 SKILL.md 即可理解触发场景和执行步骤

---

## 任务依赖图

```
T0.1 ──→ T0.2 ──→ T0.3 ──→ T0.4
 │
 ├──→ T0.5
 │
 └──→ T1.1 ──→ T1.2 ──→ T1.3 ──→ T1.4 ──→ T1.5 ──→ T1.6
                              │
                              └──→ T2.1 ──→ T2.2 ──→ T2.3 ──→ T2.4 ──→ T2.5
                                                        │
                    ┌───────────────────────────────────┘
                    │
                    ├──→ T3.1 ──→ T3.2 ──→ T3.3 ──→ T3.4 ──┐
                    │                                         │
                    └──→ T3.5 ──→ T3.6 ──→ T3.7 ──→ T3.8 ──┤
                                                              │
                    T7.1a ──→ T7.1b ──→ T7.2 ──→ T7.3 ──→ T7.4 ────────┤  (贯穿全链路)
                                                              │
                                                              ↓
                    T3.9 ──→ ┬──→ T4.1 ──→ T4.2 ──→ T4.3 ──→ T4.4 ──→ T4.5
                              │    (libtv-adapter, 互斥选择)
                              │
                              └──→ T5.1 ──→ T5.2 ──→ T5.3 ──→ T5.4 ──→ T5.5
                                   (wan27-adapter, 互斥选择)
                                                              │
                                                              ↓
                    T6.1 ──→ T6.2 ──→ T6.3 ──→ T6.4 ──→ T6.5
                                                              │
                                                              ↓
                    T8.1 ──→ T8.2 ──→ T8.3 ──→ T8.4
```

> 注：T4.x（libtv-adapter）与 T5.x（wan27-adapter）为**互斥选择**，根据用户/系统指定的目标平台执行其一，不是顺序执行。video-assembler（T6.x）接收任一平台的产出。

---

## 工作量汇总

| 阶段 | 任务数 | 预估总工作量 | 关键路径 |
|------|--------|-------------|---------|
| 阶段 0：环境准备 | 5 | S + XS + XS + S + XS = M | T0.1 → T0.5 |
| 阶段 1：创作中枢 | 6 | M + M + S + S + S + M = XL | T1.1 → T1.6 |
| 阶段 2：分镜拆解 | 5 | M + S + XS + XS + S = L | T2.1 → T2.5 |
| 阶段 3：并行生产 | 9 | M+S+XS+XS + M+XS+XS+XS+M = XL | T3.1/T3.5 → T3.9 |
| 阶段 4：LibTV 平台适配 | 5 | M + M + M + S + S = XL | T4.1 → T4.5 |
| 阶段 5：Wan 2.7 平台适配 | 5 | L + L + M + S + S = XL | T5.1 → T5.5 |
| 阶段 6：视频组装 | 5 | M + S + XS + XS + L = XL | T6.1 → T6.5 |
| 阶段 7：账号管理 | 5 | M + M + S + XS + XS = XL | T7.1a → T7.4 |
| 阶段 8：集成验收 | 4 | L + M + S + S = XL | T8.1 → T8.4 |

---

## 风险与缓解

| 风险 | 影响任务 | 缓解措施 |
|------|---------|---------|
| LibTV API 变更 | T4.1~T4.5, T7.1a | libtv-adapter/ 独立维护，变更时不影响 wan27-adapter |
| Wan 2.7 本地部署资源不足 | T5.1~T5.5 | 优先使用 API 模式，本地部署作为可选能力 |
| ffmpeg 字幕编码问题 | T6.2, T6.5 | 强制 SRT 使用 UTF-8 编码，evals 中包含编码测试 |
| Skill 输出格式漂移 | 全部 | evals/ 持续运行，data-model.md 作为唯一 Schema 源 |
| Agent 上下文超限 | 全部 | SKILL.md 按渐进披露原则组织，references/ 按需加载 |
