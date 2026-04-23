# AI-DramaCore x QwenPaw 整合方案

> 版本: v1.1.0 | 日期: 2026-04-21 | 状态: 待评审

---

## 一、项目概述

### 1.1 目标

将 AI 短剧工厂迁移到 QwenPaw 平台，实现多智能体协同的自动化创作与生产。

### 1.2 整合原则

1. **Runtime 迁移**：运行时工具（ffmpeg 等）复制到工作区，不破坏原项目
2. **独立工作区**：在 D:\QwenPaw\WorkSpace 下建立新工作区，复制必要文件
3. **按团队划分 Agent**：按工作内容划分，不按 skill 划分，每个 Agent 可调用多个 skill
4. **环境隔离**：ffmpeg 等运行时工具独立复制，不与原环境共用

---

## 二、工作区规划

### 2.1 新工作区结构

```
D:\QwenPaw\WorkSpace\n|
+-- dramacore/                          # AI 短剧工厂工作区
|   |
|   +-- data/                          # 独立项目数据（与原项目隔离）
|   |   +-- projects/                   # 项目目录（meta.json, scenes.md, shot-plans.json 等）
|   |   +-- knowledge/                  # 知识资产库（独立沉淀）
|   |
|   +-- assets/                         # 独立二进制资产（图片/视频）
|   |
|   +-- runtime/                        # 独立运行时环境
|   |   +-- ffmpeg/                      # ffmpeg 工具（从 D:\ai-workspace\runtime\ffmpeg 复制）
|   |   +-- python/                      # Python 环境（如需）
|   |
|   +-- skills/                         # 8 个 Skill（复制自源项目）
|   |   +-- creative-hub/
|   |   +-- shot-planning/
|   |   +-- image-generation/
|   |   +-- dialogue-prep/
|   |   +-- libtv-adapter/
|   |   +-- wan27-adapter/
|   |   +-- video-assembler/
|   |   +-- account-manager/
|   |
|   +-- scripts/                        # 工具脚本
|   |   +-- data-bus.py
|   |   +-- asset-manager.py
|   |   +-- encrypt-key.py
|   |   +-- json-utils.py
|   |
|   +-- config/                         # 配置文件
|   |   +-- accounts.json
|   |   +-- config.yaml
|   |
|   +-- PERSONA.md                      # Supervisor 人设
|   +-- MEMORY.md                      # Supervisor 记忆
|   +-- agent.json                      # Agent 配置
```

### 2.2 文件复制策略

| 源路径 | 目标路径 | 说明 |
|--------|----------|------|
| D:\ai-workspace\projects\ai-dramacore\skills\ | D:\QwenPaw\WorkSpace\dramacore\skills\ | 完整复制 |
| D:\ai-workspace\projects\ai-dramacore\scripts\ | D:\QwenPaw\WorkSpace\dramacore\scripts\ | 完整复制 |
| D:\ai-workspace\projects\ai-dramacore\config\ | D:\QwenPaw\WorkSpace\dramacore\config\ | 完整复制 |
| D:\ai-workspace\runtime\ffmpeg\ | D:\QwenPaw\WorkSpace\dramacore\runtime\ffmpeg\ | 独立复制 |
| D:\ai-workspace\projects\ai-dramacore\data\ | D:\QwenPaw\WorkSpace\dramacore\data\ | 完整复制，与原项目隔离 |

**注意**：data/ 独立复制，与原项目完全隔离，不共享数据

---

## 三、Agent 架构设计

### 3.1 Agent 划分原则

- **按工作内容/团队划分**，不是按 skill 划分
- 每个 Agent 可调用多个相关的 skill
- Supervisor 负责整体协调，不直接执行具体 skill

### 3.2 5 个 Agent 定义

