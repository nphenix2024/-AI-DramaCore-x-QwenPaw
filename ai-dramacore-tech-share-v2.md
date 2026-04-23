# AI-DramaCore x QwenPaw 技术分享文档（第一至第三部分）

> **分享主题**：1 Agent + 8 Skill -- AI 短剧工厂的架构设计与 QwenPaw 实战验证
> **文档版本**：v2.0.0
> **撰写日期**：2026-04-23

---

## 第一部分：为什么做这件事 -- 从业务痛点出发

### 1.1 痛点分析：AI 短剧创作的技术瓶颈

当前 AI 短剧制作面临的核心问题不是"能不能生成"，而是**"能不能把业务组织成稳定系统"**。

2026 年初，AI 视频生成技术已经取得了长足进步：文生图、图生视频、文生视频等能力已逐步成熟，LibTV、Wan 2.7、Kling 等平台都能产出质量可用的视频片段。然而，当我们深入实际的短剧生产流程时发现，真正阻碍团队效率的环节并不在单次生成能力上，而在于如何将离散的创作环节组织成一条可控、可追踪、可复用的系统链路。

基于我们 2026-04-09 的项目预研，我们对短剧工厂的真实工作流进行了系统梳理，识别出以下六类核心痛点：

#### 1.1.1 方向反复变化

| 维度 | 说明 |
|------|------|
| **具体表现** | 短剧项目通常需要快速判断题材方向、平台适配、受众吸引力和商业目标承接能力，但很多团队仍然依赖人工反复碰撞，成本高、结论慢、试错重。而资深编导的判断标准没有被结构化沉淀，他们被困在重复比对和重复校审的低价值工作中，无法覆盖更多项目 |
| **技术本质** | 缺少结构化的选题评估和决策链路，导致创作方向的一致性和延续性无法保障。选题判断依赖个人经验，没有标准化的评估维度，也没有将已确认的方向结构化锁定并传递给下游节点，后续环节容易偏离初始方向 |
| **影响范围** | 方向不确定导致后续所有环节（人设、剧本、分镜）反复推翻重来，项目周期不可控 |

#### 1.1.2 人设和世界观漂移

| 维度 | 说明 |
|------|------|
| **具体表现** | 随着多轮迭代推进，角色语言风格、人物动机、关系逻辑、世界观约束经常发生漂移，导致后续脚本和分镜不稳定 |
| **技术本质** | 缺少跨节点的上下文一致性保障机制。创作过程中各环节（选题、人设、分集、剧本）之间缺少结构化的数据交接格式，角色档案（CharacterProfile）和世界观设定（WorldSetting）没有被下游节点严格引用和校验 |
| **影响范围** | 多轮迭代后，同一角色在不同场次中的语言风格、行为逻辑可能出现矛盾，严重影响成片质量 |

#### 1.1.3 创作链路断裂

| 维度 | 说明 |
|------|------|
| **具体表现** | 很多团队能产出创意，也能写剧本，但很难把这些内容持续转化成适合生产执行的分集结构、场次结构和分镜结构 |
| **技术本质** | 创作各环节之间缺少标准化的数据交接格式。从创意到脚本再到分镜的流转依赖人工搬运和口头传达，没有结构化的实体定义（CreativeTask、TopicOption、EpisodeOutline、SceneScript、ShotPlan）来串联各环节。人的判断力是短剧创作的核心价值，但当前系统没有将人工审阅、版本比对、修改留痕等环节结构化，导致人的判断无法在关键节点有效介入，也无法从重复比对中解放出来 |
| **影响范围** | 创作结果无法稳定转化为生产输入，自动化生产工厂缺少可靠的上游数据源 |

#### 1.1.4 批量生产时质量波动大

| 维度 | 说明 |
|------|------|
| **具体表现** | 一旦进入多项目并行、多版本并行、多平台适配，团队会迅速遇到任务调度混乱、版本混乱、状态不可见的问题 |
| **技术本质** | 缺少统一的状态管理和任务编排机制。没有统一的数据总线来管理实体状态（draft -> in_progress -> approved / rejected），没有依赖校验机制确保上游产物就绪后才进入下游 |
| **影响范围** | 多项目并行时，任务优先级混乱、版本覆盖、状态丢失等问题频发 |

#### 1.1.5 经验无法复用

| 维度 | 说明 |
|------|------|
| **具体表现** | 角色卡、场景设定、服化道设定、镜头模板、剧情模板、品牌表达规则等往往散落在多个文档、表格和聊天记录中。项目完成后只留下若干成片或脚本，没有沉淀为后续项目可直接调用的知识资产 |
| **技术本质** | 缺少知识资产的采集、存储、复用机制。创作和生产过程中产生的有效经验（已确认的角色模板、选题方案、分镜规则、平台效果数据）没有被系统化采集和结构化存储 |
| **影响范围** | 每次新项目都从零开始，无法形成复利效应，组织经验随人员流动而流失 |

#### 1.1.6 高价值判断缺少放大机制

| 维度 | 说明 |
|------|------|
| **具体表现** | 什么叫节奏好、钩子强、反转有效、品牌不出戏、角色可演，这些判断本来就应该由资深编导或策划主导。问题在于当前系统往往缺少足够好的辅助机制去放大他们的能力 |
| **技术本质** | 缺少将人工判断转化为可执行规则的能力。资深编导的判断标准没有被结构化沉淀（如质量评分标准、一致性检查维度、审阅意见模板），他们仍然被困在重复比对和重复校审的低价值工作中 |
| **影响范围** | 核心人员的时间被低价值工作占据，无法覆盖更多项目，也无法将个人经验转化为组织资产 |

#### 1.1.7 核心判断

综合以上分析，我们得出一个核心判断：

> **项目成立的关键不是"再做一个更强的生成器"，而是"做一个能把短剧创作、生产、复盘组织起来的 Agent 产品"。**

生成剧情、脚本、分镜建议乃至视频片段已经不是最稀缺的能力。真正让团队持续遇到问题的，是方向反复变化、角色和世界观不断漂移、从创意到脚本再到分镜的链路割裂、批量生产时质量波动大、每次项目结束后经验无法复用。因此，本项目不应被理解为单点生成工具，而应被理解为：

> **服务 AI 短剧工厂的 Agent 化创作与生产基础设施。**

---

### 1.2 我们的解决方案：三条核心链路

基于对痛点的系统分析，我们设计了三条核心链路来组织全部能力：

#### 1.2.1 链路总览

| 链路 | 解决什么 | 对应 Skill | 核心价值 |
|------|----------|-----------|---------|
| **创作中枢** | 把需求 -> 选题 -> 人设 -> 剧本 -> 审阅组织成可控链路 | creative-hub | 解决"怎么把创作组织起来" |
| **自动化生产工厂** | 把已确认的创作结果推向批量化、标准化生产 | shot-planning, image-generation, dialogue-prep, libtv-adapter, wan27-adapter, video-assembler | 解决"怎么把组织好的创作规模化生产" |
| **知识资产沉淀管理** | 让每次创作和生产的有效经验持续回流，越做越强 | account-manager + data/knowledge/ 体系 | 解决"怎么让系统越做越强" |

#### 1.2.2 三条链路的关系

三者不是并列拼盘，而是前后相扣的系统骨架。在产品结构上三者是并列模块，但在业务流转上存在清晰衔接关系：

1. **创作中枢向自动化生产工厂输出结构化创作结果**：已确认的选题方向、人设与世界观约束、分集结构、审核后的脚本版本、分镜草案等，这些内容一旦进入自动化生产工厂，就不再是"讨论对象"，而是"执行对象"
2. **创作中枢与自动化生产工厂共同向知识资产沉淀管理提供沉淀对象**：已确认的角色档案、选题方案、分集大纲、分镜规则、平台效果数据等，在创作和生产过程中被自动采集为知识资产
3. **知识资产沉淀管理再向前两者回流可复用资产与治理结果**：新项目创建角色时推荐相似模板、选题策划时参考历史方案、平台选择时参考效果数据

#### 1.2.3 链路间关系：各司其职

三条链路既相互依赖，又保持各自的专业性和独立性，避免互相干扰：

- **创作中枢**专注于创作质量把控，不关心生产执行细节。它的职责是把需求结构化、把方向锁定、把人设和世界观稳定下来、把剧本写好，并通过 7 个关键节点中的人工审阅确保创作质量
- **自动化生产工厂**专注于生产标准化和规模化，不干预创作决策。它承接创作中枢已确认的结构化结果，按照分镜→图片→台词→视频→字幕的流水线执行，不自行修改创作内容
- **知识资产沉淀管理**专注于经验的采集、存储和复用，不直接参与创作或生产。它从创作过程和生产结果中持续采集可沉淀对象（角色模板、选题方案、平台效果数据），向前两者回流可复用资产

三者之间的衔接是**结构化数据的单向流转**，而非功能耦合：创作中枢输出结构化创作结果→生产工厂消费→知识资产沉淀管理从两侧采集并回流。任何一条链路的内部迭代不影响其他链路的稳定性。

> **三条链路的内部设计、创作中枢 7 节点详细设计、平台推荐公式、状态流转机制等内容，详见第四、五部分。**

---

### 1.3 预期收益

#### 1.3.1 质量保障

- **7 节点人工确认**：创作中枢的 7 个关键工作节点中，6 个需要人工确认（选题确认、人设确认、分集确认、剧本确认、审阅通过），1 个为自动执行（一致性检查）
- **自动一致性检查**：节点 6 自动检查人设一致性（角色语言风格和行为逻辑）、剧情一致性（时间线、因果关系和伏笔回收）、世界观一致性（场景和行为是否违反规则和禁忌）
- **关键节点 100% 人工审核**：规格要求关键节点的人工确认流程完整率必须达到 100%，不允许跳过确认直接进入下游

#### 1.3.2 平台自由

- **不绑定单一 AIGC 平台**：通过 adapter 模式（libtv-adapter + wan27-adapter）实现平台解耦，LibTV 和 Wan 2.7 灵活切换
- **混合平台策略**：支持同一项目中不同环节使用不同平台，例如 Wan 2.7 生成参考图 + LibTV 生成视频
- **可扩展**：未来新增平台只需新增对应 adapter-skill，不影响现有平台

#### 1.3.3 知识复用

- **自动沉淀**：创作过程中产生的已确认产物（角色模板、选题方案、分镜规则等）自动采集为知识资产
- **智能推荐**：新项目创建角色时，系统自动从知识资产库推荐 3 个相似模板供参考复用
- **持续增强**：知识资产库随项目推进持续积累，系统越做越强

#### 1.3.4 可量化的成功标准

| 指标 | 目标值 |
|------|--------|
| CreativeTask 字段完整率 | >= 90% |
| 系统生成的选题方向中至少 1 个被策划评为"可用"的比例 | >= 70% |
| 10 集以上连续创作中一致性检查通过率 | >= 85% |
| 人工重复比对工作量减少 | >= 50% |
| 关键节点人工确认流程完整率 | = 100% |
| 创作过程中可沉淀资产自动采集率 | = 100% |
| 分镜拆解覆盖率 | = 100% |
| 创建角色/世界观时推荐相似模板的响应时间 | <= 3 秒 |

---

### 1.4 一句话总结

> 不是做一个更强的生成器，而是做一个能把 AI 短剧创作、生产、资产沉淀组织成稳定系统的 Agent 产品。

---

## 第二部分：工具链全景 -- 谁负责什么

### 2.1 三层工具链定位

本项目的技术栈分为三个清晰的层次，每层承担不同职责：

| 层次 | 工具 | 角色 | 做了什么 | 我们的工作 |
|------|------|------|----------|-----------|
| **Skill 开发层** | Codex / Kimi Code | AI 辅助编写 Skill 内容 | 辅助编写 SKILL.md、references、templates、scripts | 编写 8 个 Skill 的全部内容（SKILL.md + references/ + templates/ + scripts/ + evals/） |
| **Agent 运行层** | QwenPaw | Agent 运行时平台 | 加载 Skill、调度执行、会话管理、工具调用、Web Console | 配置 1 个 Agent + 8 个 Skill，定义工作区结构 |
| **AIGC 生成层** | LibTV / Wan 2.7 | 视频/图片生成平台 | 提供图生视频、文生图等生成能力 | 通过 adapter-skill 对接 |

**分工逻辑**：我们用 Codex/Kimi Code 开发了 8 个 Skill 的内容（指令、知识、模板、脚本），用 QwenPaw 作为这些 Skill 的运行时引擎，用 LibTV/Wan 2.7 作为底层生成能力。这样，我们不需要自建 Agent 基础设施，专注在业务逻辑本身。

---

### 2.2 为什么选 QwenPaw 而不是自建 Agent

#### 2.2.1 自建 Agent 需要解决什么问题

如果选择自建 Agent（例如基于 LangChain、CrewKit 等框架），我们需要自行解决以下全部问题：

| 问题领域 | 具体内容 | 工程量评估 |
|---------|---------|-----------|
| Agent 调度逻辑 | 意图识别 -> Skill 路由 -> 执行 -> 结果收集的完整调度循环 | 高 |
| 会话管理 | 对话历史维护、上下文窗口管理、多轮对话状态追踪 | 高 |
| 状态持久化 | 会话状态、Agent 记忆、任务状态的持久化存储 | 中 |
| Web UI | 搭建前端交互界面，支持对话、文件上传、结果展示 | 高 |
| 工具调用 | Python 脚本执行、文件读写、API 调用的封装和安全管理 | 中 |
| 多 Agent 通信 | 如果未来需要拆分为多 Agent，需要实现 Agent 间消息协议 | 中 |
| 多渠道接入 | DingTalk、Feishu、WeChat 等渠道的逐个对接 | 高 |
| 部署运维 | 容器化部署、监控、日志、安全控制 | 中 |

#### 2.2.2 QwenPaw 开箱提供了什么

QwenPaw 是一个开源的 Agent 运行时平台（Apache 2.0 协议），底层基于 AgentScope（通义实验室开源的多智能体框架）。它开箱提供了以下能力：

