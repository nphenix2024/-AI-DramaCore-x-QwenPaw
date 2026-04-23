# LibTV Skill 改进建议

> 基于「虎牢关吕布」项目生成过程的问题分析

---

## 一、upload_file.py 改进

### 问题
- 大文件（>1MB）在不稳定网络下上传失败
- 失败后无重试机制

### 建议修改

```python
# 1. 添加自动压缩功能
def upload_file_with_resize(file_path: str, max_size_kb: int = 500) -> dict:
    """上传前自动压缩大图片"""
    import os
    size_kb = os.path.getsize(file_path) / 1024
    if size_kb > max_size_kb:
        # 使用 ffmpeg 压缩
        compressed_path = tempfile.NamedTemporaryFile(suffix='.jpg', delete=False).name
        subprocess.run([
            'ffmpeg', '-i', file_path, '-vf', f'scale=720:-1', 
            '-q:v', '5', '-y', compressed_path
        ], check=True)
        file_path = compressed_path
    
    return upload_file(file_path)

# 2. 添加重试机制
def upload_file_with_retry(file_path: str, max_retries: int = 3) -> dict:
    """失败自动重试"""
    for attempt in range(max_retries):
        try:
            return upload_file(file_path)
        except Exception as e:
            if attempt == max_retries - 1:
                raise
            print(f"上传失败，重试中 ({attempt + 1}/{max_retries})...")
            time.sleep(5)
```

---

## 二、create_session.py 改进

### 问题
- 无法创建全新 session（总是返回已有 session）
- 无法明确指定参数（duration, voice 等）

### 建议修改

```python
# 添加 --new-session 参数
parser.add_argument("--new-session", action="store_true", 
                    help="强制创建新 session，不使用已有 session")

# 添加参数模板
parser.add_argument("--template", choices=["text2video", "i2v", "r2v"],
                    default="text2video", help="生成模式")

# 添加时长参数
parser.add_argument("--duration", type=int, default=5,
                    help="视频时长（秒），默认 5 秒")

# 添加配音参数
parser.add_argument("--voice", choices=["male", "female", "neutral"],
                    default="neutral", help="配音音色")
```

### 新的使用方式
```bash
python create_session.py "吕布虎牢关" \n    --new-session \n    --template i2v \n    --duration 10 \n    --voice male \n    --ref-image "https://libtv-res.../ref.jpg"
```

---

## 三、query_session.py 改进

### 问题
- 返回全部历史消息，难以定位最新结果
- 无超时检测机制

### 建议修改

```python
# 添加超时检测
def check_generation_timeout(messages, max_wait_seconds=180):
    """检测是否生成超时"""
    if not messages:
        return True, "无消息记录"
    
    latest_msg = messages[-1]
    # 检查是否有完成状态
    content = latest_msg.get('content', '')
    if 'task_result' in content:
        try:
            data = json.loads(content)
            status = data.get('status', '')
            if status == 'completed':
                return False, "已完成"
        except:
            pass
    
    # 检查是否有错误
    if 'error' in content.lower():
        return False, "生成失败"
    
    return True, "生成中"

# 使用示例
is_waiting, status = check_generation_timeout(messages)
if not is_waiting:
    print(f"生成完成: {status}")
```

### 添加增量查询
```python
# 使用 afterSeq 过滤新消息
parser.add_argument("--watch", action="store_true",
                    help="持续监控直到生成完成")
parser.add_argument("--poll-interval", type=int, default=10,
                    help="轮询间隔（秒）")
```

---

## 四、download_results.py 改进

### 问题
- 下载路径使用 session 对应的 project_uuid
- 未按 project_id 归档

### 建议修改

```python
# 添加 --project-id 参数（优先使用）
parser.add_argument("--project-id", 
                    default=os.environ.get("PROJECT_ID"),
                    help="项目 ID，用于归档路径")

# 修改路径逻辑
def get_output_dir(project_id: str, custom_dir: str = None) -> str:
    """优先使用 project_id，而非 session 的 project_uuid"""
    if custom_dir:
        return custom_dir
    # 关键修改：使用 project_id 而非 project_uuid
    return os.path.join("assets", project_id, "raw", "videos")
```

---

## 五、新增：视频音频合并功能

### 问题
- singleImage2video 模式音频分离
- 需手动用 ffmpeg 合并

### 建议新增脚本

```python
# merge_audio_video.py
def merge_with_audio(video_path: str, audio_path: str, 
                     output_path: str, duration: int = None) -> str:
    """合并视频和音频"""
    cmd = ['ffmpeg', '-i', video_path, '-i', audio_path,
           '-c:v', 'libx264', '-preset', 'fast', '-crf', '22',
           '-c:a', 'aac', '-b:a', '128k']
    
    if duration:
        cmd.extend(['-t', str(duration)])
    
    cmd.extend(['-y', output_path])
    subprocess.run(cmd, check=True)
    return output_path
```

---

## 六、消息模板改进

### 当前问题
```
"生成5秒视频：..."  # 默认5秒，未指定配音
```

### 建议模板
```
"生成 {duration} 秒视频，时长必须为 {duration} 秒（不是默认的5秒），使用参考图：{ref_url}，角色必须与参考图一致，配音使用 {voice} 音色..."
```

### 关键约束词
- 明确时长数值
- 强调"不是默认值"
- 指定参考图模式
- 指定配音音色

---

## 七、容错与日志

### 建议添加

1. **详细日志**：记录每次 API 调用的请求和响应
2. **进度回调**：支持 webhook 或回调通知
3. **任务状态查询**：独立的 `get_task_status.py`
4. **资产清单**：生成后自动更新 `meta.json`

### 日志示例
```python
# logs/libtv-20260421.log
[2026-04-21 16:08:03] INFO: Uploading file: yuan1_720p.jpg (75KB)
[2026-04-21 16:08:05] INFO: Upload success: https://libtv-res.liblib.art/...
[2026-04-21 16:08:06] INFO: Creating session with message: 生成10秒视频...
[2026-04-21 16:08:08] INFO: Session created: session_id=xxx, project_uuid=xxx
[2026-04-21 16:08:30] INFO: Polling progress: 45%
[2026-04-21 16:09:00] INFO: Generation completed!
[2026-04-21 16:09:05] INFO: Downloading video to: assets/hulaoguan-lu-bu/raw/videos/
