# -*- coding: utf-8 -*-
#!/usr/bin/env python3
"""烧录字幕到视频"""
import subprocess
import os

project_root = "D:/QwenPaw/WorkSpace/dramacore"
merged_path = os.path.join(project_root, "assets", "lu-bu-hulaoguan", "assembled", "videos", "merged_no_subtitle.mp4")
subtitles_path = os.path.join(project_root, "assets", "lu-bu-hulaoguan", "subtitles", "lu-bu-hulaoguan.srt")
final_path = os.path.join(project_root, "assets", "lu-bu-hulaoguan", "assembled", "videos", "final_lu_bu_hulaoguan.mp4")

print("=" * 60)
print("烧录字幕")
print("=" * 60)
print(f"输入视频: {merged_path}")
print(f"字幕文件: {subtitles_path}")
print(f"输出视频: {final_path}")
print()

# 读取字幕文件确认格式
with open(subtitles_path, 'r', encoding='utf-8') as f:
    subtitle_content = f.read()
print("字幕内容:")
print(subtitle_content)
print()

# 使用绝对路径（正斜杠）
merged_path_abs = os.path.abspath(merged_path).replace("\\", "/")
subtitles_path_abs = os.path.abspath(subtitles_path).replace("\\", "/")
final_path_abs = os.path.abspath(final_path).replace("\\", "/")

# 尝试不同的字幕烧录方式
methods = [
    {
        "name": "ass filter with escape",
        "cmd": [
            "ffmpeg", "-i", merged_path_abs,
            "-vf", f"subtitles=filename='{subtitles_path_abs}':force_style='FontName=Arial,FontSize=24,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=2,Shadow=0,Alignment=2,MarginV=30'",
            "-c:a", "copy",
            "-y", final_path_abs
        ]
    },
    {
        "name": "simple subtitles filter",
        "cmd": [
            "ffmpeg", "-i", merged_path_abs,
            "-vf", f"subtitles='{subtitles_path_abs}'",
            "-c:a", "copy",
            "-y", final_path_abs
        ]
    }
]

for method in methods:
    print(f"\n尝试方法: {method['name']}")
    print(f"命令: {' '.join(method['cmd'])}")
    
    result = subprocess.run(method['cmd'], capture_output=True, text=True)
    
    if result.returncode == 0:
        print(f"[OK] 成功!")
        break
    else:
        print(f"[ERROR] {result.stderr[:500]}")
        continue

# 检查结果
if os.path.exists(final_path_abs):
    size_mb = os.path.getsize(final_path_abs) / 1024 / 1024
    print(f"\n最终文件大小: {size_mb:.2f} MB")
    print(f"最终文件路径: {final_path_abs}")
else:
    print("\n烧录失败，未生成最终文件")
