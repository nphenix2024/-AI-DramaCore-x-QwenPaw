#!/usr/bin/env python3
"""Wan 2.7 结果下载脚本：下载平台返回的视频/图片 URL 到项目资产目录

支持项目级落档：资产统一落入 assets/<project-id>/raw/<类型>/，并自动登记到 meta.json。

用法:
  # 下载单个 URL 到项目目录（推荐）
  python wan_download.py --url "https://..." --project-id my-drama-001 --shot-id shot-001 --job-id job123 --mode i2v

  # 下载多个 URL
  python wan_download.py --urls "https://a.mp4" "https://b.png" --project-id my-drama-001

  # 传统模式（任意目录）
  python wan_download.py --url "https://..." --output-dir ./output
"""

import argparse
import json
import os
import subprocess
import sys
import urllib.request
import urllib.error


def download_file(url, filepath):
    """下载单个文件"""
    req = urllib.request.Request(url, headers={"User-Agent": "Wan27-Adapter/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            with open(filepath, "wb") as f:
                while True:
                    chunk = resp.read(8192)
                    if not chunk:
                        break
                    f.write(chunk)
        return filepath, None
    except Exception as e:
        return filepath, str(e)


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


def register_asset(project_id, rel_path, provider, mode, job_id, shot_id, remote_url, asset_type):
    """调用 asset-manager.py 登记资产"""
    project_root = os.path.join(os.path.dirname(__file__), "../../..")
    script = os.path.join(project_root, "scripts", "asset-manager.py")
    cmd = [
        sys.executable, script,
        "register",
        "--project-id", project_id,
        "--path", rel_path,
        "--platform", "wan27",
        "--provider", provider,
        "--type", asset_type,
        "--mode", mode,
        "--job-id", job_id,
        "--remote-url", remote_url,
    ]
    if shot_id:
        cmd += ["--shot-id", shot_id]
    try:
        subprocess.run(cmd, capture_output=True, text=True, cwd=project_root, check=True)
        return True, ""
    except subprocess.CalledProcessError as e:
        return False, e.stderr


def determine_asset_type(url):
    """根据 URL 后缀判断资产类型"""
    ext = os.path.splitext(url.split("?")[0])[-1].lower()
    if ext in [".mp4", ".mov", ".webm", ".avi"]:
        return "video"
    elif ext in [".png", ".jpg", ".jpeg", ".webp", ".gif"]:
        return "image"
    return "video"


def determine_dir(asset_type):
    """根据资产类型确定子目录"""
    if asset_type == "image":
        return "raw/images"
    return "raw/videos"


def main():
    parser = argparse.ArgumentParser(
        description="下载 Wan 2.7 平台生成的视频/图片到项目资产目录",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 项目级落档（推荐）
  python wan_download.py --url "https://dashscope.aliyuncs.com/...mp4" \\
    --project-id my-drama-001 --shot-id shot-001 --job-id job123 \\
    --provider dashscope --mode i2v

  # 多 URL 下载
  python wan_download.py --urls "https://a.mp4" "https://b.png" \\
    --project-id my-drama-001 --provider dashscope
        """,
    )
    parser.add_argument("--url", default="", help="单个下载 URL")
    parser.add_argument("--urls", nargs="+", default=[], help="多个下载 URL")
    parser.add_argument("--output-dir", default="", help="传统模式输出目录")
    parser.add_argument("--project-id", default="", help="项目 ID（项目级落档模式）")
    parser.add_argument("--shot-id", default="", help="关联 ShotPlan ID")
    parser.add_argument("--job-id", default="", help="平台 job_id")
    parser.add_argument("--provider", default="dashscope", help="提供商: dashscope/segmind/fal/together/openrouter")
    parser.add_argument("--mode", default="i2v", help="生成模式: t2v/i2v/r2v/videoedit/t2i")
    parser.add_argument("--filename", default="", help="自定义文件名（不含目录）")
    args = parser.parse_args()

    urls = list(args.urls)
    if args.url:
        urls.insert(0, args.url)

    if not urls:
        print(json.dumps({"error": "未提供下载 URL"}, ensure_ascii=False, indent=2), file=sys.stderr)
        sys.exit(1)

    # 确定输出目录
    if args.project_id:
        project_root = os.path.join(os.path.dirname(__file__), "../../..")
        init_project_assets(args.project_id)
    else:
        project_root = ""
        output_dir = args.output_dir or os.path.expanduser("~/Downloads/wan27_results")
        os.makedirs(output_dir, exist_ok=True)

    results = []
    errors = []
    registered = []

    for i, url in enumerate(urls, 1):
        asset_type = determine_asset_type(url)

        if args.project_id:
            subdir = determine_dir(asset_type)
            output_dir = os.path.join(project_root, "assets", args.project_id, subdir)
            os.makedirs(output_dir, exist_ok=True)

            # 自动命名
            if args.filename:
                filename = args.filename
            else:
                provider = args.provider
                mode = args.mode
                job_short = args.job_id[:8] if args.job_id else f"url{i:02d}"
                shot_part = f"_{args.shot_id}" if args.shot_id else ""
                prefix = "shot" if asset_type == "video" else "keyframe"
                ext = os.path.splitext(url.split("?")[0])[-1] or ".mp4"
                filename = f"{prefix}_{i:03d}{shot_part}_{provider}_{mode}_{job_short}{ext}"
        else:
            ext = os.path.splitext(url.split("?")[0])[-1] or ".mp4"
            filename = args.filename or f"{i:02d}{ext}"

        filepath = os.path.join(output_dir, filename)
        fp, err = download_file(url, filepath)

        if err:
            errors.append({"url": url, "file": fp, "error": err})
            continue

        results.append(fp)

        # 项目级模式：登记资产
        if args.project_id:
            rel_path = os.path.relpath(fp, os.path.join(project_root, "assets", args.project_id)).replace("\\", "/")
            ok, reg_err = register_asset(
                args.project_id, rel_path, args.provider, args.mode,
                args.job_id, args.shot_id, url, asset_type,
            )
            registered.append({"path": rel_path, "registered": ok, "error": reg_err})

    output = {
        "total": len(results),
        "downloaded": results,
    }
    if args.project_id:
        output["project_id"] = args.project_id
    if errors:
        output["errors"] = errors
    if registered:
        output["registered"] = registered

    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
