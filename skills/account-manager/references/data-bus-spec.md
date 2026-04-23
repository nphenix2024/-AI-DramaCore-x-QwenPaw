# AI-DramaCore 数据总线规范

> 版本: v1.0.0 | 日期: 2026-04-19
>
> 核心原则：**所有 Skill 的产出物通过统一数据总线管理，下游 Skill 在默认位置自动发现上游产物，无需用户指定路径。**

---

## 1. 为什么需要数据总线

当前问题：
- 各 SKILL.md 中硬编码了不同的文件路径（`.json` vs `.md`）
- 下游 Skill 需要用户手动告知上游产物位置
- 跨平台场景下（Wan 关键帧 → LibTV 视频），产物查找困难

解决方案：
- 每个**实体类型**绑定一个**默认路径**
- 所有 Skill 通过 `scripts/data-bus.py` 读写产物
- 下游 Skill 执行时自动检查上游产物是否存在且状态合规

---

## 2. 实体类型与默认路径映射

### 2.1 创作链路实体（Markdown，YAML frontmatter）

| 实体类型 | 默认路径 | 产出者 | 消费者 | 状态字段 |
|---------|---------|--------|--------|---------|
| `creative_task` | `data/projects/<pid>/creative-task.md` | creative-hub | shot-planning, dialogue-prep | `status` |
| `topic_options` | `data/projects/<pid>/topic-options.md` | creative-hub | （用户选择） | `status` |
| `characters` | `data/projects/<pid>/characters.md` | creative-hub | shot-planning, image-generation | `status` |
| `world_settings` | `data/projects/<pid>/world-settings.md` | creative-hub | shot-planning, image-generation | `status` |
| `episodes` | `data/projects/<pid>/episodes.md` | creative-hub | shot-planning | `status` |
| `scenes` | `data/projects/<pid>/scenes.md` | creative-hub | shot-planning, dialogue-prep | `status` |
| `consistency_reports` | `data/projects/<pid>/consistency-reports.md` | creative-hub | creative-hub | `status` |
| `review_history` | `data/projects/<pid>/review-history.md` | creative-hub | creative-hub | `status` |

### 2.2 机器处理实体（JSON 或 Markdown）

| 实体类型 | 默认路径 | 格式 | 产出者 | 消费者 |
|---------|---------|------|--------|--------|
| `shot_plans` | `data/projects/<pid>/shot-plans.json` | JSON | shot-planning | image-generation, dialogue-prep, libtv-adapter, wan27-adapter |
| `image_assets` | `data/projects/<pid>/image-assets.md` | Markdown | image-generation | libtv-adapter, wan27-adapter |
| `dialogue_segments` | `data/projects/<pid>/dialogue-segments.md` | Markdown | dialogue-prep | libtv-adapter, wan27-adapter, video-assembler |
| `media_generation_jobs` | `data/projects/<pid>/media-generation-jobs.json` | JSON | libtv-adapter, wan27-adapter | account-manager, video-assembler |
| `project_links` | `data/projects/<pid>/project-links.json` | JSON | account-manager | （溯源查询） |
| `project_meta` | `data/projects/<pid>/meta.json` | JSON | （项目初始化） | 所有 Skill |
| `pipeline_config` | `data/projects/<pid>/pipeline-config.json` | JSON | shot-planning | libtv-adapter, wan27-adapter |

### 2.3 二进制资产（文件系统）

| 实体类型 | 默认路径 | 产出者 | 消费者 |
|---------|---------|--------|--------|
| `source_images` | `assets/<pid>/source/images/` | image-generation | libtv-adapter, wan27-adapter |
| `raw_images` | `assets/<pid>/raw/images/` | wan27-adapter（文生图） | libtv-adapter（首帧） |
| `raw_videos` | `assets/<pid>/raw/videos/` | libtv-adapter, wan27-adapter | video-assembler |
| `assembled_videos` | `assets/<pid>/assembled/videos/` | video-assembler | 交付/发布 |
| `subtitles` | `assets/<pid>/subtitles/` | dialogue-prep | video-assembler |
| `asset_manifest` | `assets/<pid>/meta.json` | asset-manager | 所有 Skill |

