# -*- coding: utf-8 -*-
#!/usr/bin/env python3
"""查询会话状态并下载视频"""
import sys
import os
import json
import re
import urllib.request

project_root = "D:/QwenPaw/WorkSpace/dramacore"
sys.path.insert(0, os.path.join(project_root, "skills", "libtv-adapter", "scripts"))
sys.path.insert(0, os.path.join(project_root, "scripts"))

from _common import query_session, IM_BASE, ACCESS_KEY

session_id = "2d779cb1-2c3d-43b0-b69e-6beb62d2110d"

print("=" * 60)
print("查询 LibTV 会话状态")
print("=" * 60)
print(f"Session ID: {session_id}")
print()

# 查询会话
data = query_session(session_id)
messages = data.get("messages", [])
print(f"总消息数: {len(messages)}")
print()

# 显示最后10条消息
for i, msg in enumerate(messages[-15:]):
    role = msg.get("role", "")
    content = msg.get("content", "")
    if len(content) > 300:
        content = content[:300] + "..."
    print(f"[{i}] role={role}")
    print(f"    content: {content}")
    print()

# 提取视频URL
print("=" * 60)
print("提取视频URL")
print("=" * 60)

url_pattern = re.compile(r'https://libtv-res\.liblib\.art/[^\s"\'<>]+\.(?:mp4|mov|webm|png|jpg|jpeg|webp)')

all_urls = []
for msg in messages:
    content = msg.get("content", "")
    if not content:
        continue
    
    # 从 task_result 解析
    if msg.get("role") == "tool":
        try:
            data = json.loads(content)
            task_result = data.get("task_result", {})
            for vid in task_result.get("videos", []):
                url = vid.get("previewPath", vid.get("url", ""))
                if url:
                    print(f"[tool] 视频: {url}")
                    all_urls.append(url)
            for img in task_result.get("images", []):
                url = img.get("previewPath", "")
                if url:
                    print(f"[tool] 图片: {url}")
                    all_urls.append(url)
        except:
            pass
    
    # 从文本中提取
    found = url_pattern.findall(content)
    for url in found:
        if url not in all_urls:
            print(f"[text] URL: {url}")
            all_urls.append(url)

print()
print(f"共找到 {len(all_urls)} 个URL")

# 下载视频
if all_urls:
    output_dir = os.path.join(project_root, "assets", "lu-bu-hulaoguan", "raw", "videos")
    os.makedirs(output_dir, exist_ok=True)
    
    print()
    print("=" * 60)
    print("下载视频")
    print("=" * 60)
    
    for i, url in enumerate(all_urls):
        filename = f"shot_{i+1}_libtv_{session_id[:8]}.mp4"
        if not url.endswith('.mp4'):
            ext = url.split('.')[-1].split('?')[0]
            filename = f"shot_{i+1}_libtv_{session_id[:8]}.{ext}"
        
        filepath = os.path.join(output_dir, filename)
        print(f"[{i+1}/{len(all_urls)}] 下载: {filename}")
        
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "LibTV-Skill/1.0"})
            with urllib.request.urlopen(req, timeout=120) as resp:
                with open(filepath, "wb") as f:
                    while True:
                        chunk = resp.read(8192)
                        if not chunk:
                            break
                        f.write(chunk)
            print(f"    [OK] 保存到: {filepath}")
        except Exception as e:
            print(f"    [ERROR] {e}")
    
    print()
    print("=" * 60)
    print("下载完成!")
    print("=" * 60)
