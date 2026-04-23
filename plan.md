# 实施计划：AI-DramaCore 平台

**分支**: `001-ai-dramacore-platform` | **日期**: 2026-04-19 | **规格**: [spec.md](spec.md)
**输入**: 来自 `/speckit.specify` 的功能规格

---

## 摘要

AI-DramaCore 平台以 **8 个项目私有 skill** 为核心组织全部能力。每个 skill 是符合工作台 `skill-authoring` 规范的 AI Agent 能力包，以 `SKILL.md` 为主体，配合 `references/`（参考知识）、`templates/`（标准模板）、`scripts/`（确定性脚本）等资源，教会 Agent 如何完成创作中枢或生产工厂的特定节点。

Skill 之间不通过代码接口调用，而是通过**结构化数据文件**（JSON）和**知识文档**（Markdown）传递产出。运行时数据全部采用文件系统存储：JSON 存结构化数据，Markdown 存提示词、模板和知识资产。平台本身不依赖数据库、不依赖 Web 框架、不依赖 Pydantic 等数据建模库——skill 的核心是**指令与知识**，不是代码。

---

## 技术上下文

| 维度 | 决策 | 理由 |
|------|------|------|
| **核心架构** | 8 个项目私有 skill | 用户明确要求"以 skill 形式组织"；skill 是可复用、可迭代的 Agent 能力包，不是代码模块 |
| **Skill 规范** | 工作台 `skill-authoring` 标准 | 主体为 `SKILL.md`，可选 `references/`、`templates/`、`scripts/`、`evals/` |
| **数据存储** | JSON 文件（结构化数据）+ Markdown 文件（知识/提示词/模板） | 用户明确要求不用 SQLite；JSON 便于 Agent 读写，Markdown 便于人工查看和版本管理 |
| **提示词载体** | Markdown | 用户明确要求"提示词建议 md 为主"；Markdown 是 skill references/ 和 templates/ 的标准格式 |
| **多媒体存储** | 本地文件系统 | 图片、视频、字幕文件直接存磁盘 |
| **编排方式** | 用户/上层 Agent 按意图触发 skill，skill 按 `SKILL.md` 指令执行，产出写入文件后触发下游 skill | 无消息队列、无 RPC、无框架调度；纯文件驱动 |
| **AIGC 平台** | LibTV（主）、Wan 2.7（辅） | LibTV 原生支持音视频联合生成和口型同步；Wan 2.7 作为备选平台；Kling 不纳入本期 |
| **字幕烧录** | ffmpeg `subtitles` filter | SRT 基础 + `force_style` 样式控制，通过 `video-assembler` skill 的 scripts/ 封装 |
| **项目形态** | Skill 集合 + 数据目录 + 配置 | 不是 CLI 工具集，不是 Web 服务，不是 Python 包 |

---

## 宪法检查

| 检查项 | 状态 | 说明 |
|--------|------|------|
| 中文注释与文档 | ✅ 通过 | 所有 skill 的 `SKILL.md`、references、templates 强制中文 |
| 单文件 ≤ 2000 行 | ✅ 通过 | `SKILL.md` 按渐进披露原则组织，细节下沉到 `references/`；每个 skill 独立目录 |
| 测试驱动 | ✅ 通过 | 每个 skill 配套 `evals/`，含代表性请求、预期结果、评审记录 |
| 阶段化建设 | ⚠️ 用户覆盖 | 用户明确指令一次性完成全部三条链路 |
| 最小依赖 | ✅ 通过 | 无数据库、无 Web 框架、无 Pydantic、无消息队列；核心依赖仅 ffmpeg 和可选的 HTTP 调用脚本 |

---

## 项目结构

### 文档结构（本特性）

```text
specs/001-ai-dramacore-platform/
├── plan.md              # 本文件
├── research.md          # 技术调研（Phase 0）
├── data-model.md        # 数据模型设计（Phase 1）
├── quickstart.md        # 快速开始指南（Phase 1）
├── contracts/           # 接口契约（Phase 1 产物，由 /speckit.specify 生成，非实现阶段任务）
└── tasks.md             # 实现任务清单（Phase 2，由 /speckit.tasks 生成）
```

### Skill 结构（项目根目录）

