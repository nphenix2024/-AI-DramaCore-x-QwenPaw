# AI-DramaCore QwenPaw 集成调试记录

> 日期: 2026-04-21 | 版本: v1.0.0

---

## 问题概述

在将 ai-dramacore 集成到 QwenPaw 平台时，新增的 Agent `dramacore-supervisor` 无法正常启动，报 500 错误。

---

## 错误现象

切换到 `dramacore-supervisor` Agent 时，后台日志报错：

```
AttributeError: 'NoneType' object has no attribute 'get_channel'
```

发生在 `/api/console/chat` 接口，说明 `workspace.channel_manager` 为 `None`。

---

## 问题分析

QwenPaw workspace 启动时需要一系列必需的文件和目录。如果缺失，workspace 可能无法正确初始化，导致 `channel_manager` 等组件为 `None`。

---

## 遇到的问题及修复

### 问题 1：缺少运行时必需的目录

**现象**：workspace 无法正常初始化

**检查命令**：
```powershell
Compare-Object (Get-ChildItem C:\Users\nphen\.qwenpaw\workspaces\default) (Get-ChildItem D:\QwenPaw\WorkSpace\dramacore)
```

**缺失的目录**：

| 目录 | 用途 |
|------|------|
| `sessions/` | 会话存储 |
| `browser/` | 浏览器缓存 |
| `dialog/` | 对话记录 |
| `file_store/` | 文件存储 |
| `media/` | 媒体文件 |
| `tool_result/` | 工具执行结果 |

**修复命令**：
```powershell
New-Item -ItemType Directory -Path 'D:\QwenPaw\WorkSpace\dramacore\sessions' -Force
New-Item -ItemType Directory -Path 'D:\QwenPaw\WorkSpace\dramacore\browser' -Force
New-Item -ItemType Directory -Path 'D:\QwenPaw\WorkSpace\dramacore\dialog' -Force
New-Item -ItemType Directory -Path 'D:\QwenPaw\WorkSpace\dramacore\file_store' -Force
New-Item -ItemType Directory -Path 'D:\QwenPaw\WorkSpace\dramacore\media' -Force
New-Item -ItemType Directory -Path 'D:\QwenPaw\WorkSpace\dramacore\tool_result' -Force
```

---

### 问题 2：`chats.json` 格式错误

**现象**：
```
pydantic_core._pydantic_core.ValidationError: Input should be a valid dictionary or instance of ChatsFile
[type=model_type, input_value=[], input_type=list]
```

**原因**：写入时使用了空列表 `[]`，但 QwenPaw 期望的是字典格式

**错误格式**：
```json
[]
```

**正确格式**：
```json
{
  "chats": [],
  "version": 1
}
```

**修复命令**：
```python
import json
with open('D:/QwenPaw/WorkSpace/dramacore/chats.json', 'w', encoding='utf-8') as f:
    json.dump({'chats': [], 'version': 1}, f)
```

---

### 问题 3：`jobs.json` 格式错误

**现象**：
```
pydantic_core._pydantic_core.ValidationError: Input should be a valid dictionary or instance of JobsFile
[type=model_type, input_value=[], input_type=list]
```

**原因**：同 `chats.json`，使用了空列表而非字典

**错误格式**：
```json
[]
```

**正确格式**：
```json
{
  "version": 1,
  "jobs": []
}
```

**修复命令**：
```python
import json
with open('D:/QwenPaw/WorkSpace/dramacore/jobs.json', 'w', encoding='utf-8') as f:
    json.dump({'version': 1, 'jobs': []}, f)
```

---

### 问题 4：缺少 `.skill.json.lock` 文件

**现象**：workspace 可能无法正确加载 skill 配置

**修复命令**：
```powershell
copy NUL 'D:\QwenPaw\WorkSpace\dramacore\.skill.json.lock'
```

**说明**：这是一个空文件，用于文件锁机制

