---
name: libtv-adapter
description: 当用户需要将 AI-DramaCore 的创作产出（分镜、参考图、台词）提交到 LibTV 平台生成视频时触发。负责组装自然语言消息、上传参考图到 LibTV OSS、轮询生成进度、下载结果。与 wan27-adapter 互斥，根据平台选择执行其一。
---

# libtv-adapter

## 何时使用

- "用 LibTV 生成这个分镜的视频"
- "提交到 LibTV"
- "用 liblib 平台出片"
- 检测到需要 LibTV 平台生成视频，且 `shot-plans.json`、`image-assets.md`、`dialogue-segments.md` 状态为 ready/approved

## 快速判断

- 适用于：需要将 ShotPlan + ImageAsset + DialogueSegment 提交到 LibTV 生成视频
- 适用于：需要上传参考图到 LibTV OSS 并嵌入消息
- 不适用于：目标平台是 Wan 2.7（应使用 wan27-adapter）
- 不适用于：输入素材未就绪（应先完成 image-generation 和 dialogue-prep）
- 关键约束：**传话不创作** — 将上游 skill 的产出原样传达，不自行扩写或润色 prompt

## 创建流程

### 第 1 步：确认输入完整

1. 读取 `data/projects/<project-id>/shot-plans.json`（已确认的分镜）
2. 读取 `data/projects/<project-id>/image-assets.md`（参考图片）
3. 读取 `data/projects/<project-id>/dialogue-segments.md`（镜头级台词）
4. 读取 `config/accounts.json` 中 platform=libtv 的账号配置（通过 account-manager 解密）
5. 确认所有输入文件状态为 ready 或 approved

### 第 2 步：组装自然语言消息

1. 从 GenerationPrompt（或直接从 ShotPlan + ImageAsset + DialogueSegment）提取信息：
   - **角色描述**：CharacterProfile 的 basic_info.appearance
   - **场景描述**：WorldSetting.era + scene_rules + ShotPlan.location
   - **镜头类型与运动**：ShotPlan.shot_size + camera_movement + action_description
   - **情感基调**：ShotPlan.emotional_tone
   - **台词文本**：DialogueSegment.lines（用于原生音视频同步）
2. 按 LibTV agent-im 后端的语义要求组装为自然语言消息：
   ```
   生成一个视频：
   场景：[场景描述]
   镜头：[镜头类型]，[运动方式]
   角色：[角色描述]
   情感：[情感基调]
   台词：[台词文本]
   参考图：[OSS URL]
   ```
3. 自动查询外部导入的提示词库和 LibTV 平台规则文档，确保消息符合平台最新要求

### 第 3 步：上传参考图

1. 对 ImageAsset.local_path 中的每张参考图：
   - 调用 `upload_file.py` 上传（**新版本自动压缩大图并重试**）
   ```bash
   # 自动压缩到 500KB 以内，失败重试 3 次
   python upload_file.py image.png --max-size 500 --retries 3
   ```
   - 将返回的 OSS URL 嵌入到自然语言消息中