```text
ai-dramacore/
├── skills/                          # 8 个核心 skill（项目私有技能）
│   ├── creative-hub/                # 创作中枢
│   │   ├── SKILL.md                 # 主指令：何时触发、执行步骤、质量检查、输出格式
│   │   ├── references/
│   │   │   ├── prompt-templates/    # 各节点提示词模板（Markdown）
│   │   │   │   ├── 01-parse-demand.md
│   │   │   │   ├── 02-generate-topics.md
│   │   │   │   ├── 03-create-character.md
│   │   │   │   ├── 04-plan-episodes.md
│   │   │   │   ├── 05-write-script.md
│   │   │   │   ├── 06-consistency-check.md
│   │   │   │   └── 07-review-assist.md
│   │   │   ├── story-structures.md  # 故事结构参考知识
│   │   │   └── quality-rubric.md    # 质量评分标准
│   │   ├── templates/
│   │   │   ├── creative-task.md     # CreativeTask 标准模板
│   │   │   ├── topic-option.md      # TopicOption 标准模板
│   │   │   ├── character-profile.md # CharacterProfile 标准模板
│   │   │   ├── world-setting.md     # WorldSetting 标准模板
│   │   │   ├── episode-outline.md   # EpisodeOutline 标准模板
│   │   │   ├── scene-script.md      # SceneScript 标准模板
│   │   │   ├── consistency-report.md # ConsistencyReport 标准模板
│   │   │   └── review-comment.md    # ReviewComment 标准模板
│   │   └── evals/
│   │       └── evals.json           # 评估样例与预期结果
│   │
│   ├── shot-planning/               # 分镜拆解
│   │   ├── SKILL.md
│   │   ├── references/
│   │   │   ├── shot-types.md        # 镜头类型与景别参考
│   │   │   └── visual-rhythm-guide.md # 视觉节奏设计指南
│   │   ├── templates/
│   │   │   └── shot-plan.md         # ShotPlan 标准模板
│   │   └── evals/
│   │       └── evals.json
│   │
│   ├── image-generation/            # 关键帧/参考图生成
│   │   ├── SKILL.md
│   │   ├── references/
│   │   │   └── image-prompt-guide.md # 图片生成提示词指南
│   │   ├── templates/
│   │   │   └── image-prompt-template.md
│   │   └── evals/
│   │       └── evals.json
│   │
│   ├── dialogue-prep/               # 台词预处理与字幕生成
│   │   ├── SKILL.md
│   │   ├── references/
│   │   │   └── subtitle-style-guide.md # 字幕样式规范
│   │   ├── templates/
│   │   │   ├── subtitle-srt-template.txt
│   │   │   └── subtitle-ass-style.ass
│   │   └── evals/
│   │       └── evals.json
│   │
│   ├── libtv-adapter/               # LibTV 平台适配（agent-im 会话式）
│   │   ├── SKILL.md                 # 【自研】适配 AI-DramaCore 触发场景与数据契约
│   │   ├── scripts/
│   │   │   ├── libtv_api.py         # 【复用改造】基于 libtv-skill/_common.py：鉴权从环境变量改为读取 config/accounts.json
│   │   │   ├── libtv_upload.py      # 【复用改造】基于 libtv-skill/upload_file.py：OSS 上传逻辑不变
│   │   │   ├── libtv_download.py    # 【复用改造】基于 libtv-skill/download_results.py：输出目录改为 assets/videos/<project-id>/
│   │   │   └── libtv_submit.py      # 【自研】GenerationPrompt → 自然语言消息 → 调用 libtv_api.py.create_session()
│   │   ├── references/
│   │   │   ├── libtv-api-reference.md # 【复用整理】整理自 libtv-skill/SKILL.md 和 README.md
│   │   │   ├── message-assembly-rules.md  # 【自研】短剧场景的自然语言消息组装规则
│   │   │   └── research-notes.md      # 调研原始记录
│   │   ├── templates/
│   │   │   ├── libtv-message-template.md  # 【自研】自然语言消息模板
│   │   │   └── generation-prompt-template.md # 【复用】内部 JSON 契约模板（复用 data-model.md）
│   │   └── evals/
│   │       └── evals.json
│   │
│   ├── wan27-adapter/               # Wan 2.7 平台适配（REST API）
│   │   ├── SKILL.md
│   │   ├── scripts/
│   │   │   ├── wan_submit.py          # 组装参数并提交
│   │   │   ├── wan_poll.py            # 异步状态轮询
│   │   │   └── wan_download.py        # 结果下载与本地备份
│   │   ├── references/
│   │   │   ├── wan-api-reference.md   # Segmind/fal.ai/OpenRouter 参数对照
│   │   │   ├── param-assembly-rules.md    # 结构化参数组装规则
│   │   │   └── research-notes.md      # 调研原始记录
│   │   ├── templates/
│   │   │   ├── wan-params-template.md     # 【自研】t2v/i2v/r2v/videoedit 参数模板
│   │   │   └── generation-prompt-template.md # 【复用】内部 JSON 契约模板（复用 data-model.md，不单独维护）
│   │   └── evals/
│   │       └── evals.json
│   │
│   ├── video-assembler/             # 视频组装（字幕烧录）
│   │   ├── SKILL.md
│   │   ├── scripts/
│   │   │   └── burn-subtitle.sh     # ffmpeg 字幕烧录脚本
│   │   ├── references/
│   │   │   └── ffmpeg-params.md     # ffmpeg 参数参考
│   │   └── evals/
│   │       └── evals.json
│   │
│   └── account-manager/             # 账号管理与链接持久化
│       ├── SKILL.md
│       ├── references/
│       │   └── account-config-template.yaml # 账号配置模板
│       └── evals/
│           └── evals.json
│
├── data/                            # 运行时数据（JSON + Markdown）
│   ├── projects/                    # 项目级数据
│   │   └── <project-id>/            # 每个短剧项目一个目录
│   │       ├── meta.json            # 项目元信息
│   │       ├── creative-task.json
│   │       ├── topic-options.json
│   │       ├── characters.json
│   │       ├── world-settings.json
│   │       ├── episodes.json
│   │       ├── scenes.json
│   │       ├── consistency-reports.json
│   │       ├── review-history.json
│   │       ├── shot-plans.json
│   │       ├── dialogue-segments.json
│   │       ├── subtitles/           # 字幕文件（SRT/ASS）
│   │       ├── generation-jobs.json
│   │       └── links.json           # 持久化链接与溯源链
│   │
│   └── knowledge/                   # 知识资产目录（Markdown 为主）
│       ├── internal/                # 内部沉淀资产
│       │   ├── requirements/        # 需求模板（Markdown）
│       │   ├── topics/              # 选题模板
│       │   ├── characters/          # 角色模板
│       │   ├── worlds/              # 世界观模板
│       │   ├── episodes/            # 剧情结构模板
│       │   ├── dialogues/           # 台词风格参考
│       │   ├── shots/               # 分镜规则
│       │   └── platform-effects/    # 平台效果参考
│       └── external/                # 外部导入资产
│           ├── prompt-library/      # 提示词库
│           ├── methodologies/       # 创作方法论
│           ├── platform-rules/      # 平台规则文档
│           ├── competitor-analysis/ # 竞品分析
│           └── brand-guides/        # 风格品牌指南
│
├── assets/                          # 生成的多媒体资源
│   ├── images/                      # 参考图片/关键帧
│   ├── videos/                      # 视频片段
│   └── subtitles/                   # 字幕文件副本
│
└── config.yaml                      # 全局配置
```