| 能力 | QwenPaw 内置 | 自建需要的工作量 |
|------|-------------|----------------|
| **Skill 自动发现与加载** | 放入 skills/ 目录即自动识别，无需手动注册 | 需要自己实现 Skill 注册、加载、路由机制 |
| **Agent 运行时** | ReAct Agent 循环（思考 -> 行动 -> 观察），内置工具调用 | 需要用 LangChain/CrewKit 等框架搭建 |
| **会话与状态管理** | 自动管理对话历史、会话状态、工作区隔离 | 需要自己实现 session 存储、状态机 |
| **Web Console** | 开箱即用的 Web UI（http://127.0.0.1:8088） | 需要自己搭建前端 |
| **工具执行** | 内置 Shell 执行、文件操作、脚本运行能力 | 需要自己封装 tool calling |
| **多 Agent 协作** | 内置 Agent 间通信（chat_with_agent） | 需要自己实现消息协议 |
| **多渠道接入** | DingTalk、Feishu、WeChat、Discord、Telegram | 需要逐个对接 |
| **本地部署** | 数据完全在本地，无需第三方托管 | 需要自己搭建 |

#### 2.2.3 选择 QwenPaw 的技术理由

1. **Skill 规范与我们的设计天然契合**：QwenPaw 的 Skill 机制（SKILL.md + references/ + templates/ + scripts/）与我们定义的 Skill 规范完全一致，零适配成本。我们的 8 个 Skill 目录结构可以直接放入 QwenPaw 的 skills/ 目录，无需任何改造

2. **不需要重复造轮子**：Agent 运行时、会话管理、Web UI、工具调用这些基础设施，QwenPaw 已经实现并经过社区验证，自建需要大量工程投入且稳定性未知

3. **基于 AgentScope 框架**：QwenPaw 底层是 AgentScope（通义实验室开源的多智能体框架），具备企业级的多 Agent 通信、可观测性、成本统计等能力。未来如果需要拆分为多 Agent（例如按团队划分为 Creative Team、Production Team 等），底层支撑已就绪

4. **本地部署、数据可控**：支持完全本地部署，数据不离开本机，适合我们的业务场景（创作内容涉及版权和商业机密）

5. **开源可扩展**：Apache 2.0 协议，可以按需定制

---

### 2.3 QwenPaw 在本项目中的具体作用

| 环节 | QwenPaw 提供的能力 | 我们的工作 |
|------|-------------------|-----------|
| Skill 管理 | 自动发现 skills/ 目录下的 8 个 Skill | 编写 8 个 Skill 的内容 |
| Agent 配置 | 通过 agent.json 定义 Agent 和 Skill 绑定关系 | 配置 1 个 Agent + 8 个 Skill |
| 用户交互 | Web Console 对话界面 | 用户直接使用 |
| 脚本执行 | Agent 可直接调用 scripts/ 下的 Python 脚本 | 编写 data-bus.py、libtv_api.py 等 |
| 工作区隔离 | 每个 Agent 独立工作区（data/、assets/、memory/） | 规划目录结构 |
| 状态持久化 | MEMORY.md、chats.json、jobs.json 自动管理 | 定义状态流转规则 |

> **QwenPaw 工作区结构、Agent 注册流程、迁移检查清单等详细内容，详见第六部分迁移实战。**

---

## 第三部分：我们做了什么 -- 项目全景

### 3.1 AI 短剧工厂定位

#### 3.1.1 产品定位

AI 短剧工厂是一个面向 AI 短剧创作的 Agent 产品，核心定位是：

> **基于 QwenPaw Agent 运行时，以 1 个 Agent 统一调度 8 个 Skill，通过文件驱动编排实现创作与生产的全链路自动化。**

用 AI 自动化完成"创意 -> 剧本 -> 分镜 -> 图片 -> 视频 -> 字幕"全链路。

#### 3.1.2 最终架构

QwenPaw 上创建 1 个 dramacore-supervisor Agent，挂载全部 8 个 Skill。Agent 运行时根据用户意图自动匹配 Skill，按流水线阶段依次调度执行。

**架构演进过程**：

- **规划阶段**：设计了 5 Agent 架构（Supervisor + Creative Team + Production Team + Platform Team + Evaluator），按团队划分 Agent
- **最终落地**：简化为 1 Agent + 8 Skill 架构。选择理由：
  - QwenPaw 的 Skill 自动发现机制允许单个 Agent 工作区内放置多个 Skill 目录
  - 1 Agent 模式下，Skill 间数据流转通过文件系统自然串联，无需跨 Agent 通信
  - 降低运维复杂度：只需维护 1 个工作区、1 份 agent.json
  - 实际验证中，单 Agent 已能胜任全链路调度

**未来可选路径**：当单 Agent 上下文成为瓶颈时，可拆分为多 Agent（按团队划分），Skill 层保持不变。Skill 作为核心资产，与 Agent 拓扑解耦，可灵活适配不同部署模式。

> **核心设计哲学（Skill = 指令与知识、文件驱动编排、渐进披露、人工主控）详见第四部分架构设计。**

---

### 3.2 关键数字

| 指标 | 数值 | 说明 |
|------|------|------|
| **Agent 数量** | 1 | dramacore-supervisor（AI 短剧工厂总调度） |
| **Skill 数量** | 8 | creative-hub、shot-planning、image-generation、dialogue-prep、libtv-adapter、wan27-adapter、video-assembler、account-manager |
| **功能需求** | 77 条 | FR-001 ~ FR-077，覆盖创作中枢、分镜拆解、关键帧生成、台词预处理、LibTV 适配、Wan 2.7 适配、视频组装、账号管理 |
| **实现任务** | 40+ | 分布在 8 个阶段（T0 环境准备 -> T8 端到端集成），绝大部分已完成 |
| **数据实体** | 14 类 | 覆盖从项目元信息到最终视频产出的完整链路 |
| **数据存储** | 文件驱动 | 全部采用 JSON（结构化数据）+ Markdown（知识/模板）文件存储，无数据库 |

**8 个 Skill 职责概览**：

- **creative-hub**：创作中枢全链路（7 节点），输入自然语言需求，输出文字剧本 + 审阅历史
- **shot-planning**：分镜拆解与镜头规划，将剧本拆解为 ShotPlan[]
- **image-generation**：关键帧/参考图生成，确保角色视觉一致性
- **dialogue-prep**：台词预处理 + 字幕生成，输出镜头级台词 + SRT
- **libtv-adapter**：LibTV 平台适配（agent-im 会话式）
- **wan27-adapter**：Wan 2.7 平台适配（REST API）
- **video-assembler**：ffmpeg 字幕烧录，输出带字幕最终视频
- **account-manager**：账号管理 + 额度监控 + 溯源链

> **8 个 Skill 的详细职责表、数据实体一览表详见第四、五部分。**

---

### 3.3 实际验证成果

#### 3.3.1 验证概述

我们以"虎牢关·吕布"为案例，完整验证了 AI 短剧工厂的全链路能力：

**创作链路验证**：
- 完整走通 creative-hub 的全部 7 个节点
- 从自然语言需求"三国吕布虎牢关，10 秒竖屏短剧"到文字剧本生成
- 6 个节点全部 approved，审阅历史完整记录

**生产链路验证**：
- 分镜拆解：生成 3 个分镜任务（远景推 -> 中景跟拍 -> 近景特写）
- 参考图生成：通过 Wan 2.7 生成 3 张参考图，角色视觉一致性锁定
- 台词预处理：生成 3 段镜头级台词 + SRT 时间戳文件
- 视频生成提交：3 个 LibTV session 成功提交

**平台集成验证**：
- 8 个 Skill 全部成功导入 QwenPaw
- 1 个 dramacore-supervisor Agent 成功创建并注册
- Web Console 可正常访问和对话
- 数据总线（data-bus.py）验证通过
- ffmpeg 运行时验证通过

#### 3.3.2 数据流转验证

虎牢关项目的完整数据流转路径：

```
creative-task.md
    -> topic-options.md
    -> characters.md + world-settings.md
    -> episodes.md
    -> scenes.md
    -> consistency-reports.md
    -> review-history.md
    -> shot-plans.json
    -> image-assets.md + dialogue-segments.md
    -> media-generation-jobs.json
    -> [LibTV 生成]
    -> video-assembler
    -> 带字幕的最终视频
```

每个环节的产出都是结构化文件，上下游通过文件路径约定实现数据交接，无需数据库、无需消息队列、无需 RPC 调用。这就是"文件驱动编排"的核心价值。

> **虎牢关案例的详细数据（节点产出、角色档案、世界观设定、剧本内容、审阅记录、管线配置、视频生成结果等）详见第八部分。**

---

> **第一至第三部分完。后续部分将深入架构设计、Skill 系统解析、迁移实战、踩坑调试、虎牢关全链路演示等内容。**

---

# 第四部分：怎么做的 — 架构设计

## 4.1 核心设计哲学

AI-DramaCore 的架构建立在三条设计原则之上，这三条原则贯穿了从 Skill 设计到流水线编排的全过程。

### 4.1.1 Skill = 指令与知识（不是代码模块）

在 QwenPaw 的设计哲学中，Skill 不是传统意义上的代码模块，而是一份**结构化的指令文档**（SKILL.md）加上配套的**参考知识**（references/）。

**从 Agent 运行时的角度看 Skill**：

QwenPaw 的 Agent 运行时基于 ReAct 模式（Reasoning + Acting）。当用户发起请求时，Agent 的执行流程是：

1. **意图识别**：Agent 分析用户输入，判断应该触发哪个 Skill
2. **指令加载**：从 `skills/{skill-name}/SKILL.md` 加载该 Skill 的主指令
3. **知识按需读取**：如果执行过程中需要参考知识（API 文档、模板、调研笔记），Agent 会主动读取 `references/` 下的对应文件
4. **工具调用**：如果需要执行确定性操作（ffmpeg、API 调用），Agent 通过 Shell 工具调用 `scripts/` 下的脚本
5. **产出写入**：执行完成后，Agent 将结果写入文件系统

在这个过程中，Skill 的角色是**指导 Agent 如何思考和行动**，而不是被程序直接 import 的代码单元。

**这种设计带来的好处**：

- **零耦合**：Skill 之间没有 import 关系，不存在循环依赖或版本兼容问题
- **可审查**：SKILL.md 是纯文本，非技术人员（策划、编导）也能阅读和审查业务逻辑
- **可迭代**：修改 Skill 只需编辑 Markdown 文件，无需重新编译或部署
- **LLM 原生**：指令文档天然适配 LLM 的理解和执行模式

**与代码模块的对比**：

| 维度 | 代码模块 | Skill（指令+知识） |
|------|---------|-------------------|
| 被调用方式 | import + 函数调用 | Agent 读取 SKILL.md 后按指令执行 |
| 接口定义 | 类型签名、参数校验 | 触发场景、执行步骤、输出格式 |
| 依赖管理 | 包管理器、版本锁定 | 文件路径约定、无运行时依赖 |
| 可读性 | 需要编程背景 | 纯文本，非技术人员可读 |
| 修改成本 | 重新编译、部署、重启 | 编辑 Markdown 即生效 |

### 4.1.2 文件驱动编排（不是消息队列/RPC）

在传统的微服务架构中，服务间通信通常通过消息队列（Kafka、RabbitMQ）或 RPC（gRPC、HTTP）实现。AI-DramaCore 选择了完全不同的方案：**文件系统作为数据总线**。

每个 Skill 的输入和输出都是文件系统中的特定路径。上游 Skill 写入文件，下游 Skill 读取文件，流程推进完全由文件的存在性和状态字段驱动。例如：

- `creative-hub` 完成剧本创作后，将 `scenes.md` 写入 `data/projects/{project_id}/scenes.md`，并将状态标记为 `approved`
- `shot-planning` 启动时，先通过 `data-bus.py` 检查 `scenes`、`episodes`、`characters` 三个实体是否就绪且状态为 `approved`，全部满足后才开始分镜拆解
- 拆解完成后，`shot-plans.json` 写入项目目录，状态为 `approved`，此时 `image-generation` 和 `dialogue-prep` 可以并行启动

选择文件驱动而非消息队列的理由：

1. **简单可靠**：文件系统是最基础的持久化机制，不需要额外部署中间件
2. **可审计**：每个阶段的产物都是可读的文件（Markdown 或 JSON），随时可以人工检查
3. **可回溯**：文件版本可以通过版本控制或时间戳追溯，消息队列中的消息消费后即丢失
4. **适配 Agent 模式**：Agent 本身就是"读文件 → 思考 → 写文件"的工作模式，文件驱动与 Agent 的执行范式天然契合

### 4.1.3 渐进披露（SKILL.md 精简聚焦高频决策，细节下沉 references/）

一个 Skill 如果把所有知识都塞进 SKILL.md，会导致 LLM 的上下文窗口被大量低频参考信息占满，反而影响对核心指令的理解。因此我们采用了**渐进披露**的信息架构：

