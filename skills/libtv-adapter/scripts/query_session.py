#!/usr/bin/env python3
"""查询会话进展：GET /openapi/session/:sessionId，返回消息列表

新增功能：
- --watch: 持续监控直到生成完成
- --poll-interval: 轮询间隔（秒）
- --max-wait: 最大等待时间（秒）
- 自动超时检测
"""

import argparse
import json
import re
import sys
import os
import time

sys.path.insert(0, os.path.dirname(__file__))
from _common import query_session, build_project_url


def check_generation_status(messages: list) -> dict:
    """
    检测生成状态。
    
    Returns:
        {
            "status": "completed" / "generating" / "error" / "unknown",
            "progress": 0-100,
            "has_video": bool,
            "has_audio": bool,
            "result_urls": [str],
            "message": str
        }
    """
    result = {
        "status": "unknown",
        "progress": 0,
        "has_video": False,
        "has_audio": False,
        "result_urls": [],
        "message": "无消息记录"
    }
    
    if not messages:
        return result
    
    # 收集所有 URL
    all_urls = []
    latest_progress = 0
    latest_status = "unknown"
    
    for msg in messages:
        content = msg.get('content', '')
        role = msg.get('role', '')
        
        # 从 tool 消息解析 task_result
        if role == 'tool' and 'task_result' in content:
            try:
                data = json.loads(content)
                status = data.get('status', '')
                progress = data.get('progress_percent', 0)
                task_result = data.get('task_result', {})
                
                if status == 'completed':
                    latest_status = 'completed'
                    latest_progress = 100
                    
                    # 提取 URL
                    for img in task_result.get('images', []):
                        url = img.get('previewPath', '')
                        if url:
                            all_urls.append(url)
                            result["has_video"] = True
                    
                    for vid in task_result.get('videos', []):
                        url = vid.get('previewPath', '')
                        if url:
                            all_urls.append(url)
                            result["has_video"] = True
                    
                    for aud in task_result.get('audios', []):
                        url = aud.get('previewPath', '')
                        if url:
                            all_urls.append(url)
                            result["has_audio"] = True
                            
                elif status == 'failed' or 'error' in content.lower():
                    latest_status = 'error'
                else:
                    latest_status = 'generating'
                    latest_progress = max(latest_progress, progress)
                    
            except (json.JSONDecodeError, AttributeError):
                pass
        
        # 从 assistant 消息中提取 output URL
        if role == 'assistant' and 'output/' in content:
            matches = re.findall(
                r'https://libtv-res\.liblib\.art/output/[^\s"\'<>]+\.(?:mp4|webm|mov)',
                content
            )
            all_urls.extend(matches)
    
    # 去重
    seen = set()
    unique_urls = []
    for u in all_urls:
        if u not in seen:
            seen.add(u)
            unique_urls.append(u)
    
    result["result_urls"] = unique_urls
    result["progress"] = latest_progress
    result["status"] = latest_status
    
    if latest_status == 'completed':
        if unique_urls:
            result["message"] = f"生成完成！发现 {len(unique_urls)} 个结果"
        else:
            result["message"] = "生成完成，等待结果导出..."
    elif latest_status == 'error':
        result["message"] = "生成失败，请检查错误信息"
    elif latest_status == 'generating':
        result["message"] = f"生成中... {latest_progress}%"
    else:
        result["message"] = f"等待处理，当前消息数: {len(messages)}"
    
    return result