**结构决策说明**：
- 每个 skill 为独立目录，符合 `skill-authoring` 的"一个 skill 一个目录"原则
- `SKILL.md` 只放高频决策、主流程和强约束；低频详细资料下沉到 `references/`
- 标准输出格式和模板放在 `templates/`，确保 skill 输出结构一致
- 确定性操作（如 ffmpeg 字幕烧录）封装为 `scripts/` 脚本，由 Agent 调用
- 运行时数据完全文件化：JSON 存结构化数据，Markdown 存知识，无需数据库
- 知识资产以 Markdown 文件组织，按类型分目录，便于人工查看和 Git 版本管理

---

## 复杂度追踪

| 偏离项 | 为何需要 | 更简单的替代方案为何被拒绝 |
|--------|----------|------------------------|
| 8 个 skill（数量较多） | 用户明确要求一次性覆盖创作中枢、生产工厂、知识资产三条链路；平台适配按厂家拆分为独立 skill，避免受限于单一平台的 API 变化 | 合并为更少 skill 会导致 `SKILL.md` 膨胀、触发场景混乱、references/ 难以维护；平台 API 变更时影响范围过大 |
| 复用 libtv-skill 核心脚本 | LibTV 官方 skill 的 `_common.py`/`upload_file.py`/`download_results.py` 已经完整实现 agent-im API 的鉴权、会话、上传、轮询、下载逻辑，且使用 Python 标准库无额外依赖 | 重新实现：重复劳动，且难以保证与官方 API 行为一致；直接原样使用：SKILL.md 和鉴权方式与 AI-DramaCore 体系不匹配 |
| JSON + Markdown 文件存储（无数据库） | 用户明确要求不用 SQLite；JSON 便于 Agent 直接读写，Markdown 便于人工查看；知识资产天然适合 Markdown | 统一用 SQLite：违反用户明确要求；统一用 Markdown：结构化数据查询和校验困难 |
| 每个 skill 独立目录 + 渐进披露 | 遵循 `skill-authoring` 规范；`SKILL.md` 保持精简（<500 行），细节下沉到 `references/`，降低 Agent 上下文负担 | 全部放在一个 `SKILL.md` 中：文件爆炸、Agent 难以定位、维护困难 |