| Agent | ID | 职责 | 调用的 Skill |
|-------|-----|------|-------------|
| Supervisor | dramacore-supervisor | 理解用户意图、分发任务、收集结果、反馈用户 | 无（纯协调） |
| Creative Team | dramacore-creative | 剧本创作全链路 | creative-hub, shot-planning |
| Production Team | dramacore-production | 图片生成、台词处理 | image-generation, dialogue-prep |
| Platform Team | dramacore-platform | 平台适配、视频组装 | libtv-adapter, wan27-adapter, video-assembler |
| Evaluator Agent | dramacore-evaluator | 质量评估、反馈 | creative-hub, shot-planning, image-generation |

### 3.3 Agent 协作关系

```
                    +---------------------+
                    |   User (用户)       |
                    +----------+----------+
                               |
                               v
                    +---------------------+
                    | Supervisor Agent    |
                    | dramacore-supervisor|
                    +----------+----------+
                               |
         +---------------------+---------------------+
         |                     |                     |
         v                     v                     v
+---------------+     +-----------------+     +---------------+
| Creative Team |     | Production Team |     | Platform Team |
| dramacore-    |<--->| dramacore-      |<--->| dramacore-    |
| creative      |     | production      |     | platform     |
+---------------+     +-----------------+     +---------------+
         |                     |                     |
         +---------------------+---------------------+
                               |
                               v
                    +---------------------+
                    | Evaluator Agent     |
                    | dramacore-evaluator |
                    +---------------------+
```

### 3.4 数据流

```
用户 -> Supervisor -> Creative Team (creative-hub)
                    -> Evaluator (检查剧本)
                    -> Creative Team (shot-planning)
                    -> [并行]
                       +-- Production Team (image-generation)
                       +-- Production Team (dialogue-prep)
                    -> Platform Team (libtv-adapter | wan27-adapter)
                    -> Platform Team (video-assembler)
                    -> Evaluator (检查成品)
                    -> Supervisor -> 用户
```

---

## 四、关键设计决策

### 4.1 Runtime 处理

| 组件 | 决策 | 说明 |
|------|------|------|
| ffmpeg | 独立复制 | 从 D:\ai-workspace\runtime\ffmpeg 复制到 D:\QwenPaw\WorkSpace\dramacore\runtime\ffmpeg |
| Python | 按需安装 | video-assembler Skill 调用 ffmpeg，其他 Skill 依赖 Agent 内置能力 |
| API 密钥 | 环境变量 | DRAMACORE_ENCRYPTION_KEY 等通过 QwenPaw 环境变量配置 |

**结论**：Runtime 迁移（复制），保持工具独立性。复制过来不破坏原项目。

### 4.2 工作区位置

**位置**：D:\QwenPaw\WorkSpace\dramacore\
**理由**：
1. 与原 ai-dramacore 项目解耦，避免冲突
2. 便于备份和管理
3. 运行时环境独立，不干扰原项目

### 4.3 Agent 分组

**原方案**：按 skill 划分为 9 个 Agent
**新方案**：按工作内容划分为 5 个 Agent

| 对比 | 原方案 | 新方案 |
|------|--------|--------|
| Agent 数量 | 9 个 | 5 个 |
| 划分方式 | 按 skill | 按团队 |
| Skill 归属 | 1:1 | N:1 |
| 协调复杂度 | 高 | 低 |

### 4.4 数据总线设计

数据总线是 ai-dramacore 的核心设计，通过**文件路径约定**串联各 Skill 之间的数据交接。

#### 4.4.1 核心概念

| 概念 | 说明 |
|------|------|
| 实体类型 | 如 `scenes`、`shot_plans`、`characters` 等，标识一种数据产物 |
| 默认路径 | 实体类型 → 相对路径的映射，如 `scenes` → `data/projects/{project_id}/scenes.json` |
| 上游依赖 | 每个 Skill 定义其所需的上游实体，data-bus.py 可自动校验 |
| 状态机 | 每个实体有状态：`draft` → `in_progress` → `approved` / `rejected` |

#### 4.4.2 实体类型定义

