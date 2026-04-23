---
name: shot-planning
description: 当用户需要将已确认的文字剧本拆解为分镜任务，或需要规划镜头类型、景别、角色位置和视觉节奏时触发。负责从 SceneScript 和 EpisodeOutline 生成 ShotPlan[]，包含镜头编号、类型、景别、动作描述、情感基调、预估时长和跨集连续性标记。不处理图片生成、视频生成或字幕制作。
---

# shot-planning

## 何时使用

- "根据剧本生成分镜"
- "把这场戏拆成镜头"
- "规划一下镜头怎么拍"
- "设计分镜方案"
- 检测到 `scenes.md` 状态为 approved 且需要生成分镜

## 快速判断

- 适用于：已确认的文字剧本需要拆解为分镜任务
- 适用于：需要规划镜头类型、景别、运动方式和视觉节奏
- 不适用于：剧本尚未确认（应先完成 creative-hub 链路）
- 不适用于：需要生成参考图片（交给 image-generation-skill）
- 不适用于：需要调用 AIGC 平台生成视频（交给 platform-adapter）
- 关键约束：单镜头时长 <= 15 秒，跨集视觉一致性必须标记

## 创建流程

### 第 1 步：确认输入完整

1. 读取 `data/projects/<project-id>/scenes.md`（已确认的剧本）
2. 读取 `data/projects/<project-id>/episodes.md`（已确认的分集大纲）
3. 读取 `data/projects/<project-id>/characters.md`（角色档案，用于角色位置规划）
4. 确认所有输入文件状态为 approved
5. 若文件顶部 `status` 与文末 `状态` 或 `pipeline-config.json` 中的节点状态不一致，以顶部 `status` 为准；如文末和 pipeline 均已 approved，应先同步顶部状态，再继续执行。

### 执行要求

- 当用户已经确认进入 Shot-Planning，或用户回复 `approved` 后，不要再次请求确认。
- 输入完整且状态为 approved 时，必须直接调用 `write_file` 创建或覆盖 `data/projects/<project-id>/shot-plans.json`。
- `shot-plans.json` 必须是合法 JSON，不要写 Markdown。建议结构：
  ```json
  {
    "project_id": "<project-id>",
    "status": "draft",
    "version": 1,
    "shots": [
      {
        "shot_number": "1-1-1",
        "scene_number": "S01",
        "shot_type": "运动镜头",
        "shot_size": "远景",
        "camera_movement": "推",
        "character_positions": [],
        "action_description": "",
        "emotional_tone": "",
        "dialogue_snippet": "",
        "estimated_duration_seconds": 5,
        "continuity_notes": []
      }
    ]
  }
  ```
- 如果无法调用工具，必须输出可见文字说明原因，不要只输出 thinking/reasoning。

### 第 2 步：按场次拆解分镜

对每个 SceneScript 执行分镜拆解：

1. **分析剧本内容**：识别 action、dialogue、direction、transition 元素
2. **确定镜头数量**：根据内容复杂度和时长约束，将一场戏拆分为 1~N 个镜头
3. **分配镜头参数**：
   - `shot_number`: 格式 "集号-场次号-镜头号"（如 "1-1-1"）
   - `shot_type`: 静态镜头 / 运动镜头 / 跟拍 / 航拍 / 手持 / 其他
   - `shot_size`: 远景 / 全景 / 中景 / 近景 / 特写 / 大特写
   - `camera_movement`: 固定 / 推 / 拉 / 摇 / 移 / 升降 / 环绕 / 手持晃动
   - `character_positions`: 每个角色的位置、动作、朝向
   - `action_description`: 镜头内发生的动作描述
   - `emotional_tone`: 情感基调
   - `dialogue_snippet`: 参考台词片段（如有）
   - `estimated_duration_seconds`: 预估时长（单镜头 <= 15 秒）
4. **标记连续性**：
   - 同一场景内镜头间保持角色服装、位置、道具连续性
   - 跨集镜头标记 `continuity_notes`（如"服装需与前一集一致"）

### 第 3 步：平台适配检查

1. 读取 `data/projects/<project-id>/pipeline-config.json` 的 `generation_platform`
2. 根据目标平台调整分镜参数：
   - **LibTV**：单镜头时长建议 8~15 秒；复杂运动镜头需拆分为多个静态镜头
   - **Wan 2.7**：支持更长镜头（≤ 15 秒）；i2v 模式需确保参考图尺寸符合提供商要求
3. 若 `generation_platform == "mixed"`：
   - 根据镜头复杂度自动推荐平台（运动镜头/特效镜头 → Wan 2.7；静态对话镜头 → LibTV）
   - 将推荐结果写入 `pipeline-config.json` 的 `platform_assignments`
   - 用户可在分镜确认时调整平台分配

### 第 4 步：衔接逻辑检查

1. **景别衔接规律**：避免连续两个镜头景别相同（如全景接全景）
2. **运动向量一致性**：相邻镜头的 camera_movement 方向应逻辑连贯
3. **时长校验**：单镜头 <= 15 秒，单场总时长与 SceneScript.estimated_duration_seconds 匹配
4. **角色位置校验**：同一角色在相邻镜头中的位置变化应合理

### 第 5 步：知识资产采集

确认后的 ShotPlan 自动采集到 `data/knowledge/internal/shots/<剧名>_分镜规则.md`

### 第 5 步：质量检查

- [ ] 分镜覆盖率 = 100%（每个 SceneScript 至少对应一个 ShotPlan）
- [ ] 单镜头时长 <= 15 秒
- [ ] 跨集 continuity_notes 正确标记
- [ ] 相邻镜头景别有变化
- [ ] 运动向量逻辑连贯

## 输出文件

- `data/projects/<project-id>/shot-plans.json`
- `data/projects/<project-id>/pipeline-config.json`（更新 platform_assignments）

## 错误码

| 错误码 | 含义 | 触发场景 | 处理建议 |
|--------|------|---------|---------|
| SP001 | 输入剧本缺失 | scenes.md 不存在或状态非 approved | 提示先完成 creative-hub 剧本生成 |
| SP002 | 单镜头超时 | 某镜头预估时长 > 15 秒 | 拆分为多个连续镜头 |
| SP003 | 景别衔接冲突 | 相邻镜头景别相同且无特殊意图 | 调整其中一个镜头的景别 |
| SP004 | 角色位置矛盾 | 同一角色在相邻镜头中位置变化不合理 | 检查 continuity_notes 和 character_positions |
| SP005 | 跨集连续性遗漏 | 多集内容未标记视觉一致性要求 | 补充 continuity_notes |
| SP006 | 平台适配冲突 | 分镜参数不符合目标平台限制 | 根据 pipeline-config 中的 generation_platform 调整镜头参数 |

## 交付要求

完成分镜拆解后，至少汇报：

- 拆解了多少个 SceneScript
- 生成了多少个 ShotPlan
- 单镜头最大时长
- 跨集连续性标记数量
- **平台分配方案**（若 generation_platform=mixed，汇报每个 shot 的推荐平台）
- 是否有 SP001~SP006 级别的问题及处理结果
- 下一步：可进入 image-generation 和 dialogue-prep（并行）

## 渐进披露指引

详细资料请按需读取：
- **镜头类型参考**：`references/shot-types.md`
- **视觉节奏指南**：`references/visual-rhythm-guide.md`
- **标准模板**：`templates/shot-plan.md`
- **评估样例**：`evals/evals.json`
