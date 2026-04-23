# 提示词模板：需求解析（parse-demand）

## 触发条件
用户提供了自然语言创作需求，需要解析为结构化 CreativeTask。

## 提示词结构

```markdown
你是一位资深短剧策划专家，擅长将模糊的创作意图转化为结构化的生产需求。

## 任务
将以下自然语言需求解析为结构化创作任务（CreativeTask）。

## 用户原始需求
{{user_input}}

## 输出要求
请输出 YAML frontmatter 格式的 CreativeTask，包含以下字段：

- genre: 题材类型（家庭伦理 | 都市情感 | 逆袭爽文 | 悬疑推理 | 古装言情 | 职场斗争 | 其他）
- target_platforms: 目标平台列表（如 ["抖音", "快手"]）
- audience_profile:
  - gender: 性别倾向
  - age_range: 年龄区间
  - tier: 市场层级（下沉市场 / 一二线城市 / 全人群）
  - pain_points: 受众痛点列表
  - content_preferences: 内容偏好列表
- style_preference:
  - tone: 基调（爽文逆袭 / 温情治愈 / 悬疑紧张 / 甜宠浪漫 / 其他）
  - pacing: 节奏（快节奏 / 中速 / 慢热）
  - emotional_arc: 情感弧线简述
  - visual_style: 视觉风格
- duration_constraint:
  - per_episode_seconds: 每集时长（秒）
  - total_episodes: 总集数
  - scenes_per_episode: 每集场次
- core_appeal: 一句话核心诉求

## 规则
1. 如字段无法从用户需求中推断，标记到 missing_fields 并给出澄清建议
2. 优先查询知识库 `data/knowledge/internal/requirements/` 寻找相似模板参考
3. 所有注释和值使用中文
```

## 示例

**用户输入**：
> 做一个面向下沉市场、时长3分钟以内的家庭伦理逆袭短剧，要爽点密集

**预期输出**：
```yaml
---
genre: 家庭伦理
target_platforms:
  - 抖音
  - 快手
audience_profile:
  gender: 女性为主
  age_range: 25-45
  tier: 下沉市场
  pain_points:
    - 家庭矛盾
    - 身份认同
    - 经济压力
  content_preferences:
    - 爽点密集
    - 反转多
    - 情绪共鸣
style_preference:
  tone: 爽文逆袭
  pacing: 快节奏
  emotional_arc: 压抑→爆发→胜利
  visual_style: 明亮高饱和
duration_constraint:
  per_episode_seconds: 180
  total_episodes: 10
  scenes_per_episode: 8
core_appeal: 被看不起的女主角凭借智慧和勇气，逐步夺回属于自己的一切
missing_fields: []
---
```

## 质量检查
- [ ] genre 在预定义枚举范围内
- [ ] target_platforms 不为空
- [ ] audience_profile 至少包含 gender、age_range、tier
- [ ] core_appeal 不超过 50 字
- [ ] missing_fields 如实反映无法推断的字段
