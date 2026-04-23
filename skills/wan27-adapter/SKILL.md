---
name: wan27-adapter
description: 当用户需要将 AI-DramaCore 的创作产出（分镜、参考图、台词）提交到 Wan 2.7 平台生成视频时触发。负责选择最优提供商、组装 REST API 参数、处理同步/异步调用模式、下载结果。与 libtv-adapter 互斥，根据平台选择执行其一。支持 t2v、i2v、r2v、videoedit 四种生成模式。
---

# wan27-adapter

## 何时使用

- "用 Wan 2.7 生成这个分镜的视频"
- "提交到 Seedance"
- "用 Wan 平台出片"
- 检测到需要 Wan 2.7 平台生成视频，且 `shot-plans.json`、`image-assets.md`、`dialogue-segments.md` 状态为 ready/approved

## 快速判断

- 适用于：需要将 ShotPlan + ImageAsset + DialogueSegment 提交到 Wan 2.7 生成视频
- 适用于：需要使用首帧/末帧控制、角色绑定、指令编辑等高级功能
- 不适用于：目标平台是 LibTV（应使用 libtv-adapter）
- 不适用于：输入素材未就绪（应先完成 image-generation 和 dialogue-prep）
- 关键约束：参考图片格式和尺寸必须符合提供商要求

## 创建流程

### 第 1 步：确认输入完整

1. 读取 `data/projects/<project-id>/shot-plans.json`（已确认的分镜）
2. 读取 `data/projects/<project-id>/image-assets.md`（参考图片）
3. 读取 `data/projects/<project-id>/dialogue-segments.md`（镜头级台词）
4. 读取 `config/accounts.json` 中 platform=wan27 的账号配置（通过 account-manager 解密）
5. 确认所有输入文件状态为 ready 或 approved

### 第 2 步：选择最优提供商

根据账号配置和平台规则选择提供商（优先级）：

| 提供商 | 调用模式 | 特点 | 适用场景 |
|--------|---------|------|---------|
| Segmind | 同步返回 | 响应快，$0.625-$0.938/次 | 单镜头快速生成 |
| fal.ai | 异步轮询 | 稳定性高，支持复杂任务 | 多镜头批量生成 |
| Together AI | 同步返回 | API 标准，文档完善 | 开发者集成 |
| OpenRouter | 异步轮询 | 多模型路由 | 备用/负载均衡 |
| DashScope | 同步/异步 | 阿里云官方，中文优化 | 国内部署 |

选择逻辑：
1. 检查各提供商账号额度是否充足
2. 按优先级选择第一个额度充足的提供商
3. 额度耗尽时自动切换到次优先级账号，并向管理员发送预警

### 第 3 步：选择生成模式

根据 ShotPlan 和 ImageAsset 选择生成模式：

| 模式 | 触发条件 | 所需参数 |
|------|---------|---------|
| t2v（文生视频） | 无参考图 | prompt, negative_prompt, resolution, duration, ratio, seed |
| i2v（图生视频） | 有参考图作为首帧 | + image（首帧 URL）, last_frame（末帧 URL，可选） |
| r2v（参考视频） | 需要角色/场景绑定 | + reference_images[], reference_videos[] |
| videoedit（指令编辑） | 需要编辑已有视频 | + source_videos[], edit_instruction |

### 第 4 步：组装 API 参数

1. **prompt**：从 ShotPlan 和 WorldSetting 组装
   ```
   [主体描述], [场景描述], [镜头运动], [情感基调], [风格标签]
   ```
2. **negative_prompt**：`"blur, distortion, artifacts, watermark, text"`
3. **resolution**：`"720P"` 或 `"1080P"`（默认 720P，最终交付用 1080P）
4. **duration**：ShotPlan.estimated_duration_seconds（2-15 秒）
5. **ratio**：根据 ShotPlan.orientation 映射（`9:16` 竖屏短剧）
6. **seed**：固定 seed 确保可复现（可选）
7. **audio_url**：DialogueSegment 对应的音频文件 URL（用于音视频同步）
8. 自动查询外部导入的提示词库和 Wan 2.7 平台规则文档，确保参数符合最新 API 文档

### 第 5 步：调用 API

**同步模式（Segmind / Together AI / DashScope）：**
1. POST 请求，直接返回视频 URL
2. 创建 MediaGenerationJob，status = completed

**异步模式（fal.ai / OpenRouter）：**
1. POST 请求，返回 job_id
2. 创建 MediaGenerationJob，status = processing
3. 轮询状态（每 8 秒查询一次）
4. 完成后获取视频 URL

### 第 6 步：下载结果

1. 视频 URL 返回后，24 小时内自动下载并本地备份
2. 保存到 `assets/<project-id>/raw/videos/shot_<序号>_<platform>_<mode>_<job-id>.mp4`
   - 若项目资产目录未初始化，先执行 `scripts/asset-manager.py init <project-id>`
3. 调用 `scripts/asset-manager.py register` 登记资产到 `assets/<project-id>/meta.json`：
   - `platform`: wan27, `provider`: dashscope|segmind|fal|...
   - `type`: video|image, `mode`: t2v|i2v|r2v|videoedit|t2i
   - `job_id`, `shot_id`, `remote_url`, `source_images`
4. 更新 MediaGenerationJob：
   - `status`: completed
   - `local_path`: 本地文件路径（相对项目资产目录）
   - `remote_url`: 结果 URL

## 输出文件

- `assets/<project-id>/raw/videos/shot_<序号>_wan27_<mode>_<job-id>.mp4`
- `assets/<project-id>/raw/images/keyframe_<序号>_wan27_t2i_<job-id>.png`（文生图产物）
- `assets/<project-id>/meta.json`（资产清单）
- `data/projects/<project-id>/media-generation-jobs.json`

## 错误码

| 错误码 | 含义 | 触发场景 | 处理建议 |
|--------|------|---------|---------|
| WA001 | 素材未就绪 | shot-plans/image-assets/dialogue-segments 不存在或状态不符 | 提示先完成前置 skill |
| WA002 | Wan 2.7 账号缺失 | accounts.json 中无 wan27 配置 | 提示配置 Wan 2.7 账号 |
| WA003 | 提供商额度耗尽 | 所有提供商额度不足 | 向管理员发送预警，等待充值 |
| WA004 | 参考图格式不符 | 图片尺寸/格式不符合提供商要求 | 调整图片尺寸后重试 |
| WA005 | 生成超时 | 异步轮询超时 | 检查 job 状态，或重试 |
| WA006 | 下载失败 | 结果 URL 无法访问或过期 | 在 24 小时内尽快下载 |

## 交付要求

完成 Wan 2.7 平台适配后，至少汇报：

- 选择了哪个提供商
- 使用了哪种生成模式（t2v/i2v/r2v/videoedit）
- 提交了多少个 ShotPlan
- 生成状态（completed / processing / failed）
- 视频本地路径和远程 URL
- 下一步：进入 video-assembler（字幕烧录）

## 渐进披露指引

详细资料请按需读取：
- **Wan 2.7 API 参考**：`references/wan-api-reference.md`（五渠道参数对照表）
- **参数组装规则**：`references/param-assembly-rules.md`
- **四种模式参数模板**：`templates/wan-params-template.md`
- **评估样例**：`evals/evals.json`