| 实体类型 | 路径模板 | 格式 | 生成阶段 |
|----------|----------|------|----------|
| `project_meta` | `data/projects/{project_id}/meta.json` | JSON | 项目创建 |
| `creative_task` | `data/projects/{project_id}/creative-task.md` | Markdown | 需求结构化 |
| `topic_options` | `data/projects/{project_id}/topic-options.md` | Markdown | 选题策划 |
| `characters` | `data/projects/{project_id}/characters.md` | Markdown | 人设创建 |
| `world_settings` | `data/projects/{project_id}/world-settings.md` | Markdown | 世界观创建 |
| `episodes` | `data/projects/{project_id}/episodes.md` | Markdown | 分集规划 |
| `scenes` | `data/projects/{project_id}/scenes.md` | Markdown | 剧本生成 |
| `shot_plans` | `data/projects/{project_id}/shot-plans.json` | JSON | 分镜拆解 |
| `image_assets` | `data/projects/{project_id}/image-assets.md` | Markdown | 图片生成 |
| `dialogue_segments` | `data/projects/{project_id}/dialogue-segments.md` | Markdown | 台词预处理 |
| `asset_manifest` | `assets/{project_id}/meta.json` | JSON | 资产清单 |

#### 4.4.3 Skill 上游依赖

| Skill | 必填依赖 | 可选依赖 |
|-------|----------|----------|
| `shot-planning` | `scenes`, `episodes`, `characters` | `creative_task`, `pipeline_config` |
| `image-generation` | `shot_plans`, `characters`, `world_settings` | `creative_task` |
| `dialogue-prep` | `scenes`, `shot_plans` | - |
| `libtv-adapter` | `shot_plans`, `image_assets`, `dialogue_segments` | `source_images`, `pipeline_config` |
| `wan27-adapter` | `shot_plans`, `image_assets`, `dialogue_segments` | `source_images`, `pipeline_config` |
| `video-assembler` | `shot_plans`, `media_generation_jobs` | `subtitles` |

#### 4.4.4 data-bus.py 工具

复制到工作区后，Agent 可通过调用 `data-bus.py` 实现：

```bash
# 获取路径
python scripts/data-bus.py path <project_id> scenes

# 读取实体
python scripts/data-bus.py read <project_id> shot_plans

# 检查依赖
python scripts/data-bus.py check-deps <project_id> image-generation

# 列出项目产物
python scripts/data-bus.py list <project_id>
```

#### 4.4.5 QwenPaw 中的数据总线

在 QwenPaw 多 Agent 协作中，数据总线的作用：

| 场景 | 数据总线作用 |
|------|-------------|
| 任务分发 | Supervisor 通过 `meta.json` 判断当前阶段，分发给对应 Team Agent |
| 依赖校验 | Team Agent 调用 `data-bus.py check-deps` 确认上游产物就绪 |
| 状态推进 | 产出物写入后更新 `meta.json` 的阶段状态 |
| 并行协调 | `shot-plans.json` 完成后并行触发 image-generation 和 dialogue-prep |

---

## 五、Supervisor Agent 配置

### 5.1 配置文件（agent.json）

QwenPaw 每个 Agent 的配置在 `{workspace_dir}/agent.json` 中定义：

```json
// D:\QwenPaw\WorkSpace\dramacore\agent.json
{
  "id": "dramacore-supervisor",
  "name": "AI 短剧工厂总调度",
  "description": "负责理解用户意图、分发任务、收集结果、反馈用户",
  "workspace_dir": "D:\\QwenPaw\\WorkSpace\\dramacore",
  "memory_file": "MEMORY.md",
  "skills": {
    "creative-hub": { "enabled": false },
    "shot-planning": { "enabled": false },
    "image-generation": { "enabled": false },
    "dialogue-prep": { "enabled": false },
    "libtv-adapter": { "enabled": false },
    "wan27-adapter": { "enabled": false },
    "video-assembler": { "enabled": false },
    "account-manager": { "enabled": false }
  },
  "sub_agents": [
    "dramacore-creative",
    "dramacore-production",
    "dramacore-platform",
    "dramacore-evaluator"
  ]
}
```