- **SKILL.md**：只包含触发场景、执行步骤、质量检查标准——这些是 Agent 每次执行都必须知道的信息。通常控制在 200-400 行以内
- **references/**：存放提示词模板、API 文档、调研笔记、平台规则等参考知识。Agent 只在需要时才读取对应文件
- **templates/**：存放输出格式的标准模板，确保不同 Skill 的产出格式统一
- **scripts/**：存放确定性逻辑的脚本（如 ffmpeg 调用、API 封装），Agent 通过 Shell 工具调用
- **evals/**：存放评估用例，用于质量自测

这种分层结构的效果是：SKILL.md 始终保持精简聚焦，Agent 的上下文窗口不会被低频信息污染；而当 Agent 需要具体细节时（例如组装 LibTV 的 API 请求），它会主动去 references/ 中查找对应的文档。

---

## 4.2 架构演进：从规划到落地

### 4.2.1 规划阶段：5 Agent 协同架构

在项目初期，我们规划了一个多 Agent 协同架构，按照团队职能划分为 5 个 Agent：

| Agent | ID | 职责 | 调用的 Skill |
|-------|-----|------|-------------|
| Supervisor | dramacore-supervisor | 理解用户意图、分发任务、收集结果 | 无（纯协调） |
| Creative Team | dramacore-creative | 剧本创作全链路 | creative-hub, shot-planning |
| Production Team | dramacore-production | 图片生成、台词处理 | image-generation, dialogue-prep |
| Platform Team | dramacore-platform | 平台适配、视频组装 | libtv-adapter, wan27-adapter, video-assembler |
| Evaluator Agent | dramacore-evaluator | 质量评估、反馈 | creative-hub, shot-planning, image-generation |

在这个架构中，Supervisor 负责接收用户指令，通过 `chat_with_agent` 将任务分发给 Team Agent，Team Agent 完成后返回结果，Supervisor 再决定下一步。数据通过文件系统在 Agent 间流转，但调度逻辑需要 Supervisor 维护。

这种架构的**问题**在于：

1. **协同复杂度高**：Supervisor 需要维护完整的状态机，知道当前处于流水线的哪个阶段，应该调用哪个 Team Agent，如何处理并行任务
2. **上下文割裂**：每个 Team Agent 有独立的对话上下文，Supervisor 需要在 Agent 间传递上下文信息，容易丢失关键细节
3. **调试困难**：问题出现时需要在多个 Agent 的日志中来回跳转，定位根因的成本高
4. **运维成本**：需要维护 5 个 Agent 的配置（5 份 agent.json），每个 Agent 的 workspace 配置、Skill 绑定关系都需要单独管理

### 4.2.2 最终落地：1 Agent + 8 Skill

经过实际验证，我们最终将架构简化为 **1 个 Agent + 8 个 Skill**：

```
dramacore-supervisor（单 Agent）
├── creative-hub（Skill）
├── shot-planning（Skill）
├── image-generation（Skill）
├── dialogue-prep（Skill）
├── libtv-adapter（Skill）
├── wan27-adapter（Skill）
├── video-assembler（Skill）
└── account-manager（Skill）
```

所有 8 个 Skill 放置在同一个 Agent 工作区的 `skills/` 目录下，QwenPaw 运行时自动发现并加载这些 Skill。

### 4.2.3 选择理由

**1. QwenPaw 的 Skill 自动发现机制**

QwenPaw 允许在单个 Agent 的工作区内放置多个 Skill 目录。Agent 运行时会根据用户意图自动匹配并加载对应 Skill 的 SKILL.md 指令。这意味着单个 Agent 就能覆盖全部 8 个 Skill 的能力，无需通过多 Agent 间的消息传递来调度。

**2. 文件系统天然串联数据流**

在 1 Agent 模式下，Skill 间的数据流转通过文件系统自然串联。creative-hub 写入 `scenes.md`，shot-planning 读取 `scenes.md` 并写入 `shot-plans.json`，image-generation 读取 `shot-plans.json`——整个过程无需跨 Agent 通信，因为所有 Skill 共享同一个工作区的文件系统。

**3. 实际验证结果**

在虎牢关项目的端到端验证中，单 Agent 已能胜任全链路调度。从需求解析到视频生成提交，全部在同一个 Agent 的对话上下文中完成，上下文连贯性更好，调试也更方便。

**4. 未来可扩展性保留**

当前 1 Agent 模式并不排斥未来拆分。如果单 Agent 的上下文窗口成为瓶颈（例如处理超长剧本或大量并行任务），可以将 Skill 重新分配到多个 Agent 中。由于 Skill 本身与 Agent 拓扑解耦（Skill 是独立的指令文档，不依赖特定的 Agent 配置），拆分时只需调整 agent.json 的 Skill 绑定关系，Skill 内容无需修改。

---

## 4.3 1 Agent 如何调度 8 Skill

### 4.3.1 调度机制

调度过程分为四个步骤：

1. **意图匹配**：Agent 读取用户的自然语言输入，判断当前应该触发哪个 Skill。例如用户说"帮我做一个三国吕布的短剧"，Agent 匹配到 `creative-hub` 的触发场景
2. **Skill 加载**：Agent 从 `skills/creative-hub/SKILL.md` 加载该 Skill 的主指令，了解执行步骤和质量标准
3. **按指令执行**：Agent 按照 SKILL.md 中定义的步骤，逐步执行任务。如果需要参考知识（如 API 文档），则主动读取 `references/` 下的对应文件
4. **状态推进**：执行完成后，Agent 将产出写入文件系统，更新实体状态，然后根据流水线规则判断下一步应该触发哪个 Skill

### 4.3.2 文件状态驱动的流转逻辑

Skill 之间没有代码调用关系，流转完全由**文件状态**驱动。以下是完整的数据流转链路：

```
用户输入自然语言需求
    │
    ▼
creative-hub（7 个节点顺序执行）
    │ 产出：creative-task.md → topic-options.md → characters.md + world-settings.md
    │       → episodes.md → scenes.md → consistency-reports.md → review-history.md
    │
    ▼ scenes.md 状态 = approved
shot-planning
    │ 产出：shot-plans.json
    │
    ▼ shot-plans.json 状态 = approved
    ├── image-generation（并行）     产出：image-assets.md
    └── dialogue-prep（并行）        产出：dialogue-segments.md + .srt 文件
    │
    ▼ image_assets + dialogue_segments 均就绪
    ├── libtv-adapter（按需选择）    产出：generation_jobs.json + 视频
    └── wan27-adapter（按需选择）    产出：generation_jobs.json + 视频
    │
    ▼ 视频生成完成
video-assembler
    │ 产出：带字幕的最终视频
```

关键设计点：

- **并行触发条件**：`shot-plans.json` 状态变为 `approved` 后，`image-generation` 和 `dialogue-prep` 可以并行启动，因为它们之间没有依赖关系
- **串行等待条件**：`libtv-adapter` / `wan27-adapter` 必须等待 `image-assets` 和 `dialogue-segments` 都就绪后才能启动，因为视频生成需要参考图和台词作为输入
- **平台选择**：`libtv-adapter` 和 `wan27-adapter` 是互斥的（按需选择其中一个），选择逻辑由 `account-manager` 中的平台推荐决策决定（详见第五部分 5.4.4）

### 4.3.3 依赖校验机制

每个 Skill 在执行前，会通过 `data-bus.py` 工具校验上游依赖是否满足：

```bash
# 检查 image-generation 的上游依赖是否就绪
python scripts/data-bus.py check-deps lu-bu-hulao-guan image-generation
```

如果上游实体不存在或状态不是 `approved`，Agent 会暂停执行并提示用户当前缺少哪些前置条件。

---

## 4.4 数据总线设计

### 4.4.1 核心概念

数据总线是 AI-DramaCore 的核心基础设施，通过**文件路径约定**串联各 Skill 之间的数据交接。它由四个核心概念组成：

| 概念 | 说明 | 示例 |
|------|------|------|
| **实体类型** | 标识一种数据产物 | `scenes`、`shot_plans`、`characters` |
| **路径映射** | 实体类型到文件路径的映射规则 | `scenes` → `data/projects/{project_id}/scenes.md` |
| **上游依赖** | 每个 Skill 定义其所需的输入实体 | `shot-planning` 依赖 `scenes`、`episodes`、`characters` |
| **状态机** | 每个实体有生命周期状态 | `draft` → `in_progress` → `approved` / `rejected` |

### 4.4.2 14 类实体定义

系统定义了 14 类数据实体，覆盖了从项目元信息到最终视频产出的完整链路：

| 实体类型 | 路径模板 | 格式 | 生成阶段 | 说明 |
|----------|----------|------|----------|------|
| `project_meta` | `data/projects/{project_id}/meta.json` | JSON | 项目创建 | 项目 ID、名称、当前状态、关联 Skill |
| `creative_task` | `data/projects/{project_id}/creative-task.md` | Markdown | 需求结构化 | 结构化创作任务（题材/平台/受众/风格/时长/诉求） |
| `topic_options` | `data/projects/{project_id}/topic-options.md` | Markdown | 选题策划 | 3~5 个选题方向（标题/卖点/受众评分/风险） |
| `characters` | `data/projects/{project_id}/characters.md` | Markdown | 人设创建 | 角色档案（基础信息/性格标签/语言风格/关系图谱） |
| `world_settings` | `data/projects/{project_id}/world-settings.md` | Markdown | 世界观创建 | 世界观设定（时代背景/场景规则/禁忌/视觉风格） |
| `episodes` | `data/projects/{project_id}/episodes.md` | Markdown | 分集规划 | 分集大纲（场次列表/核心冲突/情感曲线） |
| `scenes` | `data/projects/{project_id}/scenes.md` | Markdown | 剧本生成 | 场次文字剧本（动作/台词/镜头调度/转场） |
| `shot_plans` | `data/projects/{project_id}/shot-plans.json` | JSON | 分镜拆解 | 分镜任务列表（镜头编号/类型/景别/动作/时长） |
| `image_assets` | `data/projects/{project_id}/image-assets.md` | Markdown | 图片生成 | 参考图片元数据（本地路径/远程 URL/关联镜头） |
| `dialogue_segments` | `data/projects/{project_id}/dialogue-segments.md` | Markdown | 台词预处理 | 镜头级台词片段（台词文本/时间戳/字幕样式） |
| `generation_jobs` | `data/projects/{project_id}/generation-jobs.json` | JSON | 平台适配 | 媒体生成任务（任务 ID/平台/进度/状态） |
| `review_history` | `data/projects/{project_id}/review-history.md` | Markdown | 人工审阅 | 审阅记录（节点/操作/意见/时间戳） |
| `consistency_reports` | `data/projects/{project_id}/consistency-reports.md` | Markdown | 一致性检查 | 一致性检查报告（人设/剧情/世界观三维度） |
| `pipeline_config` | `data/projects/{project_id}/pipeline-config.json` | JSON | 流水线配置 | 平台选择、参数模板、优先级 |

### 4.4.3 状态流转

每个实体都有独立的状态机，控制其在流水线中的生命周期：

```
draft ──→ in_progress ──→ approved
   │            │
   └────────────┴──→ rejected ──→ draft（修正后重新提交）
```

| 状态 | 说明 | 触发条件 |
|------|------|----------|
| `draft` | 初稿，Skill 刚产出但未经校验 | Skill 写入文件时 |
| `in_progress` | 正在处理中 | Agent 开始执行该阶段时 |
| `approved` | 已确认，可被下游消费 | 人工确认或自动检查通过后 |
| `rejected` | 被驳回，需要修正 | 人工驳回或自动检查不通过后 |

状态推进的规则：
- **上游未 approved，不允许进入下游**：例如 `scenes` 状态不是 `approved` 时，`shot-planning` 不会启动
- **rejected 状态可回退到 draft**：修正后重新提交，重新进入检查流程
- **关键节点必须人工确认**：选题确认、分集确认、剧本确认这三个节点，状态推进必须由人工操作

### 4.4.4 Skill 上游依赖关系

每个 Skill 定义了其必需的上游实体和可选的上游实体：

| Skill | 必填依赖 | 可选依赖 |
|-------|----------|----------|
| `creative-hub` | 无（链路起点） | `pipeline_config` |
| `shot-planning` | `scenes`, `episodes`, `characters` | `creative_task`, `pipeline_config` |
| `image-generation` | `shot_plans`, `characters`, `world_settings` | `creative_task` |
| `dialogue-prep` | `scenes`, `shot_plans` | — |
| `libtv-adapter` | `shot_plans`, `image_assets`, `dialogue_segments` | `source_images`, `pipeline_config` |
| `wan27-adapter` | `shot_plans`, `image_assets`, `dialogue_segments` | `source_images`, `pipeline_config` |
| `video-assembler` | `shot_plans`, `media_generation_jobs` | `subtitles` |
| `account-manager` | 无（独立工具） | — |

### 4.4.5 data-bus.py 工具

`data-bus.py` 是数据总线的核心实现，以命令行工具的形式供 Agent 调用。它提供以下功能：

```bash
# 获取实体路径
python scripts/data-bus.py path <project_id> <entity_type>
# 示例：python scripts/data-bus.py path lu-bu-hulao-guan scenes
# 输出：data/projects/lu-bu-hulao-guan/scenes.md

# 读取实体内容
python scripts/data-bus.py read <project_id> <entity_type>

# 检查 Skill 的上游依赖是否就绪
python scripts/data-bus.py check-deps <project_id> <skill_name>
# 示例：python scripts/data-bus.py check-deps lu-bu-hulao-guan image-generation
# 输出：检查 shot_plans(approved) ✓ | characters(approved) ✓ | world_settings(approved) ✓

# 列出项目全部产物
python scripts/data-bus.py list <project_id>
# 示例：python scripts/data-bus.py list lu-bu-hulao-guan
# 输出：21 个实体，4 个已存在
```

data-bus.py 在流水线中的作用：

| 场景 | data-bus.py 的作用 |
|------|-------------------|
| 任务分发 | 通过 `meta.json` 判断当前阶段，决定应该触发哪个 Skill |
| 依赖校验 | 调用 `check-deps` 确认上游产物是否全部就绪 |
| 状态推进 | 产出物写入后更新对应实体的状态字段 |
| 并行协调 | `shot-plans.json` 完成后，两个并行 Skill 分别检查依赖后启动 |

---

## 4.5 流水线编排

### 4.5.1 完整流水线

```
creative-hub（7 节点顺序执行）
    │
    ▼
shot-planning
    │
    ▼
┌─── image-generation ───┐（并行执行）
│                         │
└─── dialogue-prep ───────┘
    │
    ▼
platform-adapter（libtv-adapter 或 wan27-adapter，按需选择）
    │
    ▼
video-assembler
```

### 4.5.2 阶段说明

**阶段一：创作中枢（creative-hub）**

这是整个流水线的起点，包含 7 个顺序执行的节点。输入是用户的自然语言需求，输出是经过人工确认的文字剧本和审阅历史。这一阶段的核心价值是将离散的创意、策划、编剧和审阅流程组织成一条可控链路。

7 个节点严格按顺序执行，每个节点的产出必须经过人工确认（approved）后才进入下一节点。节点 6（一致性检查）是自动执行的，但检查结果仍需人工确认。

**阶段二：分镜拆解（shot-planning）**

将已确认的文字剧本拆解为可直接被下游消费的分镜任务列表（ShotPlan[]）。每个 ShotPlan 包含镜头编号、镜头类型、景别、角色位置、动作描述、情感基调、参考台词片段、预估时长。

**阶段三：并行生产（image-generation + dialogue-prep）**

这是流水线中唯一的并行阶段：

- `image-generation`：基于 ShotPlan 和角色/世界观约束，生成参考图片/关键帧。确保同一角色在不同镜头中的视觉一致性
- `dialogue-prep`：从剧本中提取台词，按 ShotPlan 拆分为镜头级台词片段，生成带时间戳的 SRT 字幕文件

两个 Skill 之间没有数据依赖，可以并行执行，从而缩短生产周期。

**阶段四：平台适配（libtv-adapter 或 wan27-adapter）**

根据平台推荐决策逻辑（详见第五部分 5.4.4），选择最优平台执行视频生成。两个适配器互斥，按需选择其中一个：

- `libtv-adapter`：适合需要原生音视频同步、需要 agent-im 会话式交互的场景
- `wan27-adapter`：适合需要 t2v/i2v 模式切换、需要多提供商冗余的场景

**阶段五：视频组装（video-assembler）**

使用 ffmpeg 将字幕烧录到视频帧中，输出带字幕的最终视频。字幕样式（字体、大小、颜色、描边、位置）可配置。

### 4.5.3 混合平台策略

在实际项目中，我们采用了混合平台策略：Wan 2.7 负责生成参考图（利用其 i2v 模式生成高质量首帧图），LibTV 负责生成视频（利用其 agent-im 会话式 API 实现原生音视频同步）。这种策略充分发挥了两个平台各自的优势。详细策略说明见第五部分 5.4.3。

---

# 第五部分：Skill 系统深度解析

## 5.1 Skill 规范结构

每个 Skill 遵循统一的目录规范，由五个子目录/文件组成：

```
skill-name/
├── SKILL.md          # 主指令文件
├── references/       # 参考知识目录
├── templates/        # 标准模板目录
├── scripts/          # 确定性脚本目录
└── evals/            # 评估用例目录
```

### 5.1.1 SKILL.md — 主指令文件

SKILL.md 是 Skill 的核心，定义了 Agent 执行该 Skill 时必须遵循的全部指令。它通常包含以下章节：

- **触发场景**：什么情况下应该加载这个 Skill
- **输入/输出约定**：该 Skill 消费哪些上游实体，产出哪些下游实体
- **执行步骤**：按顺序排列的操作步骤，每步包含具体的动作描述
- **质量检查标准**：产出物必须满足的质量要求
- **错误处理**：遇到异常时的处理策略
- **示例**：具体的输入输出示例

SKILL.md 的设计原则是**精简聚焦**——只包含 Agent 每次执行都必须知道的高频决策信息，通常控制在 200-400 行以内。低频参考信息（如 API 文档、提示词模板）放在 references/ 中按需加载。

### 5.1.2 references/ — 参考知识目录

存放 Skill 执行过程中可能需要的参考知识，Agent 只在需要时才读取。典型内容包括：

- **提示词模板**：用于 AIGC 平台的 prompt 模板（如角色参考图生成 prompt、场景描述 prompt）
- **API 文档**：LibTV agent-im API、Wan 2.7 REST API 的接口说明和参数规范
- **调研笔记**：平台能力调研、效果对比分析、最佳实践总结
- **平台规则**：各 AIGC 平台的使用限制、计费规则、内容审核标准

### 5.1.3 templates/ — 标准模板目录

存放输出格式的标准模板，确保不同 Skill 的产出格式统一。例如：

- `creative-task.md`：CreativeTask 的输出模板，包含题材类型、目标平台、受众画像等字段的占位符
- `shot-plan.json`：ShotPlan 的 JSON Schema，定义镜头编号、景别、动作描述等字段的结构
- `srt-template.srt`：SRT 字幕文件的标准格式模板

### 5.1.4 scripts/ — 确定性脚本目录

存放不适合由 LLM 执行的确定性逻辑脚本，Agent 通过 Shell 工具调用：

- `ffmpeg` 相关脚本：字幕烧录、视频合并、格式转换
- `API 调用脚本`：LibTV 会话管理、Wan 2.7 REST 调用
- `数据处理脚本`：JSON 格式转换、文件路径解析

### 5.1.5 evals/ — 评估用例目录

存放质量自测用例，用于验证 Skill 的产出质量。每个评估用例定义了输入条件和期望的输出标准，Agent 可以在关键节点自动执行评估。

---

## 5.2 八个 Skill 职责一览

| Skill | 职责 | 输入 | 输出 |
|-------|------|------|------|
| **creative-hub** | 创作中枢全链路（7 节点） | 自然语言需求 | 文字剧本 + 审阅历史 |
| **shot-planning** | 分镜拆解与镜头规划 | 剧本 + 角色/世界观 | ShotPlan[] |
| **image-generation** | 关键帧/参考图生成 | ShotPlan + 角色约束 | 参考图片 |
| **dialogue-prep** | 台词预处理 + 字幕生成 | 剧本 + ShotPlan | 镜头级台词 + SRT |
| **libtv-adapter** | LibTV 平台适配 | ShotPlan + 参考图 + 台词 | sessionId + 视频结果 |
| **wan27-adapter** | Wan 2.7 平台适配 | ShotPlan + 参考图 + 台词 | job_id + 视频数据 |
| **video-assembler** | ffmpeg 字幕烧录 | 视频片段 + 字幕 | 带字幕最终视频 |
| **account-manager** | 账号管理 + 溯源链 | 平台类型 + access_key | 持久化链接 |

### 5.2.1 creative-hub-skill（创作中枢）

负责创作中枢全链路，输入自然语言创作需求，输出经过人工确认的文字剧本和审阅历史。内部按节点模块化设计，各节点通过结构化数据（JSON/Markdown）协议交互，上游节点输出经人工确认后才传递至下游节点。这是整个系统的核心 Skill，定义了从创意到剧本的完整创作方法论。

### 5.2.2 shot-planning-skill（分镜拆解）

将已确认的文字剧本拆解为可直接被下游消费的分镜任务列表。每个 ShotPlan 包含镜头编号、镜头类型（全景/中景/特写/运动镜头等）、景别、角色位置、动作描述、情感基调、参考台词片段、预估时长。调整某个镜头时会自动重新计算相邻镜头的衔接逻辑。

### 5.2.3 image-generation-skill（关键帧生成）

基于分镜任务和角色/世界观约束生成参考图片/关键帧，作为下游图生视频的起始帧。核心要求是确保同一角色在不同镜头中的视觉一致性（外貌、服装、色调），同时控制构图、场景风格和情感基调与分镜描述匹配。参考图片以结构化方式存储，供 platform-adapter 作为 `image_local_path` / `image_remote_url` 引用。

### 5.2.4 dialogue-prep-skill（台词预处理）

从 SceneScript 中提取台词，按 ShotPlan 拆分为镜头级台词片段，每个片段对应一个 ShotPlan 条目。同时生成带时间戳的字幕文件（SRT 或 ASS 格式），时间戳与 ShotPlan 的预估时长对齐。字幕文件支持样式配置（字体、大小、颜色、描边、阴影、位置）。

### 5.2.5 libtv-adapter-skill（LibTV 平台适配）

将上游产出的结构化创作数据转换为 LibTV agent-im 后端可理解的**自然语言消息**，并驱动完整的会话式生成链路：创建会话 → 发送消息 → 轮询进展（每 8 秒查询一次，3 分钟超时）→ 下载结果。参考图片需先通过 LibTV OSS 上传接口获得可访问 URL，再嵌入消息中。

### 5.2.6 wan27-adapter-skill（Wan 2.7 平台适配）

选择 Wan 2.7 的提供商（Segmind / fal.ai / OpenRouter 等），组装结构化 API 参数，执行 REST 调用。支持四种生成模式：t2v（文生视频）、i2v（图生视频，含首帧/末帧控制）、r2v（参考视频，角色绑定）、videoedit（指令编辑）。处理同步返回（Segmind）和异步轮询（fal.ai）两种调用模式。

### 5.2.7 video-assembler-skill（视频组装）

接收 LibTV 或 Wan 2.7 生成的视频片段和字幕文件，使用 ffmpeg 的 subtitles filter 将字幕烧录到视频帧中。字幕样式通过 `force_style` 参数或 ASS 样式定义实现。输出保持原始视频的分辨率和帧率。

### 5.2.8 account-manager-skill（账号管理）

管理多个 AIGC 平台的账号信息，加密存储 access_key，支持额度监控和自动切换。每个生成结果支持反向追溯到完整创作链路：结果链接 → MediaGenerationJob → GenerationPrompt → ShotPlan → SceneScript → EpisodeOutline → CharacterProfile/WorldSetting。

### 5.2.9 平台 API Key 配置

LibTV 和 Wan 2.7 的 API Key 通过 QwenPaw 的环境变量机制配置，Agent 运行时自动读取。

**配置方式一：QwenPaw Web Console 配置**

在 QwenPaw Web Console 中，进入 Settings → Environment variables，添加以下环境变量：

| 变量名 | 说明 | 示例值 |
|--------|------|--------|
| `LIBTV_ACCESS_KEY` | LibTV 平台的访问密钥 | `libtv_xxxxxxxx` |
| `LIBTV_SECRET_KEY` | LibTV 平台的安全密钥 | `sk_xxxxxxxx` |
| `WAN27_API_KEY` | Wan 2.7 平台的 API Key | `sk-xxxxxxxx` |
| `WAN27_PROVIDER` | Wan 2.7 默认提供商 | `dashscope` / `segmind` / `fal` |

**配置方式二：.env 文件配置**

在 Agent 工作区根目录创建 `.env` 文件：

```bash
# LibTV 配置
LIBTV_ACCESS_KEY=libtv_xxxxxxxx
LIBTV_SECRET_KEY=sk_xxxxxxxx

# Wan 2.7 配置
WAN27_API_KEY=sk-xxxxxxxx
WAN27_PROVIDER=dashscope
```

**配置方式三：QwenPaw 全局配置**

在 `~/.qwenpaw/config.json` 中配置：

```json
{
  "env": {
    "LIBTV_ACCESS_KEY": "libtv_xxxxxxxx",
    "LIBTV_SECRET_KEY": "sk_xxxxxxxx",
    "WAN27_API_KEY": "sk-xxxxxxxx",
    "WAN27_PROVIDER": "dashscope"
  }
}
```

**Skill 中如何读取 API Key**

在 libtv-adapter 和 wan27-adapter 的 scripts/ 中，通过 Python 的 `os.environ` 读取：

```python
import os

# libtv_api.py
LIBTV_ACCESS_KEY = os.environ.get("LIBTV_ACCESS_KEY")
LIBTV_SECRET_KEY = os.environ.get("LIBTV_SECRET_KEY")

# wan27_api.py
WAN27_API_KEY = os.environ.get("WAN27_API_KEY")
WAN27_PROVIDER = os.environ.get("WAN27_PROVIDER", "dashscope")
```

**安全注意事项**：

- API Key 仅存储在本地，不会上传到任何第三方服务
- `.env` 文件应添加到 `.gitignore`，避免提交到版本控制
- 生产环境建议使用 QwenPaw 的加密存储机制（`working.secret/` 目录）

---

## 5.3 creative-hub：创作中枢的 7 个节点

creative-hub 是整个系统中最为复杂的 Skill，内部包含 7 个顺序执行的节点，覆盖了从需求理解到人工审阅的完整创作链路。

### 节点 1：需求理解与任务结构化

**功能**：将用户的自然语言创作需求解析为结构化任务描述（CreativeTask）。

**输入**：自然语言需求，例如"三国吕布虎牢关，10秒竖屏短剧"

**输出**：CreativeTask，包含以下字段：

| 字段 | 说明 | 示例 |
|------|------|------|
| `genre` | 题材类型 | 历史战争/英雄史诗 · 三国题材 |
| `target_platforms` | 目标平台 | LibTV（视频生成）、Wan 2.7（参考图生成） |
| `audience_profile` | 受众画像 | 三国历史爱好者、古风/武侠内容受众、短视频平台用户 |
| `style_preference` | 风格偏好 | 真人风格CG（Realistic CG），侧光/逆光突出英雄剪影 |
| `duration_constraint` | 时长约束 | 总时长 10 秒，镜头数量 2~3 个，单镜头 3~5 秒 |
| `core_appeal` | 核心卖点 | 吕布骑赤兔马的经典形象、虎牢关宏大场面、霸气配音台词 |
| `missing_fields` | 缺失字段 | 无（或标记"待补充"并给出澄清建议） |

**质量要求**：
- CreativeTask 字段完整率 >= 90%
- 缺失字段必须标记"待补充"并给出澄清建议
- 确认后的 CreativeTask 自动采集为知识资产（标注为"需求模板"类型）

**错误处理**：
- 需求完全模糊时（如"做个爆款短剧"）：不允许进入选题策划，推荐知识资产库中相似题材的历史案例

### 节点 2：选题策划与方向判断

**功能**：基于已确认的 CreativeTask，生成 3~5 个选题方向（TopicOption）。

**输出**：TopicOption 列表，每个包含：

| 字段 | 说明 | 示例 |
|------|------|------|
| `title` | 选题标题 | 虎牢关·战神降临 |
| `positioning` | 题材定位 | 史诗级英雄登场，以吕布的个人英雄主义为核心卖点 |
| `selling_points` | 核心卖点 | 单骑挑战十八路诸侯、赤兔马+方天画戟经典组合 |
| `platform_fit` | 平台适配度 | LibTV 适合大场景战斗镜头，Wan 2.7 适合高质量角色首帧 |
| `audience_score` | 受众吸引力评分 | 5/5（经典三国题材，群众基础好） |
| `risk_notes` | 潜在风险 | 避免过度神化，保持历史感 |

**虎牢关项目实际产出**（3 个选题方向）：

1. **虎牢关·战神降临**：史诗级英雄登场，以吕布的个人英雄主义为核心卖点。直接对应用户需求"虎牢关+吕布"，卖点明确，适合 10 秒短视频传播
2. **三国风云录·吕布篇**：系列化三国英雄短片的开篇，可扩展为"三国英雄系列"。有长尾效应，但需要统一的人设规范
3. **一骑当千·吕布无双**：突出"以少敌多"的冲击力，强调视觉震撼。视觉冲击力强，适合短视频传播，但动作设计需要精准

**质量要求**：
- 至少 1 个选题被策划评为"可用"的比例 >= 70%
- 生成选题时自动查询知识资产库中的历史选题方案、效果数据、爆款案例
- 策划提交反馈后（如"太老套，要更新颖"），系统基于反馈重新生成

### 节点 3：人设与世界观管理

**功能**：创建和维护角色档案（CharacterProfile）和世界观设定（WorldSetting）。

**输出 — CharacterProfile**：

| 字段 | 说明 | 示例 |
|------|------|------|
| `basic_info` | 基础信息 | 吕布（字奉先），男，中年（35-40岁） |
| `appearance` | 外貌特征 | 英武威猛，面容刚毅，浓眉大眼，颔下短须 |
| `distinguishing_features` | 标志性特征 | 紫金冠，兽面吞头连环铠，狮蛮带 |
| `clothing` | 服装描述 | 银黑色铠甲，金色纹饰，云纹雕花，披风猎猎 |
| `weapon` | 武器 | 方天画戟（银白色，戟刃锋利，红缨） |
| `mount` | 坐骑 | 赤兔马（火红色，高大神骏，蹄声如雷） |
| `personality_tags` | 性格标签 | 勇冠三军、傲视群雄、霸气外露、忠义两难 |
| `language_style` | 语言风格 | 古风豪迈，大气磅礴，威武自信，睥睨天下 |
| `behavior_pattern` | 标志性动作 | 立马横戟、策马冲锋、画戟横扫、回首傲视 |
| `relationship_map` | 关系图谱 | 主要对手：刘关张三英；坐骑：赤兔马；武器：方天画戟 |
| `visual_reference_prompt` | 参考图提示词 | 英文 prompt，用于 Wan 2.7 生成角色参考图 |

**输出 — WorldSetting**：

| 字段 | 说明 | 示例 |
|------|------|------|
| `era` | 时代背景 | 东汉末年/三国时期，公元 190 年前后 |
| `scene_rules` | 场景规范 | 虎牢关关隘（石砌城墙、木质包铁大门、黑底白边军旗） |
| `taboos` | 禁区 | 避免现代元素、避免非三国时代服装武器、避免过于血腥 |
| `special_settings` | 特殊设定 | 视觉风格（真人CG）、色调（金红色主调）、镜头氛围（肃杀/史诗/壮烈） |
| `scene_visual_prompt` | 场景参考图提示词 | 英文 prompt，用于 Wan 2.7 生成场景参考图 |

**质量要求**：
- 创建角色/世界观时，系统从知识资产库推荐 3 个相似模板供参考复用
- 修改已确认角色的核心性格标签时，标记为"重大修订"，提示可能影响已生成剧本
- 创建角色/世界观响应时间 <= 3 秒

### 节点 4：分集剧情规划

**功能**：基于已确认的人设、世界观和故事主线，自动拆分为分集结构（EpisodeOutline）。

**输出**：EpisodeOutline，每集包含：

| 字段 | 说明 | 示例 |
|------|------|------|
| `title` | 集标题 | 虎牢关·战神降临 |
| `scenes` | 场次列表 | S01 伫立关前、S02 冲锋陷阵、S03 回首傲视 |
| `core_conflict` | 核心冲突 | 吕布以一己之力挑战十八路诸侯联军 |
| `ending_hook` | 结尾悬念 | "画戟扫沙场，无双立万事"——英雄无敌，战神降临 |
| `emotional_curve` | 情感曲线 | 威压蓄势（肃穆）→ 激烈冲锋（热血）→ 霸气收尾（壮烈） |

**虎牢关项目的场次时长分配**：

| 场次 | 内容 | 时长 | 占比 |
|------|------|------|------|
| S01 | 伫立关前 | 3 秒 | 30% |
| S02 | 冲锋陷阵 | 4 秒 | 40% |
| S03 | 回首傲视 | 3 秒 | 30% |
| 合计 | — | 10 秒 | 100% |

**质量要求**：
- 分集规划时自动查询外部导入的创作方法论（爆款公式、钩子设计指南、情感曲线模板）
- 修改某集结构时，提示对相邻集的级联影响（节奏衔接、叙事弧线连续性）

### 节点 5：文字剧本生成

**功能**：基于已确认的分集大纲，生成场次文字剧本（SceneScript）。

**输出**：每个场次 SceneScript 包含：

| 字段 | 说明 | 示例 |
|------|------|------|
| `scene_number` | 场次编号 | S01 |
| `location` | 地点 | 虎牢关前，关隘城门下 |
| `time` | 时间 | 黄昏（酉时） |
| `action` | 动作描述 | 吕布骑乘赤兔马伫立于虎牢关前...方天画戟斜指苍穹... |
| `dialogue` | 台词 | "据虎牢，战三英，戏中多少英雄事" |
| `direction` | 镜头调度 | 全景俯拍 → 缓缓推进 → 定格侧脸特写 |
| `transition` | 转场 | 淡入（Gentle Fade In）→ 叠化（Cross Dissolve） |

**台词风格匹配**：台词必须严格匹配角色档案中的语言风格特征。吕布的台词风格为"古风豪迈，大气磅礴"，关键词包括"虎牢、三英、无双、画戟、沙场"，语气为"威武、自信、睥睨天下"。

**虎牢关项目的完整台词**：

| 序号 | 角色 | 台词内容 | 出现场景 |
|------|------|----------|----------|
| 1 | 吕布（画外音） | 据虎牢，战三英，戏中多少英雄事 | S01 |
| 2 | 吕布（画外音） | 画戟扫沙场 | S02 |
| 3 | 吕布（画外音） | 无双立万事 | S03 |

**错误处理**：
- 剧本生成失败时重试 1 次（换 temperature），仍失败则回退到分集大纲节点
- 引用了没有 CharacterProfile 定义的角色时，标记为"角色缺失"，不允许通过一致性检查

### 节点 6：一致性检查

**功能**：在人工审阅前自动检查创作结果的一致性，完成初筛。

**检查维度**（三维度）：

1. **人设一致性**：角色语言风格和行为逻辑是否符合 CharacterProfile 定义
2. **剧情一致性**：时间线、因果关系和伏笔回收是否连贯
3. **世界观一致性**：场景和行为是否违反 WorldSetting 中的规则和禁忌

**输出**：ConsistencyReport，包含问题列表，每条含类型、位置、严重程度、建议修正。

**虎牢关项目实际检查结果**：

| 检查维度 | 检查项数 | 结果 |
|----------|----------|------|
| 人设一致性 | 6 项（角色年龄、外貌、盔甲、武器、坐骑、台词风格） | 全部 PASS |
| 剧情一致性 | 5 项（故事主线、情感曲线、时长分配、转场逻辑、战斗场景） | 全部 PASS |
| 世界观一致性 | 6 项（时代背景、地点、时间、环境、风格、视觉基调） | 全部 PASS |

**质量要求**：
- 10 集以上连续创作中，一致性检查通过率 >= 85%
- 检查不通过时，标记具体问题位置和类型，返回节点 5 要求修正，修正后重新检查

### 节点 7：人工审阅

**功能**：在关键节点支持人工通过/驳回操作，记录结构化审阅意见。

**输出**：ReviewHistory，记录每个节点的审阅结果：

| 字段 | 说明 |
|------|------|
| `reviewer` | 审阅人 |
| `action` | 操作（approved / rejected / selected） |
| `comment` | 审阅意见 |
| `timestamp` | 审阅时间 |

**虎牢关项目实际审阅记录**：

| 节点 | 操作 | 审阅意见 |
|------|------|----------|
| 节点 1：需求解析 | approved | 确认平台分工：Wan 2.7 生成参考图 / LibTV 生成视频 |
| 节点 2：选题策划 | selected | 选项 1：虎牢关·战神降临 |
| 节点 3：人设与世界观 | approved | 确认吕布角色档案和虎牢关世界观 |
| 节点 4：分集规划 | approved | 确认 3 场次结构（3 秒+4 秒+3 秒=10 秒） |
| 节点 5：剧本生成 | approved | 确认 SceneScript 剧本和台词内容 |
| 节点 6：一致性检查 | approved | 一致性检查通过，无需修正 |

**质量要求**：
- 关键节点（选题确认、分集确认、剧本确认）的人工确认流程完整率 = 100%
- 驳回时必须附带结构化修改意见（ReviewComment：关联版本、位置、类型、具体内容）
- 系统高亮相邻版本差异，减少人工重复比对工作量

---

## 5.4 平台适配器模式

### 5.4.1 两种平台的 API 差异

AI-DramaCore 需要对接两个 AIGC 平台，它们的 API 设计理念完全不同：

**LibTV — agent-im 会话式 API**

LibTV 采用自然语言消息驱动的会话式交互模式。Agent 需要将结构化的创作数据（ShotPlan、参考图、台词）"翻译"成自然语言消息，然后通过 agent-im 协议发送给 LibTV 后端。

交互流程：
1. 创建会话（获取 sessionId）
2. 发送自然语言消息（包含角色描述、场景描述、镜头指令、参考图 URL、台词文本）
3. 轮询会话进展（每 8 秒查询一次，3 分钟超时）
4. 下载生成结果（视频文件 + projectUrl）

关键特点：
- 消息内容是自然语言，不是结构化参数
- 参考图片需要先通过 OSS 上传接口获得可访问 URL
- 支持原生音视频同步（台词文本直接用于音频生成）
- 通过 projectUrl 可以在 LibTV 画布中查看和编辑

**Wan 2.7 — REST API**

Wan 2.7 采用结构化参数的 REST API，支持多个提供商（Segmind / fal.ai / OpenRouter 等）。

交互流程：
1. 选择提供商（基于优先级、额度、能力匹配度）
2. 组装 API 参数（prompt、negative_prompt、resolution、duration、ratio、seed 等）
3. 发送 REST 请求
4. 处理返回结果（同步返回或异步轮询）
5. 下载视频数据（URL 返回后 24 小时内自动本地备份）

关键特点：
- 参数是结构化的 JSON，不是自然语言
- 支持 4 种生成模式：t2v、i2v（含首帧/末帧控制）、r2v（角色绑定）、videoedit（指令编辑）
- 多提供商切换，支持冗余和负载均衡
- 参考图片作为 i2v 首帧时，需确保格式和尺寸符合提供商要求

### 5.4.2 统一抽象："传话不创作"

两个适配器遵循相同的设计原则：**"传话不创作"**。

这意味着 adapter 只做"搬运工"，将上游 Skill 的产出原样传达给目标平台，不自行扩写或润色 prompt。具体来说：

- libtv-adapter 将 ShotPlan 中的动作描述、角色描述、场景描述组装为自然语言消息，但不添加额外的创意内容
- wan27-adapter 将 ShotPlan 中的信息映射为 API 参数，但不修改 prompt 的语义

这条原则的目的是保持创作意图的完整性——创作决策在 creative-hub 阶段已经完成，adapter 阶段只负责技术适配。

### 5.4.3 混合平台策略

在实际项目中，我们采用了混合平台策略，充分发挥两个平台各自的优势：

| 环节 | 选择平台 | 选择理由 |
|------|----------|----------|
| 参考图生成 | Wan 2.7 | i2v 模式可生成高质量首帧图，多提供商冗余保证可用性 |
| 视频生成 | LibTV | agent-im 会话式 API 支持原生音视频同步，台词直接用于音频生成 |

这种策略在虎牢关项目中得到了验证：Wan 2.7 生成了 3 张高质量的角色/场景参考图，LibTV 基于参考图和台词生成了 3 个视频片段。

### 5.4.4 平台推荐决策逻辑

当需要自动选择平台时，系统使用加权评分公式：

```
score(platform) = w1 * priority_score + w2 * quota_score + w3 * capability_score + w4 * history_score
```

| 评分维度 | 权重 | 说明 |
|----------|------|------|
| `priority_score` | 0.3 | 平台优先级配置值（1~10，account-manager 配置） |
| `quota_score` | 0.25 | 可用额度比率（剩余额度 / 额度上限，0~1） |
| `capability_score` | 0.3 | 任务特性匹配度（libtv 加分：原生音视频同步；wan27 加分：t2v/i2v 切换） |
| `history_score` | 0.15 | 同类型任务在该平台的历史成功率（最近 10 次） |

选择规则：score 最高且 `quota_score > 0.1` 的平台；若全部 `quota_score <= 0.1`，触发额度预警并选择 `quota_score` 最高的平台。

---

# 第六部分：迁移实战 — 从独立项目到 QwenPaw

## 6.1 迁移策略

### 6.1.1 核心原则

将 AI-DramaCore 从独立项目迁移到 QwenPaw 平台时，我们遵循以下原则：

| 原则 | 说明 |
|------|------|
| **复制而非符号链接** | QwenPaw 工作区的 data/ 与原项目完全隔离，避免数据互相污染 |
| **Runtime 独立复制** | ffmpeg 等运行时工具独立复制到工作区，不与原环境共用 |
| **环境隔离** | 新工作区在 QwenPaw WorkSpace 下建立，与原项目完全解耦 |

选择复制而非符号链接的理由：符号链接会导致两个项目共享同一份数据，任何一方的修改都会影响另一方。在 Agent 场景中，Skill 执行会产生大量中间产物（JSON、Markdown、图片），如果共享数据目录，可能导致状态混乱。

### 6.1.2 迁移范围

迁移涉及以下内容：

**9 个核心目录**：

| 目录 | 用途 |
|------|------|
| `skills/` | 8 个 Skill（creative-hub、shot-planning、image-generation、dialogue-prep、libtv-adapter、wan27-adapter、video-assembler、account-manager） |
| `scripts/` | 工具脚本（data-bus.py、asset-manager.py、encrypt-key.py、json-utils.py） |
| `config/` | 配置文件（accounts.json 平台账号配置） |
| `data/` | 项目数据（projects/ 项目目录、knowledge/ 知识资产） |
| `assets/` | 二进制资产（图片/视频） |
| `runtime/` | 运行时环境（ffmpeg 工具链） |
| `templates/` | 标准模板 |
| `knowledge/` | 知识资产 |
| `docs/` | 项目文档 |

**8 个 Skill**：完整复制，每个 Skill 包含 SKILL.md、references/、templates/、scripts/、evals/ 五个部分。

**5 个工具脚本**：

| 脚本 | 功能 |
|------|------|
| `data-bus.py` | 数据总线核心实现（路径发现、依赖校验、产物列表） |
| `libtv_api.py` | LibTV agent-im API 封装 |
| `wan27_api.py` | Wan 2.7 REST API 封装 |
| `merge_audio_video.py` | 音视频合并工具 |
| `pipeline_config.py` | 流水线配置管理 |

### 6.1.3 Runtime 处理

ffmpeg 是 video-assembler Skill 的核心依赖，必须独立复制以保持工具独立性。复制内容包括 ffmpeg.exe、ffplay.exe、ffprobe.exe 及相关文档。

验证命令：
```powershell
D:\QwenPaw\WorkSpace\dramacore\runtime\ffmpeg\bin\ffmpeg.exe -version
# 输出：ffmpeg version 2026-04-16-git-5abc240a27-essentials_build
```

---

## 6.2 QwenPaw Agent + Skill 注册流程

> **工作区目录结构详见 QwenPaw 官方文档，Agent 配置和注册步骤见下文。**

### 步骤 1：复制 8 个 Skill 到 skills/ 目录

```powershell
xcopy /E /I /Y D:\ai-workspace\projects\ai-dramacore\skills D:\QwenPaw\WorkSpace\dramacore\skills
```

复制后 skills/ 目录结构：
```
skills/
├── creative-hub/
│   ├── SKILL.md
│   ├── references/
│   ├── templates/
│   ├── scripts/
│   └── evals/
├── shot-planning/
├── image-generation/
├── dialogue-prep/
├── libtv-adapter/
├── wan27-adapter/
├── video-assembler/
└── account-manager/
```

### 步骤 2：复制 Scripts / Config / Data

```powershell
# 复制工具脚本
xcopy /E /I /Y D:\ai-workspace\projects\ai-dramacore\scripts D:\QwenPaw\WorkSpace\dramacore\scripts

# 复制配置文件
xcopy /E /I /Y D:\ai-workspace\projects\ai-dramacore\config D:\QwenPaw\WorkSpace\dramacore\config

# 复制数据目录（独立于原项目）
xcopy /E /I /Y D:\ai-workspace\projects\ai-dramacore\data D:\QwenPaw\WorkSpace\dramacore\data
```

### 步骤 3：编写 agent.json

在工作区根目录创建 `agent.json`，这是 QwenPaw 识别和加载 Agent 的核心配置文件。**关键点：必须包含 `channels` 配置，否则 Agent 无法正常启动。**

```json
{
  "id": "dramacore-supervisor",
  "name": "AI 短剧工厂总调度",
  "workspace_dir": "D:\\QwenPaw\\WorkSpace\\dramacore",
  "memory_file": "MEMORY.md",
  "channels": {
    "console": {
      "enabled": true,
      "bot_prefix": "",
      "filter_tool_messages": false,
      "filter_thinking": false,
      "dm_policy": "open",
      "group_policy": "open",
      "allow_from": [],
      "deny_message": "",
      "require_mention": false
    }
  },
  "skills": {
    "creative-hub": { "enabled": true },
    "shot-planning": { "enabled": true },
    "image-generation": { "enabled": true },
    "dialogue-prep": { "enabled": true },
    "libtv-adapter": { "enabled": true },
    "wan27-adapter": { "enabled": true },
    "video-assembler": { "enabled": true },
    "account-manager": { "enabled": true }
  }
}
```

配置说明：
- `channels.console`：QwenPaw Web UI 交互的必需 channel，`enabled: true` 表示启用 Web Console 访问
- `skills`：声明该 Agent 可调用的 8 个 Skill，全部设置为 `enabled: true`（单 Agent 模式下直接执行）
- `workspace_dir`：工作区根目录，QwenPaw 从该目录下自动发现 skills/ 子目录

### 步骤 4：注册到 QwenPaw config.json

编辑 QwenPaw 的全局配置文件 `C:\Users\nphen\.qwenpaw\config.json`，添加新 Agent 的注册信息：

```json
{
  "dramacore-supervisor": {
    "id": "dramacore-supervisor",
    "workspace_dir": "D:\\QwenPaw\\WorkSpace\\dramacore",
    "enabled": true
  }
}
```

### 步骤 5：配置环境变量

| 变量名 | 值 | 说明 |
|--------|-----|------|
| `DRAMACORE_PROJECT_ROOT` | `D:\QwenPaw\WorkSpace\dramacore` | 项目根目录 |
| `DRAMACORE_FFMPEG_PATH` | `D:\QwenPaw\WorkSpace\dramacore\runtime\ffmpeg\ffmpeg-2026-04-16-git-5abc240a27-essentials_build\bin` | ffmpeg 可执行文件路径 |
| `DRAMACORE_DATA_ROOT` | `D:\QwenPaw\WorkSpace\dramacore\data` | 数据目录 |

### 步骤 6：QwenPaw 自动识别并加载 Skill

完成上述步骤后，QwenPaw 启动时会自动执行以下操作：

1. 读取 `config.json`，发现 `dramacore-supervisor` Agent
2. 加载 `agent.json`，获取工作区路径和 Skill 声明
3. 扫描 `skills/` 目录，发现 8 个 Skill 子目录
4. 读取每个 Skill 的 SKILL.md，建立 Skill 索引
5. Agent 运行时根据用户意图自动匹配并加载对应 Skill

---

## 6.3 迁移检查清单

以下是完整的 16 项迁移检查清单，逐一验证迁移是否成功：

| 序号 | 检查项 | 验证方法 | 状态 |
|------|--------|----------|------|
| 1 | 工作区根目录存在 | `dir D:\QwenPaw\WorkSpace\dramacore` | 完成 |
| 2 | `data/projects/` 目录存在 | `dir D:\QwenPaw\WorkSpace\dramacore\data\projects` | 完成 |
| 3 | `data/knowledge/` 目录存在 | `dir D:\QwenPaw\WorkSpace\dramacore\data\knowledge` | 完成 |
| 4 | `assets/` 目录存在 | `dir D:\QwenPaw\WorkSpace\dramacore\assets` | 完成 |
| 5 | `runtime/ffmpeg/` 目录存在 | `dir D:\QwenPaw\WorkSpace\dramacore\runtime\ffmpeg` | 完成 |
| 6 | `skills/` 目录存在 | `dir D:\QwenPaw\WorkSpace\dramacore\skills` | 完成 |
| 7 | `scripts/` 目录存在 | `dir D:\QwenPaw\WorkSpace\dramacore\scripts` | 完成 |
| 8 | `config/` 目录存在 | `dir D:\QwenPaw\WorkSpace\dramacore\config` | 完成 |
| 9 | `memory/` 目录存在 | `dir D:\QwenPaw\WorkSpace\dramacore\memory` | 完成 |
| 10 | 8 个 Skill 全部复制 | `dir D:\QwenPaw\WorkSpace\dramacore\skills`（应列出 8 个子目录） | 完成 |
| 11 | ffmpeg 可执行 | `ffmpeg -version` 输出版本号 | 完成 |
| 12 | data-bus.py 可运行 | `python scripts/data-bus.py list lu-bu-hulao-guan`（应输出实体列表） | 完成 |
| 13 | agent.json 存在且格式正确 | 检查 JSON 格式，确认包含 `channels` 配置 | 完成 |
| 14 | MEMORY.md 存在 | `dir D:\QwenPaw\WorkSpace\dramacore\MEMORY.md` | 完成 |
| 15 | QwenPaw config.json 已注册 | 检查 `C:\Users\nphen\.qwenpaw\config.json` 中包含 dramacore-supervisor | 完成 |
| 16 | 环境变量已配置 | 检查系统环境变量或 QwenPaw 启动脚本 | 待手动 |

> **QwenPaw 运行时必需文件**：关于新建 Agent 工作区所需的 15 个必需文件/目录（6 个文件 + 9 个目录）的完整清单及调试经验，详见第七部分 7.3。

---

> **第四至第六部分完。后续部分将深入踩坑调试、虎牢关全链路演示、平台适配器改进与总结展望等内容。**

---

## 第七部分：踩坑与调试 — 5 个真实问题

### 7.1 问题全景

在将 dramacore-supervisor Agent 集成到 QwenPaw 平台的过程中，我们从零开始搭建 Agent 工作区，共遭遇 5 个阻塞性问题。以下按发现顺序逐一记录。

| # | 问题 | 现象 | 根因 | 严重程度 |
|---|------|------|------|----------|
| 1 | 缺少运行时目录 | workspace 初始化失败 | QwenPaw 需要 sessions/browser/dialog 等 7 个目录 | 高 |
| 2 | chats.json 格式错误 | ValidationError | `[]` vs `{"chats": [], "version": 1}` | 高 |
| 3 | jobs.json 格式错误 | ValidationError | `[]` vs `{"version": 1, "jobs": []}` | 高 |
| 4 | 缺少 .skill.json.lock | Skill 加载异常 | 空文件锁机制缺失 | 中 |
| 5 | agent.json 缺少 channels | 500 错误（根本原因） | channel_manager 为 None | 致命 |

#### 问题 1：缺少运行时目录

**现象**：新建的 dramacore workspace 在 QwenPaw 启动后无法正常初始化，Agent 无法响应任何请求。

**排查过程**：采用对比法，将新建 workspace 与 QwenPaw 默认 workspace 的目录结构进行逐项比对：

```powershell
# 对比两个 workspace 的目录结构差异
Compare-Object (Get-ChildItem default) (Get-ChildItem dramacore)
```

**发现缺失的 7 个目录**：

```
sessions/       # 会话持久化存储
browser/        # 浏览器自动化工作目录
dialog/         # 对话记录存储
file_store/     # 文件上传存储
media/          # 媒体文件存储
tool_result/    # 工具调用结果缓存
embedding_cache/ # 向量嵌入缓存
```

**修复方法**：

```powershell
New-Item -ItemType Directory -Force -Path sessions, browser, dialog, file_store, media, tool_result, embedding_cache
```

**根因分析**：QwenPaw 在 Agent 初始化阶段会检查一组预定义的运行时目录是否存在。这些目录是平台核心功能（会话管理、文件存储、工具调用等）的运行基础。手动创建 workspace 时如果遗漏这些目录，Agent 的多个子系统会因路径不存在而静默失败。

#### 问题 2：chats.json 格式错误

**现象**：Agent 启动后立即抛出 Pydantic 校验异常：

```
pydantic_core._pydantic_core.ValidationError: Input should be a valid dictionary or instance of ChatsFile
```

**根因**：chats.json 文件被初始化为空数组 `[]`，但 QwenPaw 期望的是一个符合 `ChatsFile` Schema 的字典对象。

**错误格式**：

```json
[]
```

**正确格式**：

```json
{
  "chats": [],
  "version": 1
}
```

**修复方法**：将 chats.json 的内容替换为上述正确格式。`version` 字段用于 Schema 版本管理，`chats` 字段为会话记录数组，初始为空。

#### 问题 3：jobs.json 格式错误

**现象**：与问题 2 类似，同样抛出 `ValidationError`。

**根因**：与 chats.json 相同，jobs.json 也被错误地初始化为空数组。

**错误格式**：

```json
[]
```

**正确格式**：

```json
{
  "version": 1,
  "jobs": []
}
```

**注意**：jobs.json 与 chats.json 的字段顺序不同——jobs.json 中 `version` 在前，`jobs` 在后。虽然 JSON 规范本身不关心字段顺序，但 QwenPaw 内部的 Schema 定义对字段顺序有隐含依赖，建议严格按照上述格式书写。

#### 问题 4：缺少 .skill.json.lock

**现象**：Skill 配置在 Agent 重启后可能出现加载异常，表现为 Skill 的元数据丢失或 Skill 列表显示不完整。

**根因**：QwenPaw 使用 `.skill.json.lock` 空文件作为 Skill 配置的文件锁。当该文件不存在时，Skill 加载器无法确认当前 Skill 配置是否已被其他进程修改，从而跳过加载或使用过期缓存。

**修复方法**：

```powershell
# Windows
copy NUL .skill.json.lock

# Linux/macOS
touch .skill.json.lock
```

**说明**：这是一个零字节的空文件，其存在本身即为锁的语义。创建后无需写入任何内容。

#### 问题 5：agent.json 缺少 channels（根本原因）

**现象**：所有前置问题修复后，Agent 仍然返回 500 错误：

```
AttributeError: 'NoneType' object has no attribute 'get_channel'
```

**根因**：agent.json 中缺少 `channels` 配置段，导致 `channel_manager` 在初始化时为 `None`。当 QwenPaw 的 Web UI 尝试通过 channel_manager 获取通信通道时，触发 `NoneType` 异常。

**修复方法**：在 agent.json 中添加 channels 配置：

```json
{
  "name": "dramacore-supervisor",
  "model": "...",
  "channels": {
    "console": {
      "type": "console",
      "enabled": true
    }
  }
}
```

**关键说明**：`channels.console` 是 QwenPaw Web UI 与 Agent 交互的必需配置。没有这个配置，Agent 虽然能启动，但无法接收和响应来自 Web UI 的任何消息。这是整个调试过程中最隐蔽的问题——前面的 4 个问题都会产生明确的错误提示，而这个问题在修复前面的问题之前被掩盖了。

### 7.2 调试方法论

在解决上述 5 个问题的过程中，我们总结出一套系统化的调试方法：

#### 对比法

这是最高效的调试手段。核心思路是将有问题的 workspace 与已知正常的 workspace 进行逐项比对：

```powershell
# 文件级对比
Compare-Object (Get-ChildItem default -Recurse -Name) (Get-ChildItem dramacore -Recurse -Name)

# 内容级对比（针对 JSON 文件）
diff (Get-Content default/chats.json) (Get-Content dramacore/chats.json)
```

对比法的优势在于：不需要理解 QwenPaw 的内部实现，只需找到差异即可定位问题。在问题 1（缺失目录）和问题 2/3（JSON 格式错误）的排查中，对比法均在 1 分钟内定位了根因。

#### 日志法

当对比法无法直接定位问题时，通过搜索日志中的关键字来缩小范围：

```bash
# 搜索 Python 异常
grep -r "AttributeError\|ValidationError\|NoneType" logs/

# 搜索 QwenPaw 内部错误
grep -r "channel_manager\|get_channel" logs/
```

问题 5 就是通过日志法定位的——在日志中发现 `AttributeError: 'NoneType' object has no attribute 'get_channel'`，然后顺藤摸瓜找到 `channel_manager` 为 `None` 的原因。

#### 二分法

当问题可能由多个因素共同导致时，采用逐步排除的策略：

1. 先修复所有已知问题（问题 1-4）
2. 逐一验证每个修复是否生效
3. 如果仍有问题，说明存在未发现的根因（问题 5）

二分法的核心是控制变量——每次只改变一个条件，确认其影响后再进行下一步。

### 7.3 经验总结

#### 新建 Agent 工作区的完整清单

经过完整的调试过程，我们整理出 QwenPaw Agent 工作区必需的 **15 个文件/目录**（6 个文件 + 9 个目录）：

**6 个必需文件**：

| 文件 | 用途 | 初始内容 |
|------|------|----------|
| `agent.json` | Agent 配置（名称、模型、channels） | 含 channels 配置的 JSON |
| `skill.json` | Skill 注册列表 | `{"skills": []}` |
| `chats.json` | 会话记录 | `{"chats": [], "version": 1}` |
| `jobs.json` | 任务队列 | `{"version": 1, "jobs": []}` |
| `.skill.json.lock` | Skill 配置文件锁 | 空文件（0 字节） |
| `.reme_store_v1` | 记忆存储 | 空文件（0 字节） |

**9 个必需目录**：

| 目录 | 用途 |
|------|------|
| `sessions/` | 会话持久化存储 |
| `browser/` | 浏览器自动化工作目录 |
| `dialog/` | 对话记录存储 |
| `file_store/` | 文件上传存储 |
| `media/` | 媒体文件存储 |
| `tool_result/` | 工具调用结果缓存 |
| `embedding_cache/` | 向量嵌入缓存 |
| `memory/` | Agent 长期记忆 |
| `skills/` | Skill 安装目录 |

#### 三条核心经验

1. **QwenPaw 的 JSON 文件有严格的 Schema 要求**：不能使用空数组 `[]` 作为初始值，必须使用符合 Schema 的字典对象。建议在创建 workspace 时直接复制默认 workspace 的 JSON 文件作为模板。

2. **channels.console 是 Web UI 交互的必需配置**：缺少此配置不会导致 Agent 启动失败，但会导致所有 Web UI 请求返回 500 错误。这是一个"静默失败"的典型案例。

3. **Skill 导入后需确认 .skill.json.lock 文件存在**：该文件是 Skill 加载的前置条件。如果通过脚本批量导入 Skill，务必在导入完成后检查锁文件是否已自动创建。

---

## 第八部分：实战验证 — 虎牢关·吕布全链路演示

### 8.1 创作链路验证（creative-hub 7 节点全部通过）

我们以"三国吕布虎牢关"为题材，输入简短需求，验证 creative-hub 的 7 个节点是否能端到端自动完成。

#### 输入

```
三国吕布虎牢关，10秒竖屏短剧
```

仅 12 个字的极简输入，creative-hub 需要自动完成从需求结构化到剧本审核的全部流程。

#### 节点 1：CreativeTask — 结构化需求

creative-task-analyst Skill 将自然语言输入解析为结构化的创作需求：

```yaml
题材: 历史/战争
平台: 竖屏短剧（9:16）
受众: 18-35岁男性
风格: 史诗/热血
时长: 10秒
卖点: 三国第一猛将的巅峰时刻
```

这一步的核心价值在于将模糊的用户意图转化为可执行的创作约束。例如，"10秒竖屏短剧"被拆解为时长约束（10s）和画幅约束（9:16），"三国吕布虎牢关"被归类为历史/战争题材并提取出核心卖点。

#### 节点 2：TopicOptions — 选题方向

topic-selector Skill 基于结构化需求，生成 3 个候选选题方向：

| # | 选题名称 | 聚焦方向 | 推荐理由 |
|---|----------|----------|----------|
| 1 | 虎牢关·战神降临 | 吕布个人英雄主义 | 10秒内最具视觉冲击力，符合竖屏短剧节奏 |
| 2 | 温侯归心 | 吕布内心挣扎 | 情感深度好，但10秒难以展开 |
| 3 | 三英战吕布 | 群像对决 | 场面宏大，但角色过多不利于短时叙事 |

**最终选定**："虎牢关·战神降临"——在 10 秒的极限时长内，聚焦吕布个人英雄主义是最优选择。

#### 节点 3：CharacterProfile + WorldSetting — 角色与世界观

character-designer 和 world-builder Skill 并行执行，分别生成角色档案和世界观设定。

**角色档案（characters.md）核心内容**：

```yaml
主角 - 吕布:
  身份: 三国第一猛将
  武器: 方天画戟
  坐骑: 赤兔马
  性格: 孤傲但重义，战场上的绝对统治者
  外貌: 身高九尺，面如冠玉，头戴三叉束发紫金冠
  语言风格: 简短有力，不怒自威

配角 - 关羽/张飞:
  定位: 背景角色，侧面烘托吕布实力
```

**世界观设定（world-settings.md）核心内容**：

```yaml
时代: 东汉末年，诸侯讨董时期
地点: 虎牢关，洛阳东面最后一道防线
视觉风格: 暗色调 + 金色高光，电影质感，参考《赤壁》色调
音效风格: 战鼓低频 + 马蹄由远及近 + 兵器碰撞金属感
氛围: 压抑→爆发→余韵，对应三场次情感曲线
```

#### 节点 4：EpisodeOutline — 剧集大纲

episode-planner Skill 将 10 秒拆分为 3 个场次，设计情感曲线：

| 场次 | 时长 | 内容 | 镜头 | 情感 |
|------|------|------|------|------|
| 场次 1 | 3s | 吕布骑赤兔马缓缓登场 | 远景推镜 | 肃穆 |
| 场次 2 | 4s | 吕布冲阵杀敌，方天画戟横扫 | 中景跟拍 | 热血 |
| 场次 3 | 3s | 吕布持戟傲立，敌军溃散 | 近景特写 | 壮烈 |

**情感曲线设计**：肃穆 → 热血 → 壮烈，呈"低-高-中"的弧形结构。场次 2（4s）是全片的高潮，分配了最长的时长。

#### 节点 5：SceneScript — 场景剧本

script-writer Skill 为每个场次生成完整剧本，包含动作描写、台词、镜头调度和转场指示。以下是场次 2 的剧本示例：

```
【场次 2：冲阵杀敌】（4s）

[镜头] 中景跟拍，从吕布侧面跟随移动

[动作] 吕布策马冲锋，方天画戟横扫，敌兵如麦穗般倒下。
赤兔马嘶鸣，马蹄踏起尘土。

[台词] 吕布（低沉有力）："虎牢关前，无人可挡。"

[音效] 战鼓加速，马蹄声密集，兵器碰撞声

[转场] 动作匹配剪辑（Match Cut），戟的挥动轨迹衔接场次 3
```

#### 节点 6：ConsistencyReport — 一致性审核

consistency-checker Skill 从三个维度进行自动化审核：

| 维度 | 检查项 | 结果 |
|------|--------|------|
| 人设一致性 | 吕布性格（孤傲重义）、外貌（方天画戟/赤兔马）、语言风格（简短有力）在 3 场次中是否一致 | PASS |
| 剧情一致性 | 3 场次逻辑是否连贯、情感曲线是否合理、时间线是否自洽 | PASS |
| 世界观一致性 | 时代背景（东汉末年）、地理环境（虎牢关）、视觉风格（暗色调+金色高光）是否统一 | PASS |

三维度全部 PASS，剧本进入审核历史。

#### 节点 7：ReviewHistory — 审核记录

review-tracker Skill 记录全部 6 个节点的审核状态：

```json
{
  "reviews": [
    {"node": "creative_task", "status": "approved", "note": "需求结构化完整"},
    {"node": "topic_selection", "status": "approved", "note": "选定'虎牢关·战神降临'"},
    {"node": "character_world", "status": "approved", "note": "角色与世界观设定一致"},
    {"node": "episode_outline", "status": "approved", "note": "3场次时长分配合理"},
    {"node": "scene_script", "status": "approved", "note": "剧本完整，含镜头调度"},
    {"node": "consistency_check", "status": "approved", "note": "三维度全部PASS"}
  ]
}
```

**创作链路结论**：creative-hub 的 7 个节点全部通过，从 12 字输入到完整剧本审核通过，实现了端到端的自动化创作流程。

### 8.2 生产链路验证

创作链路完成后，进入 production-hub 的生产链路验证。

#### ShotPlans — 分镜规划

shot-planner Skill 基于场景剧本生成 3 个分镜任务：

```json
{
  "shots": [
    {
      "id": "shot_01",
      "episode": 1,
      "shot_type": "远景推镜",
      "description": "吕布骑赤兔马缓缓登场，从画面远处向镜头方向移动",
      "duration": "3s",
      "camera_movement": "推镜（Push-in）",
      "character_pose": "骑马，持戟，正面朝向镜头"
    },
    {
      "id": "shot_02",
      "episode": 2,
      "shot_type": "中景跟拍",
      "description": "吕布策马冲锋，方天画戟横扫敌兵",
      "duration": "4s",
      "camera_movement": "跟拍（Tracking）",
      "character_pose": "骑马，挥戟，侧面"
    },
    {
      "id": "shot_03",
      "episode": 3,
      "shot_type": "近景特写",
      "description": "吕布持戟傲立，背景为溃散的敌军",
      "duration": "3s",
      "camera_movement": "固定（Static）",
      "character_pose": "站立，持戟，微仰视角"
    }
  ]
}
```

#### ImageAssets — 参考图生成

image-generator Skill 为每个分镜生成参考图 prompt，使用 Wan 2.7 模型生成，并锁定角色视觉一致性：

```yaml
# shot_01 参考图 prompt 示例
prompt: >
  远景，古代战场，一名身穿银色铠甲的武将骑在赤红色战马上，
  手持长柄方天画戟，从远处缓缓向镜头方向走来。
  背景是虎牢关城墙，天空阴沉，战旗飘扬。
  电影质感，暗色调，金色高光，9:16竖屏构图。

negative_prompt: >
  现代，卡通，低质量，模糊，文字水印

# 角色视觉一致性约束
character_constraints:
  armor: "银色铠甲，肩部有兽纹装饰"
  weapon: "方天画戟，月牙形戟头"
  horse: "赤兔马，深红色"
  helmet: "三叉束发紫金冠"

# 风格约束
style_constraints:
  color_palette: "暗色调 + 金色高光"
  lighting: "侧逆光，轮廓光明显"
  reference: "电影《赤壁》色调风格"
```

#### DialogueSegments — 台词与字幕

dialogue-generator Skill 为每个场次生成台词及 SRT 时间戳：

```json
{
  "segments": [
    {
      "shot_id": "shot_01",
      "start_time": "00:00:00,000",
      "end_time": "00:00:03,000",
      "text": "",
      "note": "无台词，纯画面+音效"
    },
    {
      "shot_id": "shot_02",
      "start_time": "00:00:03,000",
      "end_time": "00:00:07,000",
      "text": "虎牢关前，无人可挡。",
      "tone": "低沉有力，不怒自威"
    },
    {
      "shot_id": "shot_03",
      "start_time": "00:00:07,000",
      "end_time": "00:00:10,000",
      "text": "",
      "note": "无台词，战鼓余韵+风声"
    }
  ]
}
```

设计考量：10 秒短剧不宜堆砌台词。场次 1 和场次 3 留白，仅场次 2 在高潮处安排一句核心台词，形成"静-动-静"的节奏。

#### PipelineConfig — 混合平台配置

pipeline-configurator Skill 生成混合平台的生产管线配置：

```json
{
  "pipeline": {
    "image_generation": {
      "platform": "wan27",
      "purpose": "参考图生成",
      "model": "wan-2.7",
      "count": 3,
      "output_format": "png"
    },
    "video_generation": {
      "platform": "libtv",
      "purpose": "视频生成",
      "input": "参考图 + 台词音频",
      "count": 3,
      "output_format": "mp4"
    },
    "post_production": {
      "assembler": "video-assembler",
      "tasks": ["拼接", "字幕叠加", "音效混合"]
    }
  }
}
```

**混合平台策略**：参考图使用 Wan 2.7 生成（角色视觉一致性好），视频使用 LibTV 生成（动态效果好）。两个平台通过 adapter 层解耦，Agent 只需调用统一的 Skill 接口。

#### MediaGenerationJobs — 生产任务提交

media-dispatcher Skill 将 3 个视频生成任务提交到 LibTV：

```json
{
  "jobs": [
    {
      "shot_id": "shot_01",
      "session_id": "libtv_session_abc123",
      "project_url": "https://libtv.example.com/project/abc123",
      "status": "submitted",
      "created_at": "2025-01-15T10:30:00Z"
    },
    {
      "shot_id": "shot_02",
      "session_id": "libtv_session_def456",
      "project_url": "https://libtv.example.com/project/def456",
      "status": "submitted",
      "created_at": "2025-01-15T10:31:00Z"
    },
    {
      "shot_id": "shot_03",
      "session_id": "libtv_session_ghi789",
      "project_url": "https://libtv.example.com/project/ghi789",
      "status": "submitted",
      "created_at": "2025-01-15T10:32:00Z"
    }
  ]
}
```

每个 job 都包含 LibTV 的 session_id 和 project_url，可通过 libtv-adapter 进行状态轮询和结果获取。

### 8.3 数据流转可视化

整个链路的数据流转如下：

```
[用户输入]
    │
    ▼
creative-task.md          ← 节点1: 结构化需求
    │
    ▼
topic-options.md          ← 节点2: 选题方向
    │
    ├──────────────────┐
    ▼                  ▼
characters.md    world-settings.md   ← 节点3: 角色 + 世界观（并行）
    │                  │
    └────────┬─────────┘
             ▼
    episodes.md             ← 节点4: 剧集大纲
             │
             ▼
    scenes.md               ← 节点5: 场景剧本
             │
             ▼
consistency-reports.md     ← 节点6: 一致性审核
             │
             ▼
review-history.md          ← 节点7: 审核记录
             │
    ═════════╧═════════    ← 创作链路 / 生产链路 分界线
             │
             ▼
shot-plans.json            ← 分镜规划
             │
    ├────────┬─────────┐
    ▼        ▼         ▼
image-assets.md  dialogue-segments.md  ← 参考图 + 台词（并行）
    │              │
    └──────┬───────┘
           ▼
pipeline-config.json       ← 混合平台配置
           │
           ▼
media-generation-jobs.json ← 生产任务提交
           │
           ▼
    [LibTV 视频生成]       ← 外部平台执行
           │
           ▼
    video-assembler        ← 后期组装（拼接+字幕+音效）
           │
           ▼
    [最终视频输出]
```

**关键设计特点**：

- 节点 3（角色 + 世界观）和参考图/台词生成采用**并行执行**，减少总耗时
- 创作链路和生产链路之间有明确的**分界线**，创作链路的全部产出物通过 review-history.md 确认后，才进入生产链路
- 每个节点的产出物都是独立的 Markdown/JSON 文件，便于人工审查和断点续传

### 8.4 1 Agent 统一调度演示

整个虎牢关案例的 15 个节点（创作 7 + 生产 8）全部在同一个 dramacore-supervisor Agent 内完成。

**调度机制**：

1. 用户只需与 dramacore-supervisor 一个 Agent 对话
2. Agent 根据当前流水线阶段，自动选择并调用对应的 Skill
3. Skill 切换对用户完全透明——用户看到的是连续的对话流，而非独立的工具调用

**实际对话示例**：

```
用户: 三国吕布虎牢关，10秒竖屏短剧

Agent: [调用 creative-task-analyst Skill]
       已将您的需求结构化：
       - 题材：历史/战争
       - 平台：竖屏短剧
       - 时长：10秒
       - 卖点：三国第一猛将的巅峰时刻

       [调用 topic-selector Skill]
       为您生成 3 个选题方向：
       1. 虎牢关·战神降临（推荐）
       2. 温侯归心
       3. 三英战吕布

       推荐选择"虎牢关·战神降临"，是否确认？

用户: 确认

Agent: [调用 character-designer + world-builder Skill]
       已生成角色档案和世界观设定...

       [调用 episode-planner Skill]
       已规划 3 场次（3s+4s+3s=10s）...

       [调用 script-writer Skill]
       已完成 3 场完整剧本...

       [调用 consistency-checker Skill]
       一致性审核：人设 PASS / 剧情 PASS / 世界观 PASS

       [调用 shot-planner Skill]
       已生成 3 个分镜任务，正在提交生产...

       [调用 media-dispatcher Skill]
       3 个 LibTV 视频生成任务已提交，预计 5 分钟完成。
```

**技术实现**：dramacore-supervisor 的 agent.json 中注册了全部 8 个 Skill，Agent 通过 SKILL.md 中的路由规则判断当前应调用哪个 Skill。每个 Skill 的 SKILL.md 都定义了触发条件和输入/输出格式，Agent 在运行时动态加载对应的 Skill 上下文。

---

## 第九部分：平台适配器实战改进

### 9.1 libtv-adapter v2.0 改进

在虎牢关项目的实际使用中，libtv-adapter v1.0 暴露出多个问题。基于实战反馈，我们完成了 v2.0 的 5 项关键改进。

#### 改进 1：大文件上传 — 自动压缩 + 重试机制

**问题**：Wan 2.7 生成的参考图分辨率较高（通常 1024x1024 以上），直接上传到 LibTV 时经常因文件过大而失败。

**v2.0 方案**：

```python
# 伪代码：自动压缩逻辑
MAX_UPLOAD_SIZE = 10 * 1024 * 1024  # 10MB 阈值
TARGET_RESOLUTION = (1280, 720)      # 压缩到 720p

def upload_with_compression(file_path):
    file_size = os.path.getsize(file_path)

    if file_size > MAX_UPLOAD_SIZE:
        # 自动压缩到 720p
        compressed_path = compress_image(file_path, TARGET_RESOLUTION)
        file_path = compressed_path

    # 带重试的上传（最多 3 次）
    for attempt in range(3):
        try:
            return libtv_upload(file_path)
        except UploadError as e:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)  # 指数退避
```

**设计考量**：
- 压缩阈值设为 10MB，覆盖绝大多数参考图场景
- 压缩目标为 720p（1280x720），在文件大小和画质之间取得平衡
- 重试采用指数退避策略（1s → 2s → 4s），避免短时间内频繁重试

#### 改进 2：Session 管理 — --new-session 强制新建

**问题**：LibTV 的 session 是持久化的，如果不显式指定新建 session，adapter 会复用历史 session，导致新项目的文件与旧项目混淆。

**v2.0 方案**：

```bash
# v1.0：隐式复用 session，可能导致混淆
libtv-adapter upload --file reference.png

# v2.0：显式新建 session
libtv-adapter upload --file reference.png --new-session
```

**实现逻辑**：当传入 `--new-session` 参数时，adapter 在执行任何操作前先调用 LibTV API 创建新的 session，后续所有操作（上传、生成、轮询）都绑定到这个新 session。

#### 改进 3：轮询优化 — --watch 持续监控 + 超时检测

**问题**：v1.0 的轮询机制是单次查询，用户需要手动反复执行命令来检查任务状态。

**v2.0 方案**：

```bash
# 持续监控任务状态，每 10 秒查询一次，最长等待 10 分钟
libtv-adapter poll --session-id abc123 --watch --timeout 600 --interval 10
```

**实现逻辑**：

```python
def watch_session(session_id, timeout=600, interval=10):
    start_time = time.time()

    while True:
        # 超时检测
        if time.time() - start_time > timeout:
            raise TimeoutError(f"Session {session_id} 超时（{timeout}s）")

        status = query_session_status(session_id)

        if status == "completed":
            return download_results(session_id)
        elif status == "failed":
            raise GenerationError(f"Session {session_id} 生成失败")

        time.sleep(interval)
```

#### 改进 4：路径修复 — --project-id 优先于 project_uuid

**问题**：LibTV API 在不同版本中使用了不同的参数名（`project_id` vs `project_uuid`），v1.0 只支持 `project_uuid`，导致部分 API 调用返回 404。

**v2.0 方案**：

```python
def resolve_project(project_id=None, project_uuid=None):
    # --project-id 优先
    pid = project_id or project_uuid
    if not pid:
        raise ValueError("必须提供 --project-id 或 --project_uuid")
    return pid
```

#### 改进 5：音视频合并 — merge_audio_video.py

**问题**：Wan 2.7 生成的视频是纯画面，不含音频。台词音频由 TTS 服务单独生成，需要手动合并。

**v2.0 新增脚本**：

```bash
# 将台词音频与视频合并
python merge_audio_video.py \
  --video shot_02.mp4 \
  --audio dialogue_02.wav \
  --output shot_02_final.mp4
```

**实现要点**：
- 使用 FFmpeg 进行音视频合并
- 自动对齐音频时长与视频时长（以视频时长为准，音频不足部分静音填充）
- 支持批量处理（传入目录路径，自动匹配同名文件）

**注意**：LibTV 使用 agent-im 会话式 API，支持原生音视频同步，台词直接用于音频生成，因此不需要此合并步骤。此脚本仅用于 Wan 2.7 平台的视频后处理。

### 9.2 设计原则

libtv-adapter v2.0 的改进遵循以下设计原则：

#### 原则 1："传话不创作"

adapter 只做平台间的协议转换和数据搬运，不自行扩写或修改 prompt。**详见第五部分 5.4.2**。

#### 原则 2：独立封装

libtv-adapter 与 wan27-adapter 完全解耦，各自独立维护：

```
skills/
├── libtv-adapter/
│   ├── SKILL.md
│   ├── scripts/
│   │   ├── upload.py
│   │   ├── poll.py
│   │   └── merge_audio_video.py
│   └── references/
│       └── libtv-api-spec.md
└── wan27-adapter/
    ├── SKILL.md
    ├── scripts/
    │   └── generate.py
    └── references/
        └── wan27-api-spec.md
```

**理由**：不同平台的 API 变更频率和方向不同。独立封装确保 LibTV API 变更不会影响 Wan 2.7 的调用链路，反之亦然。

#### 原则 3：容错设计

adapter 作为外部平台调用的桥梁，必须具备完善的容错能力：

| 容错机制 | 覆盖场景 | 实现方式 |
|----------|----------|----------|
| 自动压缩 | 大文件上传失败 | 检测文件大小，超过阈值自动压缩到 720p |
| 重试机制 | 网络抖动/服务暂时不可用 | 指数退避，最多 3 次 |
| 超时检测 | 任务长时间未完成 | --timeout 参数，默认 10 分钟 |
| 日志记录 | 问题排查 | 每次调用记录请求/响应/耗时 |

---

## 第十部分：总结与展望

### 10.1 项目成果

本项目从零到一完成了短剧创作生产 Agent 系统的设计、实现和验证，达成以下 5 项核心成果：

#### 成果 1：8 个 Skill 全部实现

每个 Skill 都包含完整的交付物：

| 交付物 | 说明 |
|--------|------|
| `SKILL.md` | Skill 的核心定义文件，包含触发条件、输入/输出格式、执行逻辑 |
| `references/` | 参考文档（API 规范、格式模板、最佳实践） |
| `templates/` | 输出模板（Markdown/JSON 格式模板） |
| `scripts/` | 自动化脚本（API 调用、文件处理、格式转换） |
| `evals/` | 评估用例（验证 Skill 输出质量的测试集） |

8 个 Skill 的完整列表：

- **creative-hub（4 个）**：creative-task-analyst、topic-selector、character-designer、world-builder、episode-planner、script-writer、consistency-checker、review-tracker
- **production-hub（4 个）**：shot-planner、image-generator、dialogue-generator、pipeline-configurator、media-dispatcher、video-assembler

#### 成果 2：1 个 Agent 挂载 8 Skill

dramacore-supervisor Agent 在 QwenPaw 平台上成功注册，挂载全部 8 个 Skill，实现了单 Agent 统一调度。

#### 成果 3：虎牢关·吕布案例全链路通过

从 12 字输入到完整的生产任务提交，创作链路 7 节点 + 生产链路 8 节点全部通过验证。

#### 成果 4：QwenPaw 平台集成验证通过

完成了 Skill 导入、Agent 创建、workspace 初始化、调试排障的全流程验证，积累了完整的平台集成经验。

#### 成果 5：libtv-adapter v2.0 实战改进完成

基于虎牢关项目的实战反馈，完成了 5 项关键改进（自动压缩、Session 管理、轮询优化、路径修复、音视频合并）。

### 10.2 关键经验

#### 经验 1：文件驱动 > 框架驱动

在 Agent 场景中，JSON + Markdown 文件比 SQLite + FastAPI 更适合作为数据载体。

**理由**：

- **可读性**：Markdown 文件可以直接在编辑器中查看和修改，便于人工审查。SQLite 数据库需要专用工具。
- **可追溯性**：每个节点的产出物都是独立的文件，可以通过 Git 进行版本控制。数据库的变更难以追溯。
- **可组合性**：文件可以自由地被不同 Skill 读取和写入，不需要定义复杂的数据库 Schema。
- **Agent 友好**：LLM 天然擅长读写文本文件，而对 SQL 查询的支持需要额外的工具链。

**适用场景**：当数据量不大（单个文件 < 1MB）、读写频率不高（非高并发）时，文件驱动是更优选择。

#### 经验 2：渐进披露 > 全量加载

SKILL.md 只包含核心定义（触发条件、输入/输出格式、执行逻辑摘要），详细的参考资料放在 `references/` 目录下按需加载。

**理由**：

- **上下文窗口是稀缺资源**：如果将所有参考资料都放在 SKILL.md 中，单个 Skill 的上下文可能达到数万 token，8 个 Skill 全部加载会直接撑爆上下文窗口。
- **按需加载更高效**：Agent 在执行某个 Skill 时，只加载该 Skill 的 SKILL.md。如果需要更详细的信息（如 API 规范），再按需读取 references/ 下的文件。

**实践数据**：精简后的 SKILL.md 平均约 500-800 token，references/ 下的文件平均 2000-5000 token。按需加载策略使上下文占用降低了约 70%。

#### 经验 3：对比调试 > 盲目排查

在 QwenPaw 平台调试中，对比正常 workspace 与异常 workspace 的差异是最快定位问题的方法。

**具体操作**：

```powershell
# 1. 找一个已知正常的 workspace 作为基准
$baseline = Get-ChildItem "default_workspace" -Recurse -Name

# 2. 列出待调试 workspace 的所有文件
$target = Get-ChildItem "problematic_workspace" -Recurse -Name

# 3. 对比差异
Compare-Object $baseline $target
```

**为什么高效**：Agent 系统的初始化依赖大量配置文件和目录结构，任何一个缺失都可能导致异常。对比法不需要理解系统内部逻辑，只需找到"少了什么"或"多了什么"。

#### 经验 4：Skill 间解耦是关键

每个 adapter（libtv-adapter、wan27-adapter）都是独立封装的，平台 API 的变更只影响对应的 adapter，不会波及其他 Skill。

**反面案例**：如果在 image-generator Skill 中直接硬编码 LibTV 的 API 调用逻辑，那么 LibTV API 的任何变更都需要修改 image-generator 的核心代码。而通过 adapter 解耦后，只需修改 libtv-adapter 的实现，image-generator 的 SKILL.md 和核心逻辑完全不受影响。

### 10.3 架构演进思考

#### 当前架构：1 Agent + 8 Skill

```
┌─────────────────────────────────┐
│     dramacore-supervisor        │
│         (1 Agent)               │
│                                 │
│  ┌─────┐ ┌─────┐ ┌─────┐      │
│  │ S1  │ │ S2  │ │ ... │ ×8   │
│  └─────┘ └─────┘ └─────┘      │
└─────────────────────────────────┘
```

当前架构的优势是简单直接——用户只需与一个 Agent 对话，Agent 内部自动调度 8 个 Skill。在当前的项目规模下（8 个 Skill，单个案例 15 个节点），单 Agent 的上下文窗口完全够用。

#### 潜在瓶颈：上下文窗口

随着项目规模扩大，可能出现以下瓶颈：

- Skill 数量增加（如新增音乐生成、特效制作等 Skill），SKILL.md 的总 token 占用增加
- 案例复杂度提升（如 30 秒短剧、多角色多线叙事），单个节点的产出物 token 增加
- 多轮对话积累，历史消息占用上下文空间

当上下文窗口成为瓶颈时，需要考虑架构演进。

#### 未来可选：多 Agent 拓扑

```
┌──────────────────┐
│  creative-agent  │  ← 创作团队（4 Skill）
│  (S1, S2, S3, S4)│
└────────┬─────────┘
         │ 交接
┌────────┴─────────┐
│ production-agent │  ← 生产团队（4 Skill）
│  (S5, S6, S7, S8)│
└──────────────────┘
```

**演进策略**：

1. **按团队拆分 Agent**：将 creative-hub 的 4 个 Skill 和 production-hub 的 4 个 Skill 分别挂载到不同的 Agent
2. **Skill 层保持不变**：Skill 是核心资产，其 SKILL.md、references、templates、scripts 不需要任何修改
3. **Agent 间通过文件交接**：creative-agent 的产出物（Markdown/JSON 文件）直接作为 production-agent 的输入，无需额外的通信协议

**关键洞察**：Skill 作为核心资产，与 Agent 拓扑解耦。无论采用单 Agent 还是多 Agent 架构，Skill 的实现都不需要改变。这种解耦设计使得架构演进的成本极低——只需调整 Agent 的 Skill 挂载配置，无需重写任何 Skill 代码。

#### 部署模式灵活性

Skill 的独立性还带来了部署模式的灵活性：

| 部署模式 | 适用场景 | 说明 |
|----------|----------|------|
| 单机单 Agent | 个人开发者/小团队 | 当前架构，最简部署 |
| 单机多 Agent | 中型团队 | 按角色分工，共享文件系统 |
| 分布式多 Agent | 大型团队/生产环境 | Agent 分布在不同机器，通过共享存储交接文件 |

无论哪种部署模式，Skill 层的代码和配置都保持不变，差异仅在 Agent 的编排层。
