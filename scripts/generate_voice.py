# -*- coding: utf-8 -*-
#!/usr/bin/env python3
"""使用 edge-tts 生成中文配音"""
import asyncio
import os
import subprocess

import edge_tts

project_root = "D:/QwenPaw/WorkSpace/dramacore"
output_dir = os.path.join(project_root, "assets", "lu-bu-hulaoguan", "raw", "audio")
os.makedirs(output_dir, exist_ok=True)

# 台词配置
DIALOGUES = [
    {
        "text": "据虎牢，战三英，戏中多少英雄事",
        "start": 0.0,
        "end": 3.0,
        "duration": 3.0
    },
    {
        "text": "画戟扫沙场",
        "start": 3.5,
        "end": 7.0,
        "duration": 3.5
    },
    {
        "text": "无双立万事",
        "start": 7.5,
        "end": 10.0,
        "duration": 2.5
    }
]

# 威武霸气的男性声音
# zh-CN-YunxiNeural - 云希（男声，年轻）
# zh-CN-YunyangNeural - 云扬（男声，新闻播报）
# 尝试用 Yunxi，声音比较有力

VOICE = "zh-CN-YunxiNeural"
RATE = "-10%"  # 稍微放慢，更沉稳
VOLUME = "+0%"
PITCH = "-5Hz"  # 降低音调，更威武

async def generate_audio():
    """生成配音音频"""
    print("=" * 60)
    print("生成中文配音")
    print("=" * 60)
    print(f"声音: {VOICE}")
    print(f"语速: {RATE}")
    print(f"音调: {PITCH}")
    print()
    
    # 完整台词文本
    full_text = "。".join([d["text"] for d in DIALOGUES])
    # 在最后加上句号
    full_text = "，" + full_text + "。"
    
    output_path = os.path.join(output_dir, "lu_bu_voice.mp3")
    
    print(f"合成台词: {full_text}")
    print(f"输出路径: {output_path}")
    print()
    
    # 使用 edge-tts 生成音频
    communicate = edge_tts.Communicate(
        full_text,
        VOICE,
        rate=RATE,
        volume=VOLUME,
        pitch=PITCH
    )
    
    await communicate.save(output_path)
    print(f"[OK] 音频已保存: {output_path}")
    
    # 检查文件
    size_kb = os.path.getsize(output_path) / 1024
    print(f"文件大小: {size_kb:.2f} KB")
    
    return output_path

def convert_to_wav(input_path, output_path):
    """转换 MP3 为 WAV（ffmpeg）"""
    cmd = [
        "ffmpeg", "-i", input_path,
        "-vn",  # 无视频
        "-acodec", "pcm_s16le",  # PCM 16bit
        "-ar", "44100",  # 采样率
        "-ac", "2",  # 双声道
        "-y",  # 覆盖
        output_path
    ]
    
    print(f"转换音频格式: {os.path.basename(input_path)} -> {os.path.basename(output_path)}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode == 0:
        print(f"[OK] 转换完成")
        return True
    else:
        print(f"[ERROR] {result.stderr[:200]}")
        return False

def merge_audio_video(video_path, audio_path, output_path):
    """合并音频到视频"""
    cmd = [
        "ffmpeg", "-i", video_path,
        "-i", audio_path,
        "-c:v", "copy",  # 复制视频流
        "-c:a", "aac",  # 音频编码
        "-b:a", "192k",  # 音频码率
        "-shortest",  # 以最短的为准
        "-y",
        output_path
    ]
    
    print(f"合并音视频...")
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode == 0:
        print(f"[OK] 合并完成: {output_path}")
        return True
    else:
        print(f"[ERROR] {result.stderr[:500]}")
        return False

async def main():
    # 1. 生成配音
    audio_path = await generate_audio()
    
    # 2. 转换格式
    wav_path = os.path.join(output_dir, "lu_bu_voice.wav")
    convert_to_wav(audio_path, wav_path)
    
    # 3. 合并到最终视频
    video_path = os.path.join(project_root, "assets", "lu-bu-hulaoguan", "assembled", "videos", "final_lu_bu_hulaoguan.mp4")
    final_path = os.path.join(project_root, "assets", "lu-bu-hulaoguan", "assembled", "videos", "final_lu_bu_hulaoguan_with_audio.mp4")
    
    print()
    print("=" * 60)
    print("合并到视频")
    print("=" * 60)
    
    if merge_audio_video(video_path, audio_path, final_path):
        size_mb = os.path.getsize(final_path) / 1024 / 1024
        print(f"\n最终视频大小: {size_mb:.2f} MB")
        print(f"最终视频路径: {final_path}")
    else:
        # 备选：直接用 MP3 合并
        print("\n尝试使用 MP3 直接合并...")
        cmd = [
            "ffmpeg", "-i", video_path,
            "-i", audio_path,
            "-c:v", "copy",
            "-c:a", "copy",
            "-shortest",
            "-y",
            final_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"[OK] 合并完成: {final_path}")
        else:
            print(f"[ERROR] {result.stderr[:500]}")
    
    print()
    print("=" * 60)
    print("完成!")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(main())