---

## 关键技术决策说明

### 1. 为何不用 Pydantic / SQLite / Web 框架？

Skill 的核心是**指令与知识**，不是代码。Agent 读取 `SKILL.md` 后按指令执行任务，产出写入 JSON/Markdown 文件即可。Pydantic 是 Python 数据建模库，与 skill 的核心思想无关。SQLite 是关系型数据库，而 skill 的产出是文件，Agent 直接读写 JSON/Markdown 即可，无需查询语言。Web 框架（FastAPI/Flask）引入 HTTP 层和路由，与 skill 的文件驱动理念冲突。

### 2. 为何 AIGC 平台选 LibTV + Wan 2.7，不用 Kling？

LibTV 的核心优势是**原生音视频联合生成**：音频（对话、音效、配乐）和视频在同一生成过程中同步产出，支持 8+ 语言的音素级口型同步，无需后期配音。这对短剧的对话场景至关重要。Wan 2.7 作为备选平台，在特定风格或运动效果上可能更优。Kling 虽在视频质量上有竞争力，但其音频能力有限（仅支持少量语言的对话），不满足短剧对多角色对话和口型同步的需求。

### 3. 字幕格式为何选 SRT + ffmpeg force_style？

SRT 是纯文本格式，Agent 程序化生成最简单（只需时间戳和台词文本）。ffmpeg 的 `subtitles` filter 支持在烧录时通过 `force_style` 参数覆盖字体、大小、颜色、描边、阴影、位置，完全满足短剧字幕的视觉需求。ASS 虽样式更丰富，但文件结构复杂（需 Script Info、V4+ Styles、Events 三段式），增加 `dialogue-prep` skill 的实现负担，收益不成比例。

### 4. Skill 如何触发与编排？

Skill 之间没有代码调用关系，完全通过**文件状态**驱动：

1. 用户表达意图（如"开始创作一个新短剧"），Agent 匹配 `creative-hub` skill 的触发场景
2. Agent 读取 `skills/creative-hub/SKILL.md`，按指令执行需求解析 → 选题 → 人设 → 分集 → 剧本 → 一致性检查 → 审阅
3. 每步产出写入 `data/projects/<id>/` 下的 JSON 文件（如 `scenes.json`）
4. 当 `scenes.json` 和 `characters.json` 确认存在时，触发下游 `shot-planning` skill
5. `shot-planning` 产出 `shot-plans.json`，然后并行触发 `image-generation` 和 `dialogue-prep`（两者互不依赖）
6. 当 `shot-plans.json`、`images/`、`dialogue-segments.json`、`subtitles/` 全部就绪时，根据目标平台触发 `libtv-adapter` 或 `wan27-adapter`
7. `libtv-adapter` / `wan27-adapter` 产出 `generation-jobs.json`，提交对应平台 API，生成视频后触发 `video-assembler`
8. `video-assembler` 调用 `scripts/burn-subtitle.sh`（ffmpeg），产出带字幕的最终视频

编排规则写入每个 skill 的 `SKILL.md` 中，作为"何时触发"和"前置条件"的一部分。

---

## Phase 0 与 Phase 1 产出规划

| 阶段 | 产出文件 | 内容 |
|------|---------|------|
| Phase 0 | `research.md` | 技术调研：LibTV API 详情、Wan 2.7 API 对比、ffmpeg 字幕烧录参数、JSON/Markdown 文件 Schema 设计 |
| Phase 1 | `data-model.md` | 全部数据实体（CreativeTask, ShotPlan, GenerationPrompt 等）的 JSON Schema 定义、字段说明、校验规则 |
| Phase 1 | `contracts/` | Skill 间数据契约：每个 skill 的输入输出 JSON 格式、文件路径约定、错误码 |
| Phase 1 | `quickstart.md` | 从安装到完成第一条创作链路的完整步骤 |