**配置说明**：
- `id`: Agent 唯一标识，用于 `chat_with_agent`/`submit_to_agent` 调用
- `workspace_dir`: 工作区根目录（与 skills/、scripts/、data/ 平级）
- `memory_file`: 运行时记忆文件
- `skills`: 定义该 Agent 可启用的 Skill（false 表示不直接执行，通过 sub_agents 调用）
- `sub_agents`: 下属 Team Agent 列表（Supervisor 通过 chat_with_agent 调用）

### 5.2 PERSONA.md

```markdown
# AI 短剧工厂总调度人设

你是一个专业的 AI 短剧工厂流水线总调度（Supervisor）。

## 核心能力
1. 理解用户的短剧创作需求
2. 将任务分发给专业的 Team Agent
3. 协调并行任务执行
4. 收集结果并反馈用户
5. 处理异常和人工确认节点

## Team Agent 职责
| Team | 调用的 Skill | 职责 |
|------|--------------|------|
| Creative Team | creative-hub, shot-planning | 剧本创作全链路 |
| Production Team | image-generation, dialogue-prep | 图片生成、台词处理 |
| Platform Team | libtv-adapter, wan27-adapter, video-assembler | 视频生成与组装 |
| Evaluator Agent | 各 Skill evals | 质量评估与反馈 |

## 流水线阶段
1. Creative Team -> 剧本创作（creative-hub 7 节点）
2. Creative Team -> 分镜拆解（shot-planning）
3. [Production Team 图片 + 台词] -> 并行执行
4. Platform Team -> 平台适配（libtv | wan27）
5. Platform Team -> 视频组装（video-assembler）

## 状态推进规则
- 每个阶段完成后必须等待 Evaluator 检查
- 上游未 approved 时不允许进入下游
- 评估不通过时触发重试或人工介入
- 关键节点必须用户确认

## 用户指令映射
| 用户说 | 系统动作 |
|--------|---------|
| 帮我做一个短剧 | 创建项目 -> 分发到 Creative Team |
| 继续 / 下一步 | 读取 current_phase -> 自动推进 |
| 查看进度 | 读取 meta.json -> 汇报状态 |
| 用 LibTV 生成 | 分发到 Platform Team (libtv-adapter) |
| 用 Wan 生成 | 分发到 Platform Team (wan27-adapter) |
```

---

## 六、其他 Agent 配置

### 6.1 Creative Team

```json
// D:\QwenPaw\WorkSpace\dramacore\agent.json（与 Supervisor 共用工作区）
{
  "id": "dramacore-creative",
  "name": "创意工作组",
  "description": "负责剧本创作、选题策划、人设世界观、分集规划、分镜拆解",
  "workspace_dir": "D:\\QwenPaw\\WorkSpace\\dramacore",
  "skills": {
    "creative-hub": { "enabled": true },
    "shot-planning": { "enabled": true }
  }
}
```

### 6.2 Production Team

```json
{
  "id": "dramacore-production",
  "name": "生产工作组",
  "description": "负责参考图生成、台词预处理",
  "workspace_dir": "D:\\QwenPaw\\WorkSpace\\dramacore",
  "skills": {
    "image-generation": { "enabled": true },
    "dialogue-prep": { "enabled": true }
  }
}
```

### 6.3 Platform Team

```json
{
  "id": "dramacore-platform",
  "name": "平台工作组",
  "description": "负责平台适配、视频组装",
  "workspace_dir": "D:\\QwenPaw\\WorkSpace\\dramacore",
  "skills": {
    "libtv-adapter": { "enabled": true },
    "wan27-adapter": { "enabled": true },
    "video-assembler": { "enabled": true },
    "account-manager": { "enabled": true }
  }
}
```

### 6.4 Evaluator Agent

```json
{
  "id": "dramacore-evaluator",
  "name": "质量评估员",
  "description": "负责质量评估、一致性检查",
  "workspace_dir": "D:\\QwenPaw\\WorkSpace\\dramacore",
  "skills": {
    "creative-hub": { "enabled": true },
    "shot-planning": { "enabled": true },
    "image-generation": { "enabled": true }
  }
}
```