2. 上传限制：
   - 仅支持图片（image/*）和视频（video/*）
   - 文件大小 ≤ 200MB
   - **新功能**：大图自动压缩（默认 >500KB），上传失败自动重试

### 第 4 步：创建会话并发送消息

1. 使用 account-manager 提供的 LibTV accessKey 鉴权
2. 调用 `create_session.py` 创建新会话并发送组装好的消息
3. **推荐参数**：
   ```bash
   python create_session.py "消息内容" \
       --new-session \
       --duration 10 \          # 视频时长（秒），默认5秒
       --voice male \           # 配音音色：male/female/neutral
       --ref-image "OSS_URL"   # 参考图 URL，自动使用 singleImage2video 模式
   ```
4. 记录返回的 `sessionId` 和 `projectUuid`
5. 创建 MediaGenerationJob 记录：
   - `platform`: libtv
   - `session_id`: sessionId
   - `project_id`: projectUuid
   - `status`: submitted

### 第 5 步：轮询生成进度

1. **新方式**：使用 `--watch` 自动监控直到完成
   ```bash
   python query_session.py SESSION_ID --watch --poll-interval 10 --max-wait 600
   ```
2. **传统方式**：每 8 秒调用 `query_session.py SESSION_ID --after-seq N` 增量拉取消息
3. 完成判断：messages 中出现 assistant 消息且包含结果 URL
4. 超时策略：连续轮询 3 分钟仍无结果，停止轮询并告知用户
5. 错误重试：单次查询失败可重试 1 次，连续 3 次失败则停止

### 第 6 步：下载结果

1. 任务完成后，调用 `download_results.py` 下载视频到项目资产目录
   ```bash
   # 优先使用 --project-id 指定项目名
   python download_results.py SESSION_ID --project-id <project-id> --shot-id <shot-id>
   
   # 或使用 --auto-project 从 session 推断
   python download_results.py SESSION_ID --auto-project
   ```
   - 若项目资产目录未初始化，先执行 `scripts/asset-manager.py init <project-id>`
   - **默认输出目录**：`assets/<project-id>/raw/videos/`
   - **优先使用 project-id 而非 project_uuid**（修复路径错误）
2. 调用 `scripts/asset-manager.py register` 登记资产到 `assets/<project-id>/meta.json`
3. **视频音频合并**（singleImage2video 模式可能音频分离）：
   ```bash
   # 如果需要单独添加配音
   python merge_audio_video.py video.mp4 audio.mp3 output.mp4 --duration 10
   ```
4. 更新 MediaGenerationJob：
   - `status`: completed
   - `local_path`: 本地文件路径（相对项目资产目录）
   - `remote_url`: 结果 URL
   - `project_url`: 项目画布链接

## 输出文件

- `assets/<project-id>/raw/videos/shot_<序号>_libtv_gen_<session-id-前8位>.mp4`
- `assets/<project-id>/meta.json`（资产清单）
- `data/projects/<project-id>/media-generation-jobs.json`

## 错误码

| 错误码 | 含义 | 触发场景 | 处理建议 |
|--------|------|---------|---------|
| LA001 | 素材未就绪 | shot-plans/image-assets/dialogue-segments 不存在或状态不符 | 提示先完成前置 skill |
| LA002 | LibTV 账号缺失 | accounts.json 中无 libtv 配置 | 提示配置 LibTV 账号 |
| LA003 | 上传失败 | OSS 上传返回非 200 | 自动重试，或检查文件格式/大小 |
| LA004 | 生成超时 | 轮询 3 分钟无结果 | 告知用户通过 projectUrl 查看 |
| LA005 | 下载失败 | 结果 URL 无法访问 | 检查 URL 是否过期，重试 |
| LA006 | 视频音频分离 | singleImage2video 模式无音频 | 使用 merge_audio_video.py 合并 |

## 改进记录

### v2.0 (2026-04-21)
- **upload_file.py**: 大图自动压缩 + 上传失败自动重试
- **create_session.py**: 新增 `--duration`, `--voice`, `--ref-image`, `--new-session` 参数
- **query_session.py**: 新增 `--watch` 监控模式 + 状态检测函数
- **download_results.py**: 优先使用 `--project-id` 而非 project_uuid
- **merge_audio_video.py**: 新增脚本，用于视频音频合并

## 交付要求

完成 LibTV 平台适配后，至少汇报：

- 提交了多少个 ShotPlan 到 LibTV
- 上传了多少张参考图
- sessionId 和 projectUuid
- 生成状态（completed / timeout / failed）
- 视频本地路径和远程 URL
- 项目画布链接（projectUrl）
- 下一步：进入 video-assembler（字幕烧录）

## 渐进披露指引

详细资料请按需读取：
- **LibTV API 参考**：`references/libtv-api-reference.md`
- **消息组装规则**：`references/message-assembly-rules.md`
- **自然语言消息模板**：`templates/libtv-message-template.md`
- **评估样例**：`evals/evals.json`
- **核心脚本来源**：复用 `H:\libtv-skills-main\skills\libtv-skill\scripts\` 中的 create_session.py、query_session.py、upload_file.py、download_results.py
