#!/usr/bin/env python3
"""AI-DramaCore 项目级资产清单管理脚本

统一入口：初始化项目资产目录、登记资产、查询清单、溯源链路。
所有平台产物（Wan 2.7 / LibTV）统一落档到项目目录，通过 meta.json 记录来源。

用法:
  # 初始化项目资产目录
  python asset-manager.py init <project-id>

  # 登记一个资产
  python asset-manager.py register --project-id <pid> --path <rel-path> --platform <p> [...]

  # 列出项目所有资产
  python asset-manager.py list <project-id>

  # 按 shot_id 查询资产
  python asset-manager.py query <project-id> --shot-id <sid>
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone


# 资产根目录：可通过环境变量覆盖，默认相对于项目根
DEFAULT_ASSETS_ROOT = os.environ.get("DRAMACORE_ASSETS_ROOT", "./assets")


def _project_dir(project_id: str) -> str:
    """获取项目资产目录绝对路径"""
    root = os.path.abspath(DEFAULT_ASSETS_ROOT)
    return os.path.join(root, project_id)


def _meta_path(project_id: str) -> str:
    return os.path.join(_project_dir(project_id), "meta.json")


def _load_meta(project_id: str) -> dict:
    path = _meta_path(project_id)
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def _save_meta(project_id: str, meta: dict):
    path = _meta_path(project_id)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat()


def cmd_init(args):
    """初始化项目资产目录树和空的 meta.json"""
    project_id = args.project_id
    proj_dir = _project_dir(project_id)

    subdirs = [
        "source/images",
        "source/audio",
        "raw/images",
        "raw/videos",
        "assembled/videos",
        "subtitles",
    ]

    for sub in subdirs:
        os.makedirs(os.path.join(proj_dir, sub), exist_ok=True)

    meta = {
        "project_id": project_id,
        "version": "1.0.0",
        "created_at": _now(),
        "updated_at": _now(),
        "assets": [],
        "provenance_chain": {},
    }
    _save_meta(project_id, meta)

    print(json.dumps({
        "status": "ok",
        "project_id": project_id,
        "project_dir": proj_dir,
        "message": f"项目资产目录已初始化：{proj_dir}",
    }, ensure_ascii=False, indent=2))


def cmd_register(args):
    """登记一个资产到 meta.json"""
    project_id = args.project_id
    meta = _load_meta(project_id)
    if meta is None:
        print(json.dumps({
            "error": f"项目 {project_id} 尚未初始化，请先执行: asset-manager.py init {project_id}",
        }, ensure_ascii=False, indent=2), file=sys.stderr)
        sys.exit(1)

    # 构建资产记录
    asset = {
        "id": args.asset_id or f"asset-{len(meta['assets']) + 1:03d}",
        "path": args.path,
        "platform": args.platform,
        "type": args.type,
        "status": args.status or "completed",
        "created_at": _now(),
    }

    # 可选字段
    for field in ["provider", "mode", "job_id", "session_id", "shot_id",
                  "episode_id", "remote_url", "checksum"]:
        val = getattr(args, field, None)
        if val:
            asset[field] = val

    if args.source_images:
        asset["source_images"] = args.source_images.split(",")

    # 检查 path 对应的文件是否存在
    full_path = os.path.join(_project_dir(project_id), args.path)
    if os.path.isfile(full_path):
        asset["file_size"] = os.path.getsize(full_path)
    else:
        asset["file_exists"] = False

    meta["assets"].append(asset)
    meta["updated_at"] = _now()
    _save_meta(project_id, meta)

    print(json.dumps({
        "status": "ok",
        "project_id": project_id,
        "asset": asset,
        "total_assets": len(meta["assets"]),
    }, ensure_ascii=False, indent=2))


def cmd_list(args):
    """列出项目所有资产"""
    project_id = args.project_id
    meta = _load_meta(project_id)
    if meta is None:
        print(json.dumps({
            "error": f"项目 {project_id} 不存在",
            "assets": [],
        }, ensure_ascii=False, indent=2), file=sys.stderr)
        sys.exit(1)

    output = {
        "project_id": project_id,
        "total": len(meta["assets"]),
        "assets": meta["assets"],
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))


def cmd_query(args):
    """按条件查询资产"""
    project_id = args.project_id
    meta = _load_meta(project_id)
    if meta is None:
        print(json.dumps({
            "error": f"项目 {project_id} 不存在",
            "assets": [],
        }, ensure_ascii=False, indent=2), file=sys.stderr)
        sys.exit(1)

    filters = {}
    if args.shot_id:
        filters["shot_id"] = args.shot_id
    if args.platform:
        filters["platform"] = args.platform
    if args.type:
        filters["type"] = args.type

    results = []
    for asset in meta["assets"]:
        match = True
        for k, v in filters.items():
            if asset.get(k) != v:
                match = False
                break
        if match:
            results.append(asset)

    print(json.dumps({
        "project_id": project_id,
        "filters": filters,
        "total": len(results),
        "assets": results,
    }, ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(
        description="AI-DramaCore 项目级资产清单管理",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 初始化项目
  python asset-manager.py init my-drama-001

  # 登记 Wan 2.7 生成的视频
  python asset-manager.py register --project-id my-drama-001 \\
    --path "raw/videos/shot_001_wan27_i2v_job123.mp4" \\
    --platform wan27 --provider dashscope --type video --mode i2v \\
    --job-id job123 --shot-id shot-001 --remote-url "https://..."

  # 列出项目资产
  python asset-manager.py list my-drama-001

  # 按 shot 查询
  python asset-manager.py query my-drama-001 --shot-id shot-001
        """,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # init
    p_init = sub.add_parser("init", help="初始化项目资产目录")
    p_init.add_argument("project_id", help="项目唯一标识")
    p_init.set_defaults(func=cmd_init)

    # register
    p_reg = sub.add_parser("register", help="登记一个资产")
    p_reg.add_argument("--project-id", required=True)
    p_reg.add_argument("--path", required=True, help="相对项目目录的路径")
    p_reg.add_argument("--platform", required=True, choices=["wan27", "libtv", "mixed"])
    p_reg.add_argument("--type", required=True, choices=["image", "video", "audio", "subtitle"])
    p_reg.add_argument("--provider", default="", help="具体提供商: dashscope/segwind/fal/libtv")
    p_reg.add_argument("--mode", default="", help="生成模式: t2v/i2v/r2v/videoedit/t2i/gen")
    p_reg.add_argument("--job-id", default="", help="平台 job_id")
    p_reg.add_argument("--session-id", default="", help="平台 session_id（LibTV）")
    p_reg.add_argument("--shot-id", default="", help="关联 ShotPlan ID")
    p_reg.add_argument("--episode-id", default="", help="关联 Episode ID")
    p_reg.add_argument("--remote-url", default="", help="平台返回的远程 URL")
    p_reg.add_argument("--source-images", default="", help="上游图片路径，逗号分隔")
    p_reg.add_argument("--checksum", default="", help="文件校验和")
    p_reg.add_argument("--status", default="completed", help="资产状态")
    p_reg.add_argument("--asset-id", default="", help="自定义资产 ID")
    p_reg.set_defaults(func=cmd_register)

    # list
    p_list = sub.add_parser("list", help="列出项目所有资产")
    p_list.add_argument("project_id", help="项目唯一标识")
    p_list.set_defaults(func=cmd_list)

    # query
    p_query = sub.add_parser("query", help="按条件查询资产")
    p_query.add_argument("project_id", help="项目唯一标识")
    p_query.add_argument("--shot-id", default="", help="按 shot_id 过滤")
    p_query.add_argument("--platform", default="", choices=["wan27", "libtv", "mixed"])
    p_query.add_argument("--type", default="", choices=["image", "video", "audio", "subtitle"])
    p_query.set_defaults(func=cmd_query)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
