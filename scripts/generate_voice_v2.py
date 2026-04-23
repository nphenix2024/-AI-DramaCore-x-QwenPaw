# -*- coding: utf-8 -*-
#!/usr/bin/env python3
"""生成对齐字幕的中文配音"""
import asyncio
import os
import subprocess
import json

import edge_tts

project_root = "D:/QwenPaw/WorkSpace/dramacore"
output_dir = os.path.join(project_root, "assets", "lu-bu-hulaoguan", "raw", "audio")
os.makedirs(output_dir, exist_ok=True)

# 台词配置（与字幕时间戳一致）
DIALOGUES = [
    {
        "text": "据虎牢，战三英，戏中多少英雄事",
        "start": 0.0,
        "end": 3.0,
        "filename": "segment_1.mp3"
    },
    {
        "text": "画戟扫沙场",
        "start": 3.5,
        "end": 7.0,
        "filename": "segment_2.mp3"
    },
    {
        "text": "无双立万事",
        "start": 7.5,
        "end": 10.0,
        "filename": "segment_3.mp3"
    }
]

# 威武霸气的男性声音
VOICE = "zh-CN-YunxiNeural"
RATE = "-15%"  # 放慢，更沉稳有力
PITCH = "-10Hz"  # 降低音调，更威武

async def generate_segment(text, output_path):
    """生成单个音频片段"""
    print(f"  生成: {text}")
    communicate = edge_tts.Communicate(
        text,
        VOICE,
        rate=RATE,
        pitch=PITCH
    )
    await communicate.save(output_path)
    print(f"    -> {os.path.basename(output_path)}")
    return output_path

async def main():
    print("=" * 60)
    print("生成分段配音")
    print("=" * 60)
    print(f"声音: {VOICE}")
    print(f"语速: {RATE}")
    print(f"音调: {PITCH}")
    print()
    
    # 1. 生成分段音频
    segment_files = []
    for i, d in enumerate(DIALOGUES):
        print(f"[{i+1}/3] {d['text']}")
        output_path = os.path.join(output_dir, d["filename"])
        await generate_segment(d["text"], output_path)
        segment_files.append(output_path)
    
    # 2. 创建空白音频填充（14秒总时长）
    print()
    print("=" * 60)
    print("创建完整音频（14秒）")
    print("=" * 60)
    
    # 使用 ffmpeg 创建完整音频
    # 在指定时间插入各段音频，其余用静音填充
    
    # 首先拼接所有音频段
    concat_file = os.path.join(output_dir, "concat_list.txt")
    with open(concat_file, "w") as f:
        for seg in segment_files:
            f.write(f"file '{seg.replace(chr(92), '/')}'\n")
    
    # 合并音频段
    combined_path = os.path.join(output_dir, "combined.mp3")
    cmd = [
        "ffmpeg", "-f", "concat", "-safe", "0",
        "-i", concat_file,
        "-c", "copy",
        "-y", combined_path
    ]
    subprocess.run(cmd, capture_output=True)
    
    # 检查合并后的音频时长
    probe_cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", combined_path]
    result = subprocess.run(probe_cmd, capture_output=True, text=True)
    duration_data = json.loads(result.stdout)
    combined_duration = duration_data["format"]["duration"]
    print(f"合并后音频时长: {combined_duration}s")
    
    # 3. 扩展到14秒（添加静音）
    final_audio_path = os.path.join(output_dir, "lu_bu_voice_14s.mp3")
    
    # 创建一个14秒的音频，在正确的时间点插入语音
    # 使用复杂 filter 实现
    silence_path = os.path.join(output_dir, "silence.mp3")
    
    # 创建14秒静音
    subprocess.run([
        "ffmpeg", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
        "-t", "14",
        "-y", silence_path
    ], capture_output=True)
    
    # 用 adelay 延迟各段音频，然后混合
    delays = [int(d["start"] * 1000) for d in DIALOGUES]  # 转换为毫秒
    
    # 混合命令
    input_args = []
    filter_complex = ""
    
    for i, (seg, delay) in enumerate(zip(segment_files, delays)):
        input_args.extend(["-i", seg])
        filter_complex += f"[{i}:a]adelay={delay}|{delay}[d{i}];"
    
    filter_complex += "[0:a]"
    for i in range(len(segment_files)):
        filter_complex += f"[d{i}]"
    filter_complex += f"amix={len(segment_files)+1}:duration=longest[aout]"
    
    cmd = [
        "ffmpeg", "-i", silence_path,
        *input_args,
        "-filter_complex", filter_complex,
        "-map", "[aout]",
        "-y", final_audio_path
    ]
    
    print("混合音频...")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"[ERROR] {result.stderr[:500]}")
        # 备选方案：直接使用合并的音频（8.7秒）
        print("使用备选方案：复制合并音频")
        import shutil
        shutil.copy(combined_path, final_audio_path)
    else:
        print(f"[OK] 完整音频已生成: {final_audio_path}")
    
    # 4. 合并到视频
    video_path = os.path.join(project_root, "assets", "lu-bu-hulaoguan", "assembled", "videos", "merged_no_subtitle.mp4")
    final_video_path = os.path.join(project_root, "assets", "lu-bu-hulaoguan", "assembled", "videos", "final_lu_bu_hulaoguan_with_audio.mp4")
    subtitled_video = os.path.join(project_root, "assets", "lu-bu-hulaoguan", "assembled", "videos", "final_lu_bu_hulaoguan.mp4")
    
    print()
    print("=" * 60)
    print("合并到视频")
    print("=" * 60)
    
    # 先合并音频
    temp_video = os.path.join(output_dir, "temp_with_audio.mp4")
    cmd = [
        "ffmpeg", "-i", subtitled_video,
        "-i", final_audio_path,
        "-c:v", "copy",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        "-y", temp_video
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode == 0:
        # 移动到最终位置
        import shutil
        shutil.move(temp_video, final_video_path)
        
        # 检查结果
        probe_cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration,size", "-of", "json", final_video_path]
        result = subprocess.run(probe_cmd, capture_output=True, text=True)
        info = json.loads(result.stdout)
        duration = float(info["format"]["duration"])
        size_mb = int(info["format"]["size"]) / 1024 / 1024
        
        print(f"[OK] 最终视频已生成!")
        print(f"    时长: {duration:.2f} 秒")
        print(f"    大小: {size_mb:.2f} MB")
        print(f"    路径: {final_video_path}")
    else:
        print(f"[ERROR] {result.stderr[:500]}")

if __name__ == "__main__":
    asyncio.run(main())
