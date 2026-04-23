# 参数组装规则

> 版本: v1.0.0 | 日期: 2026-04-19

---

## 一、GenerationPrompt → Wan 2.7 API 参数

### 通用字段映射

| AI-DramaCore 字段 | Wan 2.7 参数 | 转换规则 |
|------------------|-------------|---------|
| `action_description` + `location` | `prompt` | 拼接为英文描述 |
| `shot_size` + `camera_movement` | `prompt` | 追加构图描述 |
| `emotional_tone` | `prompt` | 追加情感描述 |
| `world_setting.era` | `prompt` | 追加时代/风格描述 |
| - | `negative_prompt` | 固定值：`"blur, distortion, artifacts, watermark, text"` |
| `estimated_duration_seconds` | `duration` / `seconds` | 限制 2-15 秒 |
| `orientation` | `ratio` / `aspect_ratio` | `portrait` → `9:16`，`landscape` → `16:9` |
| `image_asset.local_path` | `image` / `frame_images` | 上传为可访问 URL |
| `dialogue_segment.audio_url` | `audio_url` / `audio_inputs` | 音频同步 |
| - | `seed` | 固定值确保可复现 |

### prompt 组装模板

```
Cinematic video: {{action_description}}. Location: {{location}}. Shot: {{shot_size}}, {{camera_movement}}. Mood: {{emotional_tone}}. Style: {{era}}. Characters: {{character_description}}.
```

---

## 二、生成模式选择

```
if 有 source_videos 和 edit_instruction:
    mode = videoedit
elif 有 reference_images 或 reference_videos:
    mode = r2v
elif 有 image（首帧）:
    mode = i2v
else:
    mode = t2v
```

---

## 三、提供商差异处理

| 差异点 | Segmind | fal.ai | Together AI | DashScope |
|--------|---------|--------|------------|-----------|
| 分辨率参数名 | resolution | resolution | resolution | resolution |
| 分辨率值 | 720P / 1080P | 480p / 580p / 720p | 720P / 1080P | 720P / 1080P |
| 时长参数名 | duration | num_frames | seconds | duration |
| 比例参数名 | - | aspect_ratio | ratio | ratio |
| 音频参数名 | audio_url | - | media.audio_inputs | audio_url |
| 首帧参数名 | image | frame_images | media.frame_images | image |
| 参考图参数名 | - | reference_images | media.reference_images | reference_images |

---

## 四、额度监控集成

每次调用前：
1. 通过 account-manager 查询当前提供商额度
2. `quota_used + 1 > quota_limit` → 切换下一个提供商
3. 所有提供商额度不足 → 返回错误 WA003
