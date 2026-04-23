#!/usr/bin/env python3
"""下载生成结果：从会话中提取所有图片/视频 URL 并批量下载到本地

支持两种模式：
  1. 项目级落档模式（推荐）：--project-id 指定项目，资产落入 assets/<project-id>/raw/videos/
  2. 传统模式：仅指定 --output-dir，落入任意目录

项目级模式下，下载完成后自动调用 asset-manager.py 登记资产到 meta.json。

修复：
  - 优先使用 --project-id 指定的项目名，而非 session 对应的 project_uuid
  - 新增 --auto-project 从 session 自动推断项目名
"""

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(__file__))
from _common import query_session


def extract_urls_from_messages(messages):
    """从会话消息中提取所有图片和视频结果 URL"""
    urls = []
    url_pattern = re.compile(r'https://libtv-res\.liblib\.art/[^\s"\'<>]+\.(?:png|jpg|jpeg|webp|mp4|mov|webm)')

    for msg in messages:
        content = msg.get("content", "")
        if not content or not isinstance(content, str):
            continue

        # 从 task_result 中提取（tool msg 返回的结果）
        if msg.get("role") == "tool":
            try:
                data = json.loads(content)
                task_result = data.get("task_result", {})
                for img in task_result.get("images", []):
                    preview = img.get("previewPath", "")
                    if preview:
                        urls.append(preview)
                for vid in task_result.get("videos", []):
                    preview = vid.get("previewPath", vid.get("url", ""))
                    if preview:
                        urls.append(preview)
            except (json.JSONDecodeError, AttributeError):
                pass

        # 从 assistant 文本消息中提取 URL
        if msg.get("role") == "assistant":
            found = url_pattern.findall(content)
            urls.extend(found)

    # 去重保序
    seen = set()
    unique = []
    for u in urls:
        if u not in seen:
            seen.add(u)
            unique.append(u)
    return unique


def download_file(url, filepath):
    """下载单个文件"""
    req = urllib.request.Request(url, headers={"User-Agent": "LibTV-Skill/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            with open(filepath, "wb") as f:
                while True:
                    chunk = resp.read(8192)
                    if not chunk:
                        break
                    f.write(chunk)
        return filepath, None
    except Exception as e:
        return filepath, str(e)


def register_asset(project_id, rel_path, session_id, remote_url, asset_type="video"):
    """调用 asset-manager.py 登记资产"""
    project_root = os.path.join(os.path.dirname(__file__), "../../..")
    script = os.path.join(project_root, "scripts", "asset-manager.py")
    cmd = [
        sys.executable, script,
        "register",
        "--project-id", project_id,
        "--path", rel_path,
        "--platform", "libtv",
        "--type", asset_type,
        "--session-id", session_id,
        "--remote-url", remote_url,
    ]
    try:
        subprocess.run(cmd, capture_output=True, text=True, cwd=project_root, check=True)
        return True, ""
    except subprocess.CalledProcessError as e:
        return False, e.stderr


def init_project_assets(project_id):
    """初始化项目资产目录（若不存在）"""
    project_root = os.path.join(os.path.dirname(__file__), "../../..")
    script = os.path.join(project_root, "scripts", "asset-manager.py")
    meta_path = os.path.join(project_root, "assets", project_id, "meta.json")
    if os.path.isfile(meta_path):
        return True
    cmd = [sys.executable, script, "init", project_id]
    try:
        subprocess.run(cmd, capture_output=True, text=True, cwd=project_root, check=True)
        return True
    except subprocess.CalledProcessError:
        return False


def get_project_id_from_session(session_id: str) -> str:
    """
    从 session_id 推断项目 ID。
    返回 session 对应的 projectUuid（注意这是 UUID 而非项目名）。
    """
    try:
        data = query_session(session_id)
        messages = data.get("messages", [])
        # 从第一条消息中提取 projectUuid
        for msg in messages:
            content = msg.get("content", "")
            if isinstance(content, str):
                # 尝试匹配 projectUuid
                match = re.search(r'"projectUuid"\s*:\s*"([^"]+)"', content)
                if match:
                    return match.group(1)
        return ""
    except:
        return ""


def resolve_project_id(session_id: str, project_id: str, auto_project: bool) -> str:
    """
    解析最终使用的项目 ID。
    
    优先级：
    1. 明确指定 --project-id
    2. --auto-project 时从 session 推断
    3. 返回空字符串（使用传统模式）
    """
    if project_id:
        return project_id
    
    if auto_project and session_id:
        return get_project_id_from_session(session_id)
    
    return ""


def main():
    parser = argparse.ArgumentParser(
        description="下载会话中生成的图片/视频到本地",
        epilog="""
使用方式:
  # 项目级落档模式（推荐）- 使用项目名
  python3 download_results.py SESSION_ID --project-id my-drama-001 --shot-id shot-001

  # 从 session 自动推断 project（注意：得到的是 projectUuid 而非项目名）
  python3 download_results.py SESSION_ID --auto-project

  # 传统模式：指定输出目录
  python3 download_results.py SESSION_ID --output-dir ~/Desktop/my_project

  # 直接下载指定 URL 列表
  python3 download_results.py --urls URL1 URL2 URL3 --output-dir ./output
        """,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("session_id", nargs="?", default="", help="会话 ID，自动提取该会话所有生成结果的 URL")
    parser.add_argument("--urls", nargs="+", default=[], help="直接指定要下载的 URL 列表（不需要 session_id）")
    parser.add_argument("--output-dir", default="", help="输出目录（传统模式，默认 ~/Downloads/libtv_results）")
    parser.add_argument(
        "--project-id", 
        default="", 
        help="项目 ID（项目级落档模式，资产落入 assets/<project-id>/raw/videos/）"
    )
    parser.add_argument(
        "--auto-project",
        action="store_true",
        help="从 session_id 自动推断项目 ID（注意：推断出的是 projectUuid）"
    )
    parser.add_argument("--shot-id", default="", help="关联的 ShotPlan ID（项目级模式必填）")
    parser.add_argument("--prefix", default="", help="文件名前缀")
    parser.add_argument("--workers", type=int, default=5, help="并行下载线程数（默认 5）")
    args = parser.parse_args()

    # 收集 URL
    urls = list(args.urls)
    session_id = args.session_id
    if session_id:
        data = query_session(session_id)
        messages = data.get("messages", [])
        extracted = extract_urls_from_messages(messages)
        urls.extend(extracted)

    if not urls:
        print(json.dumps({"error": "未找到可下载的图片/视频 URL", "downloaded": []}, ensure_ascii=False, indent=2))
        sys.exit(1)

    # 解析项目 ID（优先使用 --project-id）
    resolved_project_id = resolve_project_id(session_id, args.project_id, args.auto_project)
    
    # 确定输出目录
    if resolved_project_id:
        # 项目级