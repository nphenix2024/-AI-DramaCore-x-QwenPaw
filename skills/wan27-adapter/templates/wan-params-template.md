# Wan 2.7 参数模板

## t2v（文生视频）

```json
{
  "prompt": "Cinematic video: {{action_description}}. Location: {{location}}. Shot: {{shot_size}}. Mood: {{emotional_tone}}. Style: {{era}}.",
  "negative_prompt": "blur, distortion, artifacts, watermark, text",
  "resolution": "720P",
  "duration": {{estimated_duration_seconds}},
  "ratio": "9:16",
  "seed": {{fixed_seed}}
}
```

## i2v（图生视频）

```json
{
  "prompt": "Cinematic video: {{action_description}}. Location: {{location}}. Shot: {{shot_size}}. Mood: {{emotional_tone}}. Style: {{era}}.",
  "negative_prompt": "blur, distortion, artifacts, watermark, text",
  "image": "{{image_url}}",
  "last_frame": "{{last_frame_url}}",
  "resolution": "720P",
  "duration": {{estimated_duration_seconds}},
  "ratio": "9:16",
  "seed": {{fixed_seed}}
}
```

## r2v（参考视频）

```json
{
  "prompt": "Cinematic video: {{action_description}}. Location: {{location}}. Shot: {{shot_size}}. Mood: {{emotional_tone}}. Style: {{era}}.",
  "negative_prompt": "blur, distortion, artifacts, watermark, text",
  "reference_images": ["{{ref_image_1}}", "{{ref_image_2}}"],
  "reference_videos": ["{{ref_video_1}}"],
  "multi_shots": false,
  "resolution": "720P",
  "duration": {{estimated_duration_seconds}},
  "ratio": "9:16",
  "seed": {{fixed_seed}}
}
```

## videoedit（指令编辑）

```json
{
  "prompt": "{{edit_instruction}}",
  "source_videos": ["{{source_video_url}}"],
  "resolution": "720P",
  "duration": {{estimated_duration_seconds}},
  "ratio": "9:16",
  "seed": {{fixed_seed}}
}
```

## 变量说明

| 变量 | 来源 | 必填 |
|------|------|------|
| action_description | ShotPlan.action_description | ✅ |
| location | ShotPlan.location | ✅ |
| shot_size | ShotPlan.shot_size | ✅ |
| emotional_tone | ShotPlan.emotional_tone | ❌ |
| era | WorldSetting.era | ❌ |
| estimated_duration_seconds | ShotPlan.estimated_duration_seconds | ✅ |
| image_url | ImageAsset.remote_url | ✅(i2v) |
| ref_image_N | ImageAsset.remote_url | ✅(r2v) |
| source_video_url | 已有视频 URL | ✅(videoedit) |
| edit_instruction | 用户编辑指令 | ✅(videoedit) |
| fixed_seed | 随机种子（可选） | ❌ |