---

## 3. 数据总线脚本

统一入口：`scripts/data-bus.py`

### 3.1 命令速查

```bash
# 获取某个实体类型的默认路径（不读取内容）
python data-bus.py path <project-id> <entity-type>

# 读取某个实体类型的内容
cat $(python data-bus.py path my-drama creative_task)

# 列出项目下所有存在的产出物
python data-bus.py list <project-id>

# 检查某个产物是否存在且状态合规
python data-bus.py check <project-id> <entity-type> [--require-status approved|ready]

# 批量检查上游依赖是否就绪
python data-bus.py check-deps <project-id> <skill-name>
```

### 3.2 Skill 使用范式

**下游 Skill 执行前的标准流程：**

```python
# 第 1 步：检查上游产物是否存在
python data-bus.py check my-drama scenes --require-status approved
# 返回: {"exists": true, "path": "...", "status": "approved"}

# 第 2 步：获取路径并读取
path = $(python data-bus.py path my-drama scenes)
content = read_file(path)

# 第 3 步：处理完成后写入产物
output_path = $(python data-bus.py path my-drama shot_plans)
write_file(output_path, shot_plans_json)
```

---

## 4. 依赖矩阵

### 4.1 Skill 输入依赖（默认自动发现）

| Skill | 必需输入实体 | 可选输入实体 |
|-------|------------|------------|
| creative-hub | （用户自然语言需求） | `project_meta` |
| shot-planning | `scenes`, `episodes`, `characters` | `creative_task` |
| image-generation | `shot_plans`, `characters`, `world_settings` | `creative_task` |
| dialogue-prep | `scenes`, `shot_plans` | `config.yaml` |
| libtv-adapter | `shot_plans`, `image_assets`, `dialogue_segments`, `accounts` | `source_images` |
| wan27-adapter | `shot_plans`, `image_assets`, `dialogue_segments`, `accounts` | `source_images` |
| video-assembler | `raw_videos`, `subtitles` | `config.yaml` |
| account-manager | `accounts` | `media_generation_jobs`, `pipeline_config` |

### 4.2 数据流图

```
用户需求 → creative-hub
  → creative-task.md
  → topic-options.md
  → characters.md
  → world-settings.md
  → episodes.md
  → scenes.md
  → consistency-reports.md
  → review-history.md

scenes.md + episodes.md + characters.md → shot-planning
  → shot-plans.json

shot-plans.json + characters.md + world-settings.md → image-generation
  → source/images/ (*.png)
  → image-assets.md

scenes.md + shot-plans.json → dialogue-prep
  → dialogue-segments.md
  → subtitles/ (*.srt)

shot-plans.json + image-assets.md + dialogue-segments.md → libtv-adapter / wan27-adapter
  → raw/videos/ (*.mp4)
  → raw/images/ (*.png, wan27 文生图)
  → media-generation-jobs.json

raw/videos/ + subtitles/ → video-assembler
  → assembled/videos/ (*.mp4)
```

---

## 5. 状态流转检查规则

下游 Skill 启动前，data-bus 自动检查上游产物的 `status`：

| 下游 Skill | 上游产物 | 要求状态 |
|-----------|---------|---------|
| shot-planning | `scenes` | `approved` |
| image-generation | `shot_plans` | `approved` |
| dialogue-prep | `scenes`, `shot_plans` | `approved` |
| libtv-adapter | `shot_plans`, `image_assets`, `dialogue_segments` | `ready` 或 `approved` |
| wan27-adapter | `shot_plans`, `image_assets`, `dialogue_segments` | `ready` 或 `approved` |
| video-assembler | `raw_videos`, `subtitles` | `completed` / `ready` |

---

## 6. 版本历史

| 版本 | 日期 | 变更 |
|------|------|------|
| 1.0.0 | 2026-04-19 | 初始规范：统一实体类型→路径映射、数据总线脚本接口、依赖矩阵、状态检查规则 |
