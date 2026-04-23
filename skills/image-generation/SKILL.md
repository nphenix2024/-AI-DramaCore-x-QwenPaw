---
name: image-generation
description: 当用户需要为分镜任务生成参考图片、关键帧或角色视觉参考时触发。基于 ShotPlan 和角色/世界观约束生成参考图片，确保角色视觉一致性、构图与分镜描述匹配。输出供 platform-adapter 引用的 ImageAsset。
---

# image-generation

## 何时使用

- "为分镜生成参考图"
- "生成角色的关键帧"
- "根据分镜描述出图"
- "做角色的视觉参考"
- 检测到 `shot-plans.json` 状态为 approved 且需要生成参考图片

## 快速判断

- 适用于：需要为 ShotPlan 生成参考图片/关键帧
- 适用于：需要确保角色在不同镜头中的视觉一致性
- 不适用于：分镜尚未确认（应先完成 shot-planning）
- 不适用于：需要直接生成视频（交给 platform-adapter）
- 关键约束：同一角色在不同镜头中必须保持视觉一致性

## 创建流程

### 第 1 步：确认输入完整

1. 读取 `data/projects/<project-id>/shot-plans.json`（已确认的分镜）
2. 读取 `data/projects/<project-id>/characters.md`（角色档案）
3. 读取 `data/projects/<project-id>/world-settings.md`（世界观设定）
4. 确认所有输入文件状态为 approved

### 第 2 步：平台适配准备

1. 读取 `data/projects/<project-id>/pipeline-config.json` 的 `generation_platform`
2. 根据目标平台调整图片生成策略：
   - **LibTV**：参考图建议 720×1280（竖屏），角色占画面 60% 以上，背景简洁
   - **Wan 2.7 (DashScope)**：文生图使用 `wan2.7-image-pro`，推荐 `size=2K`，支持 `1K`/`2K`/`4K` 或指定宽高；i2v 首帧建议 720P 竖屏
   - **混合模式**：为每个 shot 按其分配的平台生成对应规格的参考图
3. 记录平台规格要求到 `image-assets.md` 的 `platform_compatibility` 字段

### 第 3 步：角色视觉一致性锁定

1. 从 CharacterProfile 中提取角色的外貌特征：
   - `basic_info.appearance`
   - `basic_info.distinguishing_features`
   - `reference_images`（如有历史参考图）
2. 为每个主要角色生成统一的视觉描述（英文，用于文生图提示词）：
   - 包含：年龄、性别、发型、服装、面部特征、体型
   - 确保同一角色的所有镜头使用完全相同的描述
3. 将角色视觉描述保存为 `assets/<project-id>/source/images/<project-id>_character_<char-id>_ref.png`（如通过 AI 生成）

### 第 4 步：按 ShotPlan 生成参考图片

对每个 ShotPlan 执行：

1. **组装图片生成提示词**：
   - **主体**：角色的统一视觉描述（如有角色出场）
   - **场景**：WorldSetting 的 era + scene_rules + 当前镜头 location
   - **构图**：ShotPlan.shot_size + character_positions
   - **风格**：WorldSetting 的 era 风格 + CreativeTask 的 visual_style
   - **情感**：ShotPlan.emotional_tone
   - **光线**：根据场景时间（白天/夜晚/黄昏）和情感基调推断
2. **生成图片**：
   - 使用文生图工具（根据平台选择）
   - 如有角色参考图，使用图生图模式保持一致性
3. **保存图片**：
   - `assets/<project-id>/source/images/<project-id>_<shot-id>_v<version>.png`
   - 同时记录到 `image-assets.md`

### 第 4 步：质量检查

- [ ] 同一角色在不同镜头中的外貌、服装、色调一致
- [ ] 图片构图与 ShotPlan.shot_size 和 character_positions 匹配
- [ ] 场景风格与 WorldSetting.era 一致
- [ ] 情感基调与 ShotPlan.emotional_tone 匹配
- [ ] 跨集视觉一致性要求已标记（服装连续性、场景色调统一性）

## 输出文件

- `assets/<project-id>/source/images/<project-id>_<shot-id>_v<version>.png`
- `data/projects/<project-id>/image-assets.md`

## 错误码

| 错误码 | 含义 | 触发场景 | 处理建议 |
|--------|------|---------|---------|
| IG001 | 分镜输入缺失 | shot-plans.json 不存在或状态非 approved | 提示先完成 shot-planning |
| IG002 | 角色一致性冲突 | 同一角色在不同镜头中视觉描述不一致 | 统一角色视觉描述后重新生成 |
| IG003 | 场景风格不匹配 | 生成图片与 WorldSetting.era 不符 | 检查提示词中的场景描述 |
| IG004 | 构图与分镜不符 | 图片构图与 ShotPlan.shot_size 不匹配 | 调整提示词中的构图描述 |

## 交付要求

完成参考图片生成后，至少汇报：

- 生成了多少张参考图片
- 覆盖了多少个 ShotPlan
- 角色视觉一致性检查结果
- 是否有跨集连续性标记及处理结果
- 图片存储路径列表
- 下一步：可进入 platform-adapter（与 dialogue-prep 并行）

## 渐进披露指引

详细资料请按需读取：
- **图片生成提示词指南**：`references/image-prompt-guide.md`
- **标准模板**：`templates/image-prompt-template.md`
- **评估样例**：`evals/evals.json`
