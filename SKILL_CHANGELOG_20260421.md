# libtv-adapter Skill 修改记录
> 日期：2026-04-21

## 一、修改概述
基于虎牢关吕布项目的问题：
1. 上传 2.4MB 参考图失败（timeout）
2. 视频默认 5 秒而非 10 秒
3. session 历史混淆
4. 下载路径使用 project_uuid 而非 project_id
5. singleImage2video 模式音频分离

### 修改范围
| 文件 | 操作 |
|------|------|
| upload_file.py | 重写-自动压缩+重试 |
| create_session.py | 重写-新参数构建 |
| query_session.py | 重写-监控+状态检测 |
| download_results.py | 重写-修复路径 |
| merge_audio_video.py | 新增 |
| SKILL.md | 更新 |

## 二、详细修改

### 2.1 upload_file.py
- resize_image(): ffmpeg 压缩到 720p
- timeout 120->300
- 新增 --max-size --retries

### 2.2 create_session.py
- build_video_prompt(): 自动添加约束词
- 新增 --duration --voice --ref-image --new-session

### 2.3 query_session.py
- check_generation_status(): 结构化状态
- wait_for_completion(): 持续轮询
- 新增 --watch --poll-interval --max-wait

### 2.4 download_results.py
- 修复: 优先使用 --project-id

### 2.5 merge_audio_video.py
- 视频+音频合并，支持静音补全

### 2.6 SKILL.md
- 新增 v2.0 改进记录

## 三、使用示例
```bash
python upload_file.py ref.png --max-size 500
python create_session.py MSG --duration 10 --voice male
python query_session.py SESSION_ID --watch
python download_results.py SESSION_ID --project-id NAME
python merge_audio_video.py video.mp4 audio.mp3 out.mp4
```

## 四、版本
v2.0 (2026-04-21)