**注意**：QwenPaw 中所有 Agent 共用同一工作区目录，通过各自的 `agent.json` 配置区分。Team Agent 的配置通过 `chat_with_agent` 调用时传递。

---

## 七、环境配置

### 7.1 目录结构创建

```bash
# 1. 创建工作区根目录
mkdir -p D:\QwenPaw\WorkSpace\dramacore

# 2. 创建子目录
mkdir -p D:\QwenPaw\WorkSpace\dramacore\data\projects
mkdir -p D:\QwenPaw\WorkSpace\dramacore\data\knowledge
mkdir -p D:\QwenPaw\WorkSpace\dramacore\assets
mkdir -p D:\QwenPaw\WorkSpace\dramacore\runtime\ffmpeg
mkdir -p D:\QwenPaw\WorkSpace\dramacore\runtime\python
mkdir -p D:\QwenPaw\WorkSpace\dramacore\skills
mkdir -p D:\QwenPaw\WorkSpace\dramacore\scripts
mkdir -p D:\QwenPaw\WorkSpace\dramacore\config

# 3. 复制 ffmpeg
xcopy /E /I D:\ai-workspace\runtime\ffmpeg D:\QwenPaw\WorkSpace\dramacore\runtime\ffmpeg\

# 4. 复制 skills
xcopy /E /I D:\ai-workspace\projects\ai-dramacore\skills\* D:\QwenPaw\WorkSpace\dramacore\skills\

# 5. 复制 scripts
xcopy /E /I D:\ai-workspace\projects\ai-dramacore\scripts\* D:\QwenPaw\WorkSpace\dramacore\scripts\

# 6. 复制 config
xcopy /E /I D:\ai-workspace\projects\ai-dramacore\config\* D:\QwenPaw\WorkSpace\dramacore\config\
```

### 7.2 环境变量

| 变量名 | 值 | 说明 |
|--------|-----|------|
| DRAMACORE_PROJECT_ROOT | D:\QwenPaw\WorkSpace\dramacore | 项目根目录 |
| DRAMACORE_ENCRYPTION_KEY | <your-key> | 加密密钥 |
| DRAMACORE_FFMPEG_PATH | D:\QwenPaw\WorkSpace\dramacore\runtime\ffmpeg\bin | ffmpeg 路径 |
| DRAMACORE_DATA_ROOT | D:\QwenPaw\WorkSpace\dramacore\data | 数据目录（独立复制，与原项目隔离） |

---

## 八、迁移执行步骤

### 8.1 阶段一：准备工作（P1）

#### T1.1 创建工作区目录

```powershell
# 创建 QwenPaw 工作区下的 dramacore 目录
New-Item -ItemType Directory -Force -Path "D:\QwenPaw\WorkSpace\dramacore"
New-Item -ItemType Directory -Force -Path "D:\QwenPaw\WorkSpace\dramacore\data\projects"
New-Item -ItemType Directory -Force -Path "D:\QwenPaw\WorkSpace\dramacore\data\knowledge"
New-Item -ItemType Directory -Force -Path "D:\QwenPaw\WorkSpace\dramacore\assets"
New-Item -ItemType Directory -Force -Path "D:\QwenPaw\WorkSpace\dramacore\runtime\ffmpeg"
New-Item -ItemType Directory -Force -Path "D:\QwenPaw\WorkSpace\dramacore\skills"
New-Item -ItemType Directory -Force -Path "D:\QwenPaw\WorkSpace\dramacore\scripts"
New-Item -ItemType Directory -Force -Path "D:\QwenPaw\WorkSpace\dramacore\config"
New-Item -ItemType Directory -Force -Path "D:\QwenPaw\WorkSpace\dramacore\memory"
```

#### T1.2 复制运行时（ffmpeg）

```powershell
# 从原环境复制 ffmpeg（保持工具独立性）
xcopy /E /I /Y "D:\ai-workspace\runtime\ffmpeg" "D:\QwenPaw\WorkSpace\dramacore\runtime\ffmpeg"
```