def wait_for_completion(
    session_id: str,
    poll_interval: int = 10,
    max_wait: int = 600,
    project_id: str = None
) -> dict:
    """
    持续监控直到生成完成或超时。
    
    Returns:
        最终状态 dict
    """
    print(f"开始监控 session: {session_id}")
    print(f"轮询间隔: {poll_interval}s, 最大等待: {max_wait}s")
    print("-" * 50)
    
    start_time = time.time()
    last_msg_count = 0
    
    while True:
        elapsed = time.time() - start_time
        
        if elapsed > max_wait:
            print(f"\n超时（{max_wait}s），停止监控")
            return {
                "status": "timeout",
                "message": f"等待超过 {max_wait} 秒",
                "elapsed_seconds": elapsed
            }
        
        try:
            data = query_session(session_id, after_seq=0)
            messages = data.get('messages', [])
            status_info = check_generation_status(messages)
            
            # 打印状态
            new_msgs = len(messages) - last_msg_count
            time_str = time.strftime("%H:%M:%S")
            print(f"[{time_str}] {status_info['message']} (+{new_msgs} 新消息)")
            last_msg_count = len(messages)
            
            if status_info['status'] == 'completed':
                print("\n" + "=" * 50)
                print("生成完成！")
                if status_info['result_urls']:
                    print(f"结果数量: {len(status_info['result_urls'])}")
                    for url in status_info['result_urls']:
                        print(f"  {url}")
                
                result = {
                    "status": "completed",
                    "elapsed_seconds": elapsed,
                    "messages_count": len(messages),
                    "result_urls": status_info['result_urls'],
                    "has_video": status_info['has_video'],
                    "has_audio": status_info['has_audio']
                }
                if project_id:
                    result["projectUrl"] = build_project_url(project_id)
                return result
            
            elif status_info['status'] == 'error':
                print("\n" + "=" * 50)
                print("生成失败！")
                return {
                    "status": "error",
                    "elapsed_seconds": elapsed,
                    "message": status_info['message']
                }
            
            # 等待
            time.sleep(poll_interval)
            
        except Exception as e:
            print(f"\n查询失败: {e}")
            print("等待后重试...")
            time.sleep(poll_interval * 2)


def main():
    parser = argparse.ArgumentParser(
        description="查询会话消息列表（会话进展）",
        epilog="""
环境变量:
  LIBTV_ACCESS_KEY  必填，Bearer 鉴权
  OPENAPI_IM_BASE 或 IM_BASE_URL  可选，默认 https://im.liblib.tv

新增参数:
  --watch          持续监控直到生成完成
  --poll-interval  轮询间隔（秒），默认 10
  --max-wait       最大等待时间（秒），默认 600（10分钟）
  --status-only    仅显示状态摘要，不显示完整消息

示例:
  # 查询当前状态
  python3 query_session.py 90f05e0c-5d08-4148-be40-e30fc7c7bedf
  
  # 持续监控直到完成
  python3 query_session.py 90f05e0c-5d08-4148-be40-e30fc7c7bedf --watch
  
  # 每 15 秒轮询，最多等待 5 分钟
  python3 query_session.py 90f05e0c-5d08-4148-be40-e30fc7c7bedf --watch --poll-interval 15 --max-wait 300
  
  # 增量查询（只看新消息）
  python3 query_session.py 90f05e0c-5d08-4148-be40-e30fc7c7bedf --after-seq 10
        """,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("session_id", help="会话 ID（由 create_session 返回）")
    parser.add_argument(
        "--after-seq",
        type=int,
        default=0,
        help="只返回 seq 大于该值的消息，用于增量拉取（默认 0）",
    )
    parser.add_argument(
        "--project-id",
        default="",
        help="项目 ID，--watch 时用于显示项目链接",
    )
    # 新增参数
    parser.add_argument(
        "--watch",
        action="store_true",
        help="持续监控直到生成完成",
    )
    parser.add_argument(
        "--poll-interval",
        type=int,
        default=10,
        help="轮询间隔（秒），默认 10",
    )
    parser.add_argument(
        "--max-wait",
        type=int,
        default=600,
        help="最大等待时间（秒），默认 600（10分钟）",
    )
        parser.add_argument(
        "--status-only",
        action="store_true",
        help="仅显示状态摘要，不显示完整消息",
    )
        help="仅显示状态摘要，不显示