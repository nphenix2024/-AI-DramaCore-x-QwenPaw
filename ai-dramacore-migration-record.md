# AI-DramaCore QwenPaw 迁移执行记录
> 日期: 2026-04-21 | 版本: v1.1.0

---

## 一、为什么迁移

### 1.1 目标
将 AI 短剧工厂（ai-dramacore）整合到 QwenPaw 平台，实现多 Agent 协同的自动化创作与生产。

### 1.2 整合原则

| 原则 | 说明 |
|------|------|
| Runtime 迁移 | ffmpeg 等运行时工具复制到工作区，不破坏原项目 |
| 独立工作区 | 在 D:\QwenPaw\WorkSpace\ 下建立新工作区，与原项目隔离 |
| 按团队划分 Agent | 不按 skill 划分，每个 Agent 可调用多个 skill |
| 环境隔离 | ffmpeg 等工具独立复制，不与原环境共用 |

### 1.3 迁移模式
复制，非符号链接。QwenPaw 工作区的 data/ 与原项目完全隔离。

---

## 二、目标架构

### 2.1 5 个 Agent 划分

| Agent | ID | 职责 | 调用的 Skill |
|-------|-----|------|-------------|
| Supervisor | dramacore-supervisor | 理解用户意图、分发任务、收集结果 | 无（纯协调） |
| Creative Team | dramacore-creative | 剧本创作全链路 | creative-hub, shot-planning |
| Production Team | dramacore-production | 图片生成、台词处理 | image-generation, dialogue-prep |
| Platform Team | dramacore-platform | 平台适配、视频组装 | libtv-adapter, wan27-adapter, video-assembler |
| Evaluator Agent | dramacore-evaluator | 质量评估、反馈 | creative-hub, shot-planning, image-generation |

### 2.2 数据总线设计

核心概念：通过文件路径约定串联各 Skill 之间的数据交接。

| 概念 | 说明 |
|------|------|
| 实体类型 | 如 scenes、shot_plans，标识一种数据产物 |
| 默认路径 | 实体类型到路径的映射 |
| 上游依赖 | 每个 Skill 定义其所需的上游实体，通过 data-bus.py 自动校验 |
| 状态机 | 每个实体有状态：draft -> in_progress -> approved / rejected |

### 2.3 Skill 上游依赖

| Skill | 必填依赖 | 可选依赖 |
|-------|----------|----------|
| shot-planning | scenes, episodes, characters | creative_task, pipeline_config |
| image-generation | shot_plans, characters, world_settings | creative_task |
| dialogue-prep | scenes, shot_plans | - |
| libtv-adapter | shot_plans, image_assets, dialogue_segments | source_images |
| video-assembler | shot_plans, media_generation_jobs | subtitles |

### 2.4 流水线阶段

剧本创作（creative-hub）-> 分镜拆解（shot-planning）
                         -> [并行执行]
                            +-- 图片生成（image-generation）
                            +-- 台词处理（dialogue-prep）
                         -> 平台适配（libtv | wan27）
                         -> 视频组装（video-assembler）
                         -> 质量评估（Evaluator）
---

## 三、执行步骤

### 阶段一：创建工作区

目的：为 ai-dramacore 在 QwenPaw 下建立独立工作区，与原项目解耦。

创建 9 个目录：data\projects\, data\knowledge\, assets\, runtime\ffmpeg\, skills\, scripts\, config\, memory\n
执行命令：
```
mkdir D:\QwenPaw\WorkSpace\dramacore
mkdir D:\QwenPaw\WorkSpace\dramacore\data\projects
mkdir D:\QwenPaw\WorkSpace\dramacore\data\knowledge
mkdir D:\QwenPaw\WorkSpace\dramacore\assets
mkdir D:\QwenPaw\WorkSpace\dramacore\runtime\ffmpeg
mkdir D:\QwenPaw\WorkSpace\dramacore\skills
mkdir D:\QwenPaw\WorkSpace\dramacore\scripts
mkdir D:\QwenPaw\WorkSpace\dramacore\config
mkdir D:\QwenPaw\WorkSpace\dramacore\memory
```

结果：9 个目录创建成功

---

### 阶段二：复制运行时

目的：ffmpeg 是 video-assembler 的核心依赖，必须独立复制以保持工具独立性。

执行命令：
```
xcopy /E /I /Y D:\ai-workspace\runtime\ffmpeg D:\QwenPaw\WorkSpace\dramacore\runtime\ffmpeg
```

复制内容：ffmpeg.exe, ffplay.exe, ffprobe.exe 及文档

验证：ffmpeg -version 输出 ffmpeg version 2026-04-16-git-5abc240a27-essentials_build