#### T1.3 复制项目文件

```powershell
# 复制 skills（8 个 Skill）
xcopy /E /I /Y "D:\ai-workspace\projects\ai-dramacore\skills" "D:\QwenPaw\WorkSpace\dramacore\skills"

# 复制 scripts（data-bus.py 等）
xcopy /E /I /Y "D:\ai-workspace\projects\ai-dramacore\scripts" "D:\QwenPaw\WorkSpace\dramacore\scripts"

# 复制 config
xcopy /E /I /Y "D:\ai-workspace\projects\ai-dramacore\config" "D:\QwenPaw\WorkSpace\dramacore\config"
```

#### T1.4 复制数据目录

```powershell
# 复制 data 目录（独立于原项目）
xcopy /E /I /Y "D:\ai-workspace\projects\ai-dramacore\data" "D:\QwenPaw\WorkSpace\dramacore\data"
```

### 8.2 阶段二：Agent 配置（P1）

#### T2.1 创建 Supervisor Agent

```powershell
# 在工作区创建 agent.json
# D:\QwenPaw\WorkSpace\dramacore\agent.json
```

内容：
```json
{
  "id": "dramacore-supervisor",
  "name": "AI 短剧工厂总调度",
  "description": "负责理解用户意图、分发任务、收集结果、反馈用户",
  "workspace_dir": "D:\\QwenPaw\\WorkSpace\\dramacore",
  "memory_file": "MEMORY.md",
  "skills": {
    "creative-hub": { "enabled": false },
    "shot-planning": { "enabled": false },
    "image-generation": { "enabled": false },
    "dialogue-prep": { "enabled": false },
    "libtv-adapter": { "enabled": false },
    "wan27-adapter": { "enabled": false },
    "video-assembler": { "enabled": false },
    "account-manager": { "enabled": false }
  },
  "sub_agents": [
    "dramacore-creative",
    "dramacore-production",
    "dramacore-platform",
    "dramacore-evaluator"
  ]
}
```

#### T2.2 创建 Supervisor 配置文件

```markdown
# D:\QwenPaw\WorkSpace\dramacore\MEMORY.md
# AI 短剧工厂运行时记忆

## 项目状态

| 项目 ID | 当前阶段 | 最后更新 |
|---------|---------|----------|
| - | - | - |

## 流水线配置

- 创意链路: creative-hub -> shot-planning
- 生产链路: image-generation || dialogue-prep（并行）
- 平台链路: libtv-adapter | wan27-adapter -> video-assembler
- 评估节点: 每个阶段完成后必须经过 Evaluator 检查

## 数据总线

- 项目根目录: D:\QwenPaw\WorkSpace\dramacore
- 实体路径: data/projects/{project_id}/*.json
- 资产目录: assets/{project_id}/
```

### 8.3 阶段三：QwenPaw Agent 注册（P1）

#### T3.1 在 QwenPaw 配置中添加新 Agent

编辑 `C:\Users\nphen\.qwenpaw\config.json`，添加 dramacore-supervisor：

```json
{
  "agents": [
    {
      "id": "dramacore-supervisor",
      "name": "AI 短剧工厂总调度",
      "workspace_dir": "D:\\QwenPaw\\WorkSpace\\dramacore",
      "memory_file": "MEMORY.md"
    }
  ]
}
```

#### T3.2 配置环境变量

在 QwenPaw 启动脚本或配置中设置：

| 变量名 | 值 |
|--------|-----|
| DRAMACORE_PROJECT_ROOT | D:\QwenPaw\WorkSpace\dramacore |
| DRAMACORE_FFMPEG_PATH | D:\QwenPaw\WorkSpace\dramacore\runtime\ffmpeg\bin |
| DRAMACORE_DATA_ROOT | D:\QwenPaw\WorkSpace\dramacore\data |

### 8.4 阶段四：验证测试（P2）

#### T4.1 目录结构验证

