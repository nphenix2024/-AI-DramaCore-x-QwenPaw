# LibTV 自然语言消息模板

## 单镜头消息

```
生成一个视频：
场景：{{era}}，{{location}}。{{action_description}}
镜头：{{shot_size}}，{{camera_movement}}
角色：{{character_description}}
情感：{{emotional_tone}}
台词：{{dialogue_text}}
参考图：{{image_oss_url}}
```

## 多镜头消息

```
生成一段短剧视频，包含 {{shot_count}} 个镜头：
{{#each shots}}
镜头 {{shot_number}}：{{shot_size}}，{{camera_movement}}。{{action_description}}。角色：{{character_description}}。情感：{{emotional_tone}}。台词：{{dialogue_text}}。参考图：{{image_oss_url}}
{{/each}}
```

## 变量说明

| 变量 | 来源 | 必填 |
|------|------|------|
| era | WorldSetting.era | ✅ |
| location | ShotPlan.location | ✅ |
| action_description | ShotPlan.action_description | ✅ |
| shot_size | ShotPlan.shot_size | ✅ |
| camera_movement | ShotPlan.camera_movement | ❌ |
| character_description | CharacterProfile.appearance | ✅ |
| emotional_tone | ShotPlan.emotional_tone | ❌ |
| dialogue_text | DialogueSegment.lines | ❌ |
| image_oss_url | upload_file.py 返回 | ❌ |