结果：ffmpeg 复制成功

---

### 阶段三：复制项目文件

#### 3.1 复制 8 个 Skill

目的：Skill 是工作单元的抽象，定义了如何执行特定任务。

执行命令：
```
xcopy /E /I /Y D:\ai-workspace\projects\ai-dramacore\skills D:\QwenPaw\WorkSpace\dramacore\skills
```

复制的 Skill：creative-hub, shot-planning, image-generation, dialogue-prep, libtv-adapter, wan27-adapter, video-assembler, account-manager

#### 3.2 复制工具脚本

目的：data-bus.py 是数据总线的核心实现，负责路径发现和依赖校验。

执行命令：
```
xcopy /E /I /Y D:\ai-workspace\projects\ai-dramacore\scripts D:\QwenPaw\WorkSpace\dramacore\scripts
```

复制的脚本：data-bus.py, asset-manager.py, encrypt-key.py, json-utils.py, smoke_test.py

#### 3.3 复制配置文件

执行命令：
```
xcopy /E /I /Y D:\ai-workspace\projects\ai-dramacore\config D:\QwenPaw\WorkSpace\dramacore\config
```

复制内容：accounts.json（平台账号配置）

#### 3.4 复制数据目录

目的：保留示例项目和知识资产，作为新项目的起点。

执行命令：
```
xcopy /E /I /Y D:\ai-workspace\projects\ai-dramacore\data D:\QwenPaw\WorkSpace\dramacore\data
```

复制的项目数据：lu-bu-hulao-guan, mock-historical-001 及知识资产
---

### 阶段四：配置 Agent

#### 4.1 创建 agent.json

目的：定义 Supervisor Agent 的配置，供 QwenPaw 加载。

文件路径：D:\QwenPaw\WorkSpace\dramacore\agent.json

内容：
```json
{
  "id": "dramacore-supervisor",
  "name": "AI 短剧工厂总调度",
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

设计依据：Supervisor 只做协调，不直接执行 Skill，所以所有 Skill 设置为 enabled: false

#### 4.2 创建 MEMORY.md

目的：记录运行时状态，供 Supervisor 持久化记忆。

文件路径：D:\QwenPaw\WorkSpace\dramacore\MEMORY.md

内容：包含项目状态、流水线配置、数据总线路径、Team Agent 列表

---

### 阶段五：QwenPaw 注册

#### 5.1 config.json 添加 profile

目的：将 dramacore-supervisor 注册到 QwenPaw。

文件路径：C:\Users\nphen\.qwenpaw\config.json

添加内容：
```json
"dramacore-supervisor": {
  "id": "dramacore-supervisor",
  "workspace_dir": "D:\\QwenPaw\\WorkSpace\\dramacore",
  "enabled": true
}
```

---

### 阶段六：验证测试

#### 6.1 目录结构验证
验证 9 个子目录创建成功，8 个 Skill 全部复制

#### 6.2 data-bus.py 测试
```
python D:\QwenPaw\WorkSpace\dramacore\scripts\data-bus.py list lu-bu-hulao-guan
```
结果：21 个实体，4 个已存在

#### 6.3 ffmpeg 验证
版本：2026-04-16-git-5abc240a27-essentials_build

---

## 四、迁移检查清单

| 检查项 | 状态 |
|--------|------|
| 工作区根目录存在 | 完成 |
| data/projects/ 目录存在 | 完成 |
| data/knowledge/ 目录存在 | 完成 |
| assets/ 目录存在 | 完成 |
| runtime/ffmpeg/ 目录存在 | 完成 |
| skills/ 目录存在 | 完成 |
| scripts/ 目录存在 | 完成 |
| config/ 目录存在 | 完成 |
| memory/ 目录存在 | 完成 |
| 8 个 Skill 全部复制 | 完成 |
| ffmpeg 可执行 | 完成 |
| data-bus.py 可运行 | 完成 |
| agent.json 存在且格式正确 | 完成 |
| MEMORY.md 存在 | 完成 |
| QwenPaw config.json 已注册 | 完成 |
| 环境变量已配置 | 待手动 |

---

## 五、待手动完成

环境变量配置（系统环境变量或 QwenPaw 启动脚本）：

| 变量名 | 值 |
|--------|-----|
| DRAMACORE_PROJECT_ROOT | D:\QwenPaw\WorkSpace\dramacore |
| DRAMACORE_FFMPEG_PATH | D:\QwenPaw\WorkSpace\dramacore\runtime\ffmpeg\ffmpeg-2026-04-16-git-5abc240a27-essentials_build\bin |
| DRAMACORE_DATA_ROOT | D:\QwenPaw\WorkSpace\dramacore\data |