---

### 问题 5：`agent.json` 缺少 `channels` 配置（根本原因）

**现象**：
```
AttributeError: 'NoneType' object has no attribute 'get_channel'
```

**原因**：这是导致 workspace 无法正常启动的根本原因。`agent.json` 缺少 `channels` 配置，导致 `channel_manager` 无法初始化，`get_channel("console")` 返回 `None`。

**修复方法**：

在 `agent.json` 中添加 `channels` 配置：

```json
{
  "id": "dramacore-supervisor",
  "name": "AI 短剧工厂总调度",
  "channels": {
    "console": {
      "enabled": true,
      "bot_prefix": "",
      "filter_tool_messages": false,
      "filter_thinking": false,
      "dm_policy": "open",
      "group_policy": "open",
      "allow_from": [],
      "deny_message": "",
      "require_mention": false
    }
  },
  ...
}
```

**说明**：
- `console` channel 是 QwenPaw Web UI 交互的必需 channel
- 每个 Agent 都需要配置至少一个启用的 channel
- 参考其他 Agent 的 `agent.json` 获取完整配置

---

## 调试技巧

### 1. 对比工作区结构

```powershell
# 列出 default workspace 的所有文件
Get-ChildItem 'C:\Users\nphen\.qwenpaw\workspaces\default' -Recurse | Select-Object FullName

# 列出 dramacore workspace 的所有文件
Get-ChildItem 'D:\QwenPaw\WorkSpace\dramacore' -Recurse | Select-Object FullName
```

### 2. 检查 JSON 文件格式

```powershell
# 正确格式示例
Get-Content 'C:\Users\nphen\.qwenpaw\workspaces\default\chats.json' -Raw
Get-Content 'C:\Users\nphen\.qwenpaw\workspaces\default\jobs.json' -Raw
```

### 3. 检查 agent.json 是否有 channels

```powershell
Get-Content 'D:\QwenPaw\WorkSpace\dramacore\agent.json' | Select-String 'channels'
```

### 4. 查看 QwenPaw 日志

启动 QwenPaw 时观察控制台输出，查找 `AttributeError`、`ValidationError`、`Failed to start` 等关键字。

---

## 新增 Agent 必需的文件清单

创建新的 QwenPaw Agent 工作区时，必须包含以下文件：

| 文件/目录 | 类型 | 说明 |
|-----------|------|------|
| `agent.json` | 文件 | Agent 配置，必须包含 `channels` |
| `skill.json` | 文件 | 工作区 skill 清单 |
| `chats.json` | 文件 | 对话记录存储 |
| `jobs.json` | 文件 | 定时任务配置 |
| `.skill.json.lock` | 文件 | Skill 锁文件（空文件） |
| `.reme_store_v1` | 文件 | Remelight 存储（空文件） |
| `sessions/` | 目录 | 会话存储 |
| `browser/` | 目录 | 浏览器缓存 |
| `dialog/` | 目录 | 对话记录 |
| `file_store/` | 目录 | 文件存储 |
| `media/` | 目录 | 媒体文件 |
| `tool_result/` | 目录 | 工具执行结果 |
| `embedding_cache/` | 目录 | Embedding 缓存 |
| `memory/` | 目录 | 记忆存储 |
| `skills/` | 目录 | Skill 文件 |

---

## 总结

1. **根本原因**：`agent.json` 缺少 `channels.console` 配置
2. **次要原因**：缺少多个必需的目录和 JSON 文件
3. **修复方式**：对比正常工作的 workspace，补充缺失的文件和配置

---

## 参考

- QwenPaw 源码：`D:\QwenPaw\src\qwenpaw\app\workspace\`
- 默认 workspace：`C:\Users\nphen\.qwenpaw\workspaces\default\`
- QwenPaw QA Agent：`C:\Users\nphen\.qwenpaw\workspaces\QwenPaw_QA_Agent_0.2\`
