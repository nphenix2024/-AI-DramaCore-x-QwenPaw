#!/usr/bin/env python3
"""创建会话 / 向会话发送消息（生图、生视频等）：POST /openapi/session

新增功能：
- --new-session: 强制创建新会话
- --duration: 视频时长
- --voice: 配音音色
- --ref-image: 参考图 URL
- --mode: 生成模式
"""

import argparse
import json
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from _common import create_session, build_project_url


def build_video_prompt(
    message: str,
    duration: int = 5,
    voice: str = None,
    ref_image: str = None,
    mode: str = "text2video"
) -> str:
    """
    构建视频生成提示词，自动添加关键参数约束。
    
    Args:
        message: 原始消息
        duration: 视频时长（秒）
        voice: 配音音色 (male/female/neutral)
        ref_image: 参考图 URL
        mode: 生成模式 (text2video/singleImage2video)
    
    Returns:
        增强后的提示词
    """
    # 关键约束词
    constraints = []
    
    # 1. 明确时长（这是最重要的约束）
    if duration and duration != 5:
        constraints.append(f"【关键】视频时长必须为 {duration} 秒，不是默认的 5 秒！")
    
    # 2. 参考图约束
    if ref_image:
        constraints.append(f"【必须】使用参考图：{ref_image}")
        constraints.append("【必须】角色外观必须与参考图完全一致！")
        if mode == "text2video":
            mode = "singleImage2video"  # 自动切换模式
    
    # 3. 配音约束
    voice_descriptions = {
        "male": "男性配音，沉稳有力，霸气威严",
        "female": "女性配音，清脆悦耳",
        "neutral": "中性配音"
    }
    if voice and voice != "neutral":
        constraints.append(f"【必须】配音使用 {voice_descriptions.get(voice, voice)} 音色")
    
    # 4. 生成模式
    if mode == "singleImage2video" and ref_image:
        constraints.append(f"【必须】使用 singleImage2video 模式（modeType=singleImage2video）")
        constraints.append(f"【必须】imageList=[{ref_image}]")
        constraints.append(f"【必须】resolution=720p, ratio=16:9, duration={duration or 10}")
    
    # 构建增强提示词
    if constraints:
        constraint_text = "\n".join([f"{i+1}. {c}" for i, c in enumerate(constraints)])
        enhanced = f"""{message}

【重要约束，请务必遵守】：
{constraint_text}
"""
        return enhanced
    
    return message


def main():
    parser = argparse.ArgumentParser(
        description="创建会话或向已有会话发送消息（用于生图、生视频）",
        epilog="""
环境变量:
  LIBTV_ACCESS_KEY  必填，Bearer 鉴权
  OPENAPI_IM_BASE 或 IM_BASE_URL  可选，默认 https://im.liblib.tv

新增参数:
  --new-session   强制创建新会话，不使用已有会话
  --duration      视频时长（秒），默认 5 秒
  --voice         配音音色: male/female/neutral
  --ref-image     参考图 OSS URL（自动使用 singleImage2video 模式）
  --mode          生成模式: text2video/singleImage2video

示例:
  # 创建新会话并发送消息
  python3 create_session.py "生成一个三国题材视频"

  # 强制创建新会话
  python3 create_session.py "生成10秒视频" --new-session

  # 指定时长和配音
  python3 create_session.py "吕布虎牢关" --duration 10 --voice male

  # 使用参考图（自动切换到 singleImage2video 模式）
  python3 create_session.py "角色与参考图一致" --ref-image "https://libtv-res.liblib.art/..."

  # 组合使用
  python3 create_session.py "吕布虎牢关天下无双" --duration 10 --voice male --ref-image "https://..."

  # 向已有会话发送消息
  python3 create_session.py "再生成一张" --session-id xxx
        """,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "message",
        nargs="?",
        default="",
        help="要发送的消息内容（生图/生视频描述等），不传则不调用 SendMessage",
    )
    parser.add_argument(
        "--session-id",
        default="",
        help="已有会话 ID，不传则创建新会话或返回已有默认会话",
    )
    # 新增参数
    parser.add_argument(
        "--new-session",
        action="store_true",
        help="强制创建新会话，不使用已有会话",
    )
    parser.add_argument(
        "--duration",
        type=int,
        default=5,
        help="视频时长（秒），默认 5 秒",
    )
    parser.add_argument(
        "--voice",
        choices=["male", "female", "neutral"],
        default="neutral",
        help="配音音色，默认 neutral",
    )
    parser.add_argument(
        "--ref-image",
        default="",
        help="参考图 OSS URL，将自动使用 singleImage2video 模式",
    )
    parser.add_argument(
        "--mode",
        choices=["text2video", "singleImage2video"],
        default="text2video",
        help="生成模式，默认 text2video",
    )
    
    args = parser.parse_args()

    # 构建增强提示词
    message = args.message
    if message and (args.duration or args.voice or args.ref_image):
        message = build_video_prompt(
            message,
            duration=args.duration,
            voice=args.voice,
            ref_image=args.ref_image,
            mode=args.mode
        )
    
    # 强制创建新会话时传入空 session_id
    session_id = "" if args.new_session else args.session_id
    
    # 创建会话/发送消息
    data = create_session(session_id=session_id, message=message)
    project_uuid = data.get("projectUuid", "")
    session_id = data.get("sessionId", "")

    if not session_id:
        print("错误：未返回 sessionId", file=sys.stderr)
        sys.exit(1)

    project_url = build_project_url(project_uuid)
    out = {
        "projectUuid": project_uuid,
        "sessionId": session_id,
        "projectUrl": project_url,
    }
    
    # 记录使用的参数
    if args.duration or args.voice != "neutral" or args.ref_image:
        out["params_used"] = {
            "duration": args.duration,
            "voice": args.voice,
            "ref_image": args.ref_image,
            "mode": args.mode
        }
    
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
