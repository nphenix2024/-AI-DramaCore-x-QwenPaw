# LibTV API 参考

> 版本: v1.1.0 | 日期: 2026-04-19 | 来源: libtv-skill 官方文档 + 真实 API 冒烟测试验证

---

## 一、鉴权

```http
Authorization: Bearer <LIBTV_ACCESS_KEY>
```

- 密钥来源：`config/accounts.json` 中 platform=libtv 的 access_key_encrypted
- 通过 account-manager 解密后使用
- 后备模式：也可通过 `LIBTV_ACCESS_KEY` 环境变量直接传入

---

## 二、核心接口

### 2.1 创建会话 / 发送消息

```bash
python3 skills/libtv-adapter/scripts/create_session.py "消息内容" [--session-id SESSION_ID]
```

**对应 API：** `POST /openapi/session`

**Request Body：**
```json
{
  "sessionId": "（可选）已有会话 ID",
  "message": "（可选）要发送的消息内容"
}
```

**返回：**
```json
{
  "projectUuid": "aa3ba04c5044477cb7a00a9e5bf3b4d0",
  "sessionId": "90f05e0c-...",
  "projectUrl": "https://www.liblib.tv/canvas?projectId=aa3ba04c5044477cb7a00a9e5bf3b4d0"
}
```

> **注意：** 若 message 不传或为空，仅创建/绑定会话，不会调用 SendMessage。

---

### 2.2 查询会话进展

```bash
python3 skills/libtv-adapter/scripts/query_session.py SESSION_ID [--after-seq N] [--project-id PROJECT_UUID]
```

**对应 API：** `GET /openapi/session/:sessionId?afterSeq={N}`

**返回：**
```json
{
  "messages": [
    {"id": "msg-xxx", "role": "user", "content": "..."},
    {"id": "msg-yyy", "role": "assistant", "content": "..."}
  ],
  "projectUrl": "https://www.liblib.tv/canvas?projectId=..."
}
```

> **重要发现（实测）：** 消息中没有 `seq` 字段，`afterSeq` 的增量拉取行为与预期不同。建议使用 `download_results.py` 直接获取全部消息并提取 URL，而不是自行实现增量轮询。

---

### 2.3 上传文件

```bash
python3 skills/libtv-adapter/scripts/upload_file.py /path/to/file
```

**对应 API：** `POST /openapi/upload`（multipart/form-data）

**限制：**
- 类型：image/*, video/*
- 大小：≤ 200MB

**返回：**
```json
{"url": "https://libtv-res.liblib.art/claw/{projectUuid}/{uuid}.png"}
```

---

### 2.4 下载结果

```bash
python3 skills/libtv-adapter/scripts/download_results.py SESSION_ID [--output-dir DIR] [--prefix PREFIX]
```

**工作原理：**
1. 调用 `query_session(session_id)` 获取全部消息（不传 `afterSeq`）
2. 从消息中提取所有图片/视频 URL
3. 并行下载到本地

**URL 提取规则（源码实现）：**
- `role: "tool"` 消息：解析 `content` JSON → `task_result.images[].previewPath` / `task_result.videos[].previewPath`
- `role: "assistant"` 消息：正则匹配文本中的 `https://libtv-res.liblib.art/...` URL

**返回：**
```json
{
  "output_dir": "/path/to/output",
  "downloaded": ["/path/to/01.png", "/path/to/02.mp4"],
  "total": 2
}
```

> **推荐：** 任务完成后，优先使用 `download_results.py` 获取结果，而不是自行解析消息。

---

## 三、轮询策略

| 参数 | 值 | 说明 |
|------|-----|------|
| 轮询间隔 | 8 秒 | 固定间隔 |
| 完成判断 | assistant/tool 消息含结果 URL | 图片/视频地址 |
| 超时 | 3 分钟（可延长） | LibTV 后端生成视频通常需 5~15 分钟，建议根据任务复杂度调整 |
| 错误重试 | 1 次 | 单次查询失败重试 1 次 |
| 连续失败 | 3 次 | 连续 3 次失败停止并告知用户 |

> **实测经验：** 发送"生成一个5秒的海边风景视频"后，3 分钟内未返回结果，但项目画布中显示后端正在处理。建议复杂任务设置 10~15 分钟超时。

---

## 四、消息中的结果格式

### 4.1 tool 消息（推荐检测）

```json
{
  "id": "msg-tool-xxx",
  "role": "tool",
  "content": "{\"task_result\":{\"images\":[{\"previewPath\":\"https://libtv-res.liblib.art/...\"}],\"videos\":[{\"previewPath\":\"https://libtv-res.liblib.art/...\"}]}}"
}
```

提取路径：
- `task_result.images[].previewPath`
- `task_result.videos[].previewPath`

### 4.2 assistant 消息

```json
{
  "id": "msg-assistant-yyy",
  "role": "assistant",
  "content": "生成完成！结果链接：https://libtv-res.liblib.art/..."
}
```

提取方式：正则匹配 `https://libtv-res\.liblib\.art/[^\s"'<>]+\.(?:png|jpg|jpeg|webp|mp4|mov|webm)`

---

## 五、自然语言消息模板

```
生成一个视频：
场景：[WorldSetting.era + scene_rules + ShotPlan.location]
镜头：[ShotPlan.shot_size]，[camera_movement]
角色：[CharacterProfile.basic_info.appearance]
情感：[ShotPlan.emotional_tone]
台词：[DialogueSegment.lines]
参考图：[OSS URL]
```

### 注意事项

- **传话不创作**：不要扩写、润色、翻译 prompt
- 不要自行拆解任务步骤
- 不要在消息中添加自己编的描述词
- 复杂任务（短剧、MV）耗时较长，需耐心轮询或延长超时时间
