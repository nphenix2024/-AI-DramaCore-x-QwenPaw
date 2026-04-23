# AI-DramaCore 项目级资产落档规范

> 版本: v1.0.0 | 日期: 2026-04-19
>
> 核心原则：**资产落档以项目为组织维度，与平台无关**。无论使用 Wan 2.7 还是 LibTV，所有产物汇聚到同一项目目录，通过元数据记录来源平台。

---

## 1. 目录结构

```
assets/
└── <project-id>/                  # 项目根目录（project-id 取自 CreativeTask.task_id）
    ├── meta.json                  # 资产清单（Asset Manifest）
    ├── source/                    # 创作链路原始产出
    │   ├── images/                # 参考图、首帧图、关键帧（文生图产物）
    │   └── audio/                 # 配音、BGM（未来扩展）
    ├── raw/                       # 各平台生成的原始片段（未组装）
    │   ├── images/                # 平台生成的图片（如 Wan 文生图用于 LibTV 首帧）
    │   └── videos/                # 平台生成的原始视频片段
    ├── assembled/                 # 组装后的成品
    │   └── videos/                # 字幕烧录后的最终视频
    └── subtitles/                 # 字幕文件（SRT/ASS）
```

### 目录职责说明

| 目录 | 用途 | 写入方 | 读取方 |
|------|------|--------|--------|
| `source/images/` | 创作链路生成的参考图、关键帧 | image-generation, shot-planning | libtv-adapter, wan27-adapter |
| `source/audio/` | 配音、背景音乐 | dialogue-prep（未来） | video-assembler |
| `raw/images/` | 平台生成的原始图片（如 Wan 文生图） | wan27-adapter（文生图模式） | libtv-adapter（作为首帧） |
| `raw/videos/` | 各平台生成的原始视频片段 | libtv-adapter, wan27-adapter | video-assembler |
| `assembled/videos/` | 字幕烧录后的最终成片 | video-assembler | 交付/发布 |
| `subtitles/` | 字幕文件 | dialogue-prep | video-assembler |

---

## 2. 文件命名规范

### 2.1 通用命名规则

```
<类别前缀>_<序号>_<平台>_<模式>_<job_id>.<ext>
```

- **类别前缀**：`shot`（镜头）、`keyframe`（关键帧）、`final`（成片）、`subtitle`（字幕）
- **序号**：3 位零填充数字，如 `001`，对应 ShotPlan 中的顺序
- **平台**：`wan27` / `libtv` / `mixed`（跨平台组装后的成品）
- **模式**（视频）：`t2v` / `i2v` / `r2v` / `videoedit` / `gen`（LibTV 通用）
- **job_id**：MediaGenerationJob 的 job_id 或 session_id 缩写（前 8 位）

### 2.2 各类型文件命名示例

| 类型 | 命名示例 | 说明 |
|------|---------|------|
| Wan 文生图关键帧 | `keyframe_001_wan27_t2i_job123.png` | 用于后续 i2v 的首帧 |
| Wan 图生视频 | `shot_001_wan27_i2v_job123.mp4` | DashScope i2v 生成 |
| LibTV 视频生成 | `shot_002_libtv_gen_ses456.mp4` | LibTV agent-im 生成 |
| 字幕文件 | `subtitle_001.srt` | 与 shot 序号对齐 |
| 最终成片 | `final_ep01_mixed_assem789.mp4` | 跨平台素材组装 |

### 2.3 成片命名

```
final_ep<集号>_<project-id>.mp4
```

---

## 3. 资产清单 meta.json

### 3.1 Schema

```json
{
  "project_id": "proj-xxx",
  "version": "1.0.0",
  "created_at": "2026-04-19T16:14:24+08:00",
  "updated_at": "2026-04-19T16:14:24+08:00",
  "assets": [
    {
      "id": "asset-001",
      "path": "raw/videos/shot_001_wan27_i2v_job123.mp4",
      "platform": "wan27",
      "provider": "dashscope",
      "type": "video",
      "mode": "i2v",
      "job_id": "job123",
      "session_id": "",
      "source_images": ["raw/images/keyframe_001_wan27_t2i_job122.png"],
      "shot_id": "shot-001",
      "episode_id": "ep-01",
      "remote_url": "https://...",
      "created_at": "2026-04-19T16:14:24+08:00",
      "status": "completed",
      "checksum": "sha256:..."
    }
  ],
  "provenance_chain": {
    "creative_task_id": "task-xxx",
    "topic_option_id": "topic-xxx",
    "episode_outline_id": "ep-xxx"
  }
}
```

