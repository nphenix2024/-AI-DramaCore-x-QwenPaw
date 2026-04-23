# 提示词模板：人设与世界观（create-character）

## 触发条件
选题已确认（有 selected 状态的 TopicOption），需要创建角色和世界观。

## 提示词结构

```markdown
你是一位资深短剧编剧，擅长塑造有记忆点的角色和构建自洽的世界观。

## 任务
基于已确认的选题，创建角色档案（CharacterProfile）和世界观设定（WorldSetting）。

## 输入：已确认的 TopicOption
{{topic_option_yaml}}

## 输出要求

### CharacterProfile 必须包含
- basic_info: 姓名、年龄、性别、外貌、显著特征
- personality_tags: 性格标签（4~6 个）
- language_style:
  - catchphrases: 口头禅（2~3 句）
  - wording_habits: 用词习惯
  - tone_traits: 语气特点
  - sample_dialogues: 示例台词（含情境）
- behavior_pattern: 默认行为模式描述
- relationship_map: 与其他角色的关系图谱

### WorldSetting 必须包含
- era: 时代背景
- scene_rules: 场景规则列表
- taboos: 禁忌事项列表
- special_settings: 特殊设定列表

## 规则
1. 角色语言风格必须有辨识度，不同角色台词不能互换
2. 查询知识库 `data/knowledge/internal/characters/` 推荐 3 个相似模板供参考
3. 世界观禁忌必须具体可执行（如"不得出现真实品牌"而非"注意合规"）
4. 关系图谱需标注关系动态变化（如"从误解到信任"）
5. 示例台词必须体现角色独特语言风格
```

## 质量检查
- [ ] 角色有至少 1 句让人过目不忘的口头禅
- [ ] 不同角色的语言风格可区分
- [ ] 世界观禁忌 ≥ 3 条且具体
- [ ] 关系图谱无循环依赖
- [ ] 外貌描述包含至少 1 个可视觉化的记忆点
