# -*- coding: utf-8 -*-
#!/usr/bin/env python3
"""合并视频并烧录字幕"""
import sys
import os
import subprocess
import glob

project_root = "D:/QwenPaw/WorkSpace/dramacore"
videos_dir = os.path.join(project_root, "assets", "lu-bu-hulaoguan", "raw", "videos")
subtitles_path = os.path.join(project_root, "assets", "lu-bu-hulaoguan", "subtitles", "lu-bu-hulaoguan.srt")
output_dir = os.path.join(project_root, "assets", "lu-bu-hulaoguan", "assembled", "videos")
os.makedirs(output_dir, exist_ok=True)

# 获取所有mp4文件（按修改时间排序）
all_videos = glob.glob(os.path.join(videos_dir, "*.mp4"))
all_videos.sort(key=os.path.getmtime, reverse=True)

print("=" * 60)
print("视频文件列表（按时间排序）")
print("=" * 60)
for i, v in enumerate(all_videos[:10]):
    size_mb = os.path.getsize(v) / 1024 / 1024
    print(f"{i+1}. {os.path.basename(v)} ({size_mb:.2f} MB)")

# 选择最新的3个视频
selected_videos = all_videos[:3]
print(f"\n选择的3个视频:")
for v in selected_videos:
    print(f"  - {os.path.basename(v)}")

# 创建文件列表
concat_list = os.path.join(videos_dir, "concat_list.txt")
with open(concat_list, "w", encoding="utf-8") as f:
    for v in selected_videos:
        # ffmpeg concat 需要绝对路径
        abs_path = os.path.abspath(v).replace("\\", "/")
        f.write(f"file '{abs_path}'\n")

print(f"\n合并列表: {concat_list}")
print("内容:")
with open(concat_list, "r") as f:
    print(f.read())

# 合并视频
merged_path = os.path.join(output_dir, "merged_no_subtitle.mp4")
print("\n" + "=" * 60)
print("合并视频")
print("=" * 60)

cmd = [
    "ffmpeg", "-f", "concat", "-safe", "0",
    "-i", concat_list,
    "-c", "copy",
    "-y", merged_path
]
print(f"执行: {' '.join(cmd)}")

result = subprocess.run(cmd, capture_output=True, text=True)
if result.returncode != 0:
    print(f"[ERROR] {result.stderr}")
else:
    print(f"[OK] 合并完成: {merged_path}")
    size_mb = os.path.getsize(merged_path) / 1024 / 1024
    print(f"文件大小: {size_mb:.2f} MB")

# 烧录字幕
print("\n" + "=" * 60)
print("烧录字幕")
print("=" * 60)

final_path = os.path.join(output_dir, "final_lu_bu_hulaoguan.mp4")

cmd = [
    "ffmpeg", "-i", merged_path,
    "-vf", f"subtitles='{subtitles_path}':force_style='FontName=Microsoft YaHei,FontSize=24,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=2,Shadow=0,Alignment=2,MarginV=30'",
    "-c:a", "copy",
    "-y", final_path
]
print(f"执行: {' '.join(cmd)}")

result = subprocess.run(cmd, capture_output=True, text=True)
if result.returncode != 0:
    print(f"[ERROR] {result.stderr[:500]}")
    # 尝试其他字幕格式
    print("\n尝试SRT直接烧录...")
    cmd = [
        "ffmpeg", "-i", merged_path,
        "-vf", f"subtitles={subtitles_path}",
        "-c:a", "copy",
        "-y", final_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"[ERROR] {result.stderr[:500]}")
    else:
        print(f"[OK] 字幕烧录完成: {final_path}")
else:
    print(f"[OK] 字幕烧录完成: {final_path}")

# 检查最终文件
if os.path.exists(final_path):
    size_mb = os.path.getsize(final_path) / 1024 / 1024
    print(f"\n最终文件大小: {size_mb:.2f} MB")
    print(f"最终文件路径: {final_path}")

print("\n" + "=" * 60)
print("完成!")
print("=" * 60)
