# Wan 2.7 API 参考

> 版本: v1.1.1 | 日期: 2026-04-22 | 来源: 联网调研 + DashScope 官方文档核对

---

## 一、模型概述

Wan 2.7 是阿里巴巴开源的视频生成模型套件，支持四种生成模式：

| 模式 | 说明 | 输入 | 输出 |
|------|------|------|------|
| t2v | 文生视频 | 文本 prompt | 视频 |
| i2v | 图生视频 | 文本 + 首帧图片（可选末帧） | 视频 |
| r2v | 参考视频 | 文本 + 参考图/视频（最多 5 张） | 视频 |
| videoedit | 指令编辑 | 文本 + 源视频 + 编辑指令 | 视频 |

**技术规格：**
- 分辨率：原生 1080p（部分提供商支持 720p）
- 时长：2-15 秒（t2v/i2v），2-10 秒（r2v）
- 帧率：16-30 fps
- 比例：16:9, 9:16, 1:1, 4:3, 3:4

---

## 二、五渠道参数对照表

### 2.1 Segmind（同步返回）

```http
POST https://api.segmind.com/v1/wan2.7-i2v
Headers: x-api-key: <API_KEY>
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| prompt | string | ✅ | - | 文本描述 |
| image | string | ✅(i2v) | - | 首帧图片 URL |
| last_frame | string | ❌ | null | 末帧图片 URL |
| audio_url | string | ❌ | null | 音频 URL（同步） |
| negative_prompt | string | ❌ | "blur, distortion..." | 负面提示 |
| resolution | string | ❌ | "720P" | 720P / 1080P |
| duration | int | ❌ | 5 | 2-15 秒 |
| seed | int | ❌ | random | 随机种子 |

**价格**：$0.625 - $0.938 / 次

### 2.2 fal.ai（异步轮询）

```http
POST https://queue.fal.run/fal-ai/wan/v2.7/reference-to-video
Headers: Authorization: Key <FAL_KEY>
```

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| prompt | string | ✅ | 文本描述 |
| reference_images | string[] | ❌ | 参考图片 URL 列表 |
| reference_videos | string[] | ❌ | 参考视频 URL 列表 |
| multi_shots | bool | ❌ | 多镜头叙事 |
| num_frames | int | ❌ | 17-161 |
| resolution | string | ❌ | 480p / 580p / 720p |
| aspect_ratio | string | ❌ | 16:9 / 9:16 / 1:1 |

**调用模式**：submit → poll → result

### 2.3 Together AI（同步返回）

```http
POST https://api.together.xyz/v1/video/generations
Headers: Authorization: Bearer <TOGETHER_KEY>
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| prompt | string | ✅ | - | 最长 5000 字符 |
| model | string | ✅ | Wan-AI/wan2.7-t2v | 模型 ID |
| resolution | string | ❌ | "1080P" | 720P / 1080P |
| ratio | string | ❌ | "16:9" | 16:9 / 9:16 / 1:1 / 4:3 / 3:4 |
| seconds | string | ❌ | "5" | 2-15 秒 |
| seed | int | ❌ | random | 随机种子 |
| negative_prompt | string | ❌ | - | 最长 500 字符 |
| media | object | ❌ | - | 多媒体输入 |

**media 对象：**
```json
{
  "frame_images": [],
  "frame_videos": [],
  "reference_images": [],
  "reference_videos": [],
  "source_videos": [],
  "audio_inputs": []
}
```

### 2.4 OpenRouter（异步轮询）

类似 fal.ai，支持多模型路由。

### 2.5 DashScope / 阿里云（HTTP 异步）

> **经过真实 API 冒烟测试验证（2026-04-19）**

**基础 URL：** `https://dashscope.aliyuncs.com/api/v1`

---

## 三、DashScope HTTP 调用详解（已验证）

### 3.1 文生图

**Endpoint：** `POST /services/aigc/image-generation/generation`

**Headers：**
```http
Authorization: Bearer <DASHSCOPE_API_KEY>
Content-Type: application/json
X-DashScope-Async: enable
```

**Payload：**
```json
{
  "model": "wan2.7-image-pro",
  "input": {
    "messages": [
      {
        "role": "user",
        "content": [
          {"text": "描述文字（中英文均可）"}
        ]
      }
    ]
  },
  "parameters": {
    "size": "2K",
    "n": 1,
    "watermark": false,
    "thinking_mode": true
  }
}
```

**`size` 可选值：** `1K` | `2K` | `4K`（`wan2.7-image-pro` 文生图支持 4K；带参考图/编辑/组图场景通常使用 1K 或 2K）

**`thinking_mode`：** 默认 `true`，仅在无参考图且非组图模式下生效，可提升复杂提示词推理质量但会增加生成耗时。