### 3.2 字段说明

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `project_id` | string | 是 | 项目唯一标识 |
| `version` | string | 是 | meta.json 格式版本 |
| `assets` | array | 是 | 资产列表 |
| `assets[].id` | string | 是 | 资产唯一 ID |
| `assets[].path` | string | 是 | 相对项目目录的路径 |
| `assets[].platform` | string | 是 | 来源平台：`wan27` / `libtv` |
| `assets[].provider` | string | 否 | 具体提供商：`dashscope` / `segmind` / `fal` 等 |
| `assets[].type` | string | 是 | `image` / `video` / `audio` / `subtitle` |
| `assets[].mode` | string | 否 | 生成模式：`t2v` / `i2v` / `r2v` / `videoedit` / `t2i` / `gen` |
| `assets[].job_id` | string | 否 | 平台 job_id 或 session_id |
| `assets[].source_images` | array | 否 | 上游图片资产 ID 列表 |
| `assets[].shot_id` | string | 否 | 关联的 ShotPlan ID |
| `assets[].remote_url` | string | 否 | 平台返回的远程 URL（用于溯源和重新下载） |
| `assets[].status` | string | 是 | `completed` / `processing` / `failed` |
| `provenance_chain` | object | 否 | 创作链路溯源锚点 |

---

## 4. 落档流程

### 4.1 项目初始化（首次使用）

```python
# 由 asset-manager.py 自动创建
asset-manager init <project-id>
```

创建完整目录树和空的 `meta.json`。

### 4.2 资产登记（各 adapter 调用）

```python
# 下载完成后登记
asset-manager register \
  --project-id <project-id> \
  --path "raw/videos/shot_001_wan27_i2v_job123.mp4" \
  --platform wan27 \
  --provider dashscope \
  --type video \
  --mode i2v \
  --job-id job123 \
  --shot-id shot-001 \
  --remote-url "https://..."
```

### 4.3 跨平台场景示例

**场景：用 Wan 2.7 文生图生成关键帧，再用 LibTV 生成视频**

1. **Wan 2.7 文生图**（image-generation 触发 wan27-adapter t2i 模式）：
   - 产物落档：`assets/<project-id>/raw/images/keyframe_001_wan27_t2i_jobA.png`
   - meta.json 登记：`platform=wan27`, `type=image`, `mode=t2i`

2. **LibTV 视频生成**（使用上述关键帧作为首帧）：
   - 读取：`assets/<project-id>/raw/images/keyframe_001_wan27_t2i_jobA.png`
   - 上传至 LibTV OSS，嵌入消息
   - 产物落档：`assets/<project-id>/raw/videos/shot_001_libtv_gen_jobB.mp4`
   - meta.json 登记：`platform=libtv`, `type=video`, `mode=gen`, `source_images=["...keyframe_001..."]`

3. **video-assembler 组装**：
   - 输入：`raw/videos/shot_001_libtv_gen_jobB.mp4` + `subtitles/subtitle_001.srt`
   - 输出：`assembled/videos/final_ep01_<project-id>.mp4`
   - meta.json 登记：`platform=mixed`, `type=video`

---

## 5. 脚本约定

### 5.1 统一入口

```
scripts/asset-manager.py
```

支持命令：`init`, `register`, `list`, `query`

### 5.2 Adapter 落档要求

每个 platform adapter 在下载结果后必须：

1. 调用 `asset-manager.py register` 登记资产
2. 将文件保存到规范路径
3. 更新 `data/projects/<project-id>/media-generation-jobs.json` 中的本地路径字段

### 5.3 环境变量

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `DRAMACORE_ASSETS_ROOT` | `./assets` | 资产根目录（绝对或相对项目根） |

---

## 6. 版本历史

| 版本 | 日期 | 变更 |
|------|------|------|
| 1.0.0 | 2026-04-19 | 初始规范：项目级目录结构、命名规则、meta.json Schema |