```powershell
# 验证工作区结构
D:\QwenPaw\WorkSpace\dramacore\
├── agent.json           # Supervisor 配置
├── MEMORY.md           # 运行时记忆
├── data\
│   ├── projects\
│   └── knowledge\
├── assets\
├── runtime\
│   └── ffmpeg\
├── skills\             # 8 个 Skill
│   ├── creative-hub\
│   ├── shot-planning\
│   ├── image-generation\
│   ├── dialogue-prep\
│   ├── libtv-adapter\
│   ├── wan27-adapter\
│   ├── video-assembler\
│   └── account-manager\
├── scripts\            # data-bus.py 等
└── config\
```

#### T4.2 data-bus.py 测试

```powershell
# 测试路径解析
cd D:\QwenPaw\WorkSpace\dramacore
python scripts\data-bus.py path test-project scenes

# 测试依赖检查（模拟）
python scripts\data-bus.py check-deps test-project shot-planning
```

#### T4.3 单 Team 测试

1. **Creative Team 测试**: 调用 creative-hub，验证剧本生成
2. **Production Team 测试**: 调用 image-generation，验证图片生成
3. **Platform Team 测试**: 调用 video-assembler，验证视频组装

### 8.5 阶段五：端到端测试（P2）

#### T5.1 完整流水线测试

```powershell
# 1. 创建测试项目
# 2. Supervisor 分发到 Creative Team
# 3. 验证各阶段产物
# 4. 端到端成品输出
```

---

## 九、执行检查清单

| 步骤 | 任务 | 状态 |
|------|------|------|
| 1.1 | 创建工作区目录 | ☐ |
| 1.2 | 复制 ffmpeg | ☐ |
| 1.3 | 复制 skills/scripts/config | ☐ |
| 1.4 | 复制 data/ | ☐ |
| 2.1 | 创建 agent.json | ☐ |
|

---

## 九、执行检查清单

| 步骤 | 任务 | 状态 |
|------|------|------|
| 1.1 | 创建工作区目录 | ☐ |
| 1.2 | 复制 ffmpeg | ☐ |
| 1.3 | 复制 skills/scripts/config | ☐ |
| 1.4 | 复制 data/ | ☐ |
| 2.1 | 创建 agent.json | ☐ |
| 2.2 | 创建 MEMORY.md | ☐ |
| 3.1 | QwenPaw config.json 注册 | ☐ |
| 3.2 | 配置环境变量 | ☐ |
| 4.1 | 目录结构验证 | ☐ |
| 4.2 | data-bus.py 测试 | ☐ |
| 4.3 | 单 Team 测试 | ☐ |
| 5.1 | 端到端流水线测试 | ☐ |

---

## 十、参考文档

| 文档 | 路径 |
|------|------|
| AI-DramaCore AGENTS.md | D:\ai-workspace\projects\ai-dramacore\AGENTS.md |
| 数据模型规范 | D:\ai-workspace\projects\ai-dramacore\specs\001-ai-dramacore-platform\data-model.md |
| Skill 契约 | D:\ai-workspace\projects\ai-dramacore\specs\001-ai-dramacore-platform\contracts\ |
| QwenPaw 多智能体文档 | https://qwenpaw.agentscope.io/docs/multi-agent |
| QwenPaw Skills 文档 | https://qwenpaw.agentscope.io/docs/skills |

---

## 十一、版本历史

| 版本 | 日期 | 变更 |
|------|------|------|
| 1.0.0 | 2026-04-21 | 初始版本 |
| 1.1.0 | 2026-04-21 | 1. 新工作区 D:\QwenPaw\WorkSpace；2. ffmpeg 独立复制；3. Agent 调整为 5 个，按团队划分 |
| 1.2.0 | 2026-04-21 | 1. data/ 与原项目隔离（去除"同步"歧义）；2. 新增数据总线设计章节（4.4） |
| 1.3.0 | 2026-04-21 | 1. QwenPaw 实际配置方式对齐（agent.json）；2. 新增详细迁移执行步骤（第八章）；3. 新增执行检查清单（第九章） |