**Response（提交成功）：**
```json
{
  "output": {
    "task_id": "xxx",
    "task_status": "PENDING"
  },
  "request_id": "xxx"
}
```

---

### 3.2 图生视频（i2v）

**Endpoint：** `POST /services/aigc/video-generation/video-synthesis`

> ⚠️ **重要：不是 `/generation`！正确的 endpoint 是 `/video-synthesis`**

**Headers：** 同上

**Payload：**
```json
{
  "model": "wan2.7-i2v",
  "input": {
    "prompt": "描述运动方式（中英文均可）",
    "media": [
      {
        "type": "first_frame",
        "url": "https://example.com/image.png"
      },
      {
        "type": "last_frame",
        "url": "https://example.com/end.png"
      },
      {
        "type": "driving_audio",
        "url": "https://example.com/audio.mp3"
      }
    ]
  },
  "parameters": {
    "resolution": "720P",
    "duration": 5,
    "watermark": false,
    "prompt_extend": false
  }
}
```

**`media.type` 可选值：** `first_frame` | `last_frame` | `driving_audio` | `first_clip`

**`media.url` 支持三种格式：**
1. 公网 URL：`https://...` / `http://...`
2. 临时 URL：`oss://dashscope-instant/...`（需 Header `X-DashScope-OssResourceResolve: enable`）
3. Base64：`data:image/png;base64,GDU7MtCZzEbTbmRZ...`

> 图片限制：JPEG/JPG/PNG/BMP/WEBP，分辨率 240~8000 像素，宽高比 1:8~8:1，大小 ≤ 20MB

---

### 3.3 文生视频（t2v）

**Endpoint：** 同 i2v，`POST /services/aigc/video-generation/video-synthesis`

**Payload：**
```json
{
  "model": "wan2.7-t2v",
  "input": {
    "prompt": "描述文字"
  },
  "parameters": {
    "resolution": "720P",
    "duration": 5,
    "watermark": false
  }
}
```

---

### 3.4 异步任务轮询

**查询状态：** `GET /tasks/{task_id}`

**Headers：**
```http
Authorization: Bearer <DASHSCOPE_API_KEY>
```

**Response：**
```json
{
  "output": {
    "task_id": "xxx",
    "task_status": "SUCCEEDED",
    "finished": true,
    "choices": [
      {
        "message": {
          "content": [
            {"type": "image", "image": "https://..."}
          ]
        }
      }
    ],
    "video_url": "https://..."
  }
}
```

**结果字段：** 文生图读取 `output.choices[].message.content[].image`；视频生成读取 `output.video_url` 或 provider 返回的视频 URL 字段。

**`task_status` 枚举：** `PENDING` → `RUNNING` → `SUCCEEDED` | `FAILED` | `CANCELED`

**轮询策略（实测）：**
- 文生图：通常 5~10 秒完成
- i2v/t2v：通常 10~30 秒完成
- 轮询间隔：5 秒

---

### 3.5 常见错误

| 错误码 | 错误信息 | 原因 | 解决 |
|--------|---------|------|------|
| 400 | `url error, please check url!` | **endpoint 错误**（误用 `/generation` 而非 `/video-synthesis`），或模型名称与 endpoint 不匹配 | 检查 endpoint 和 model 参数 |
| 400 | `current user api does not support synchronous calls` | 缺少 `X-DashScope-Async: enable` header | 添加该 header |
| 400 | `Model not exist` | 模型名称拼写错误 | 使用正确的模型名（如 `wan2.7-i2v` 而非 `wan2.7_i2v`） |
| 401 | `Invalid API-key` | API Key 错误、地域不匹配、欠费 | 检查 Key 和 Base URL 是否同属一个地域 |

---

## 四、调用模式对比

| 特性 | 同步（Segmind/Together） | 异步（fal.ai/OpenRouter/DashScope） |
|------|------------------------|-----------------------------------|
| 响应时间 | 秒级 | 分钟级 |
| 适用场景 | 单镜头快速预览 | 多镜头批量生成 |
| 错误处理 | 立即返回 | 需轮询状态 |
| 结果获取 | 直接返回 URL | submit → poll → result |

---

## 五、参考图格式要求

| 提供商 | 格式 | 尺寸 | 大小 |
|--------|------|------|------|
| Segmind | PNG/JPG | 建议 720x1280 | ≤ 10MB |
| fal.ai | PNG/JPG | 建议 720x1280 | ≤ 10MB |
| Together | PNG/JPG | 720x1280 或 1080x1920 | ≤ 15MB |
| DashScope | PNG/JPG | 720x1280 | ≤ 10MB |

**竖屏短剧推荐尺寸**：720x1280（9:16）
