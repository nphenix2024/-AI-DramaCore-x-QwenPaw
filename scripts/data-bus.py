#!/usr/bin/env python3
"""AI-DramaCore 数据总线脚本

统一管理所有 Skill 产出物的读写路径，下游 Skill 在默认位置自动发现上游产物。

用法:
  # 获取实体类型的默认路径
  python data-bus.py path <project-id> <entity-type>

  # 读取实体内容
  python data-bus.py read <project-id> <entity-type>

  # 列出项目下所有存在的产物
  python data-bus.py list <project-id>

  # 检查产物是否存在及状态
  python data-bus.py check <project-id> <entity-type> [--require-status approved]

  # 批量检查某 Skill 的上游依赖
  python data-bus.py check-deps <project-id> <skill-name>
"""

import argparse
import json
import os
import re
import sys

# 项目根目录（脚本位于 scripts/ 下）
PROJECT_ROOT = os.path.join(os.path.dirname(__file__), "..")


# 实体类型 → 默认路径模板（相对于项目根）
ENTITY_PATH_MAP = {
    # 创作链路实体（Markdown）
    "creative_task": "data/projects/{project_id}/creative-task.md",
    "topic_options": "data/projects/{project_id}/topic-options.md",
    "characters": "data/projects/{project_id}/characters.md",
    "world_settings": "data/projects/{project_id}/world-settings.md",
    "episodes": "data/projects/{project_id}/episodes.md",
    "scenes": "data/projects/{project_id}/scenes.md",
    "consistency_reports": "data/projects/{project_id}/consistency-reports.md",
    "review_history": "data/projects/{project_id}/review-history.md",
    # 机器处理实体
    "shot_plans": "data/projects/{project_id}/shot-plans.json",
    "image_assets": "data/projects/{project_id}/image-assets.md",
    "dialogue_segments": "data/projects/{project_id}/dialogue-segments.md",
    "media_generation_jobs": "data/projects/{project_id}/media-generation-jobs.json",
    "project_links": "data/projects/{project_id}/project-links.json",
    "project_meta": "data/projects/{project_id}/meta.json",
    "pipeline_config": "data/projects/{project_id}/pipeline-config.json",
    # 二进制资产
    "asset_manifest": "assets/{project_id}/meta.json",
    "source_images": "assets/{project_id}/source/images",
    "raw_images": "assets/{project_id}/raw/images",
    "raw_videos": "assets/{project_id}/raw/videos",
    "assembled_videos": "assets/{project_id}/assembled/videos",
    "subtitles": "assets/{project_id}/subtitles",
}


# Skill 上游依赖定义
SKILL_DEPS = {
    "shot-planning": {
        "required": ["scenes", "episodes", "characters"],
        "optional": ["creative_task", "pipeline_config"],
    },
    "image-generation": {
        "required": ["shot_plans", "characters", "world_settings"],
        "optional": ["creative_task"],
    },
    "dialogue-prep": {
        "required": ["scenes", "shot_plans"],
        "optional": [],
    },
    "libtv-adapter": {
        "required": ["shot_plans", "image_assets", "dialogue_segments"],
        "optional": ["source_images", "pipeline_config"],
    },
    "wan27-adapter": {
        "required": ["shot_plans", "image_assets", "dialogue_segments"],
        "optional": ["source_images", "pipeline_config"],
    },
    "video-assembler": {
        "required": ["raw_videos", "subtitles"],
        "optional": [],
    },
}


def resolve_path(project_id: str, entity_type: str) -> str:
    """解析实体类型的默认绝对路径"""
    template = ENTITY_PATH_MAP.get(entity_type)
    if not template:
        raise ValueError(f"未知实体类型: {entity_type}")
    rel = template.format(project_id=project_id)
    return os.path.abspath(os.path.join(PROJECT_ROOT, rel))


def _extract_status_from_frontmatter(content: str) -> str:
    """从 Markdown YAML frontmatter 中提取 status 字段"""
    if not content.startswith("---"):
        return ""
    try:
        # 找到第二个 ---
        end = content.find("\n---", 3)
        if end < 0:
            return ""
        fm = content[3:end].strip()
        # 简单解析 status 行
        m = re.search(r'^status:\s*(\S+)', fm, re.MULTILINE)
        if m:
            return m.group(1).strip().strip('"').strip("'")
    except Exception:
        pass
    return ""


def _extract_status_from_json(content: str) -> str:
    """从 JSON 中提取 status 字段（支持对象或对象数组）"""
    try:
        data = json.loads(content)
        if isinstance(data, dict):
            return data.get("status", "")
        elif isinstance(data, list) and len(data) > 0:
            # 取第一个对象的状态，或检查是否全部一致
            statuses = {item.get("status", "") for item in data if isinstance(item, dict)}
            if len(statuses) == 1:
                return statuses.pop()
            return list(statuses)[0] if statuses else ""
    except Exception:
        pass
    return ""


def get_entity_status(path: str) -> str:
    """读取文件并提取 status"""
    if not os.path.isfile(path):
        return "missing"
    try:
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception:
        return "unreadable"

    if path.endswith(".md"):
        status = _extract_status_from_frontmatter(content)
    elif path.endswith(".json"):
        status = _extract_status_from_json(content)
    else:
        status = ""

    return status or "unknown"


def cmd_path(args):
    """输出实体类型的默认绝对路径"""
    path = resolve_path(args.project_id, args.entity_type)
    print(path)


def cmd_read(args):
    """读取实体内容并输出"""
    path = resolve_path(args.project_id, args.entity_type)
    if not os.path.isfile(path):
        print(json.dumps({"error": "文件不存在", "path": path}, ensure_ascii=False), file=sys.stderr)
        sys.exit(1)
    with open(path, "r", encoding="utf-8") as f:
        print(f.read())


def cmd_list(args):
    """列出项目下所有存在的产物"""
    results = []
    for entity_type in ENTITY_PATH_MAP:
        path = resolve_path(args.project_id, entity_type)
        exists = os.path.exists(path)
        item = {"entity_type": entity_type, "path": path, "exists": exists}
        if exists and os.path.isfile(path):
            item["status"] = get_entity_status(path)
            item["size"] = os.path.getsize(path)
        elif exists and os.path.isdir(path):
            item["file_count"] = len([n for n in os.listdir(path) if os.path.isfile(os.path.join(path, n))])
        results.append(item)

    print(json.dumps({
        "project_id": args.project_id,
        "total_entities": len(results),
        "existing": sum(1 for r in results if r["exists"]),
        "entities": results,
    }, ensure_ascii=False, indent=2))


def cmd_check(args):
    """检查产物是否存在及状态"""
    path = resolve_path(args.project_id, args.entity_type)
    exists = os.path.exists(path)
    status = get_entity_status(path) if exists and os.path.isfile(path) else ("missing" if not exists else "dir")

    result = {
        "entity_type": args.entity_type,
        "path": path,
        "exists": exists,
        "status": status,
    }

    if args.require_status:
        result["status_ok"] = status == args.require_status
        if not result["status_ok"]:
            result["error"] = f"状态不符: 当前 '{status}', 要求 '{args.require_status}'"

    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.require_status and not result.get("status_ok"):
        sys.exit(1)


def cmd_check_deps(args):
    """批量检查某 Skill 的上游依赖"""
    skill = args.skill_name
    deps = SKILL_DEPS.get(skill)
    if not deps:
        print(json.dumps({"error": f"未知 Skill: {skill}"}, ensure_ascii=False), file=sys.stderr)
        sys.exit(1)

    checks = []
    all_ok = True

    for entity_type in deps["required"]:
        path = resolve_path(args.project_id, entity_type)
        exists = os.path.exists(path)
        status = get_entity_status(path) if exists and os.path.isfile(path) else ("missing" if not exists else "dir")
        ok = exists and status not in ("missing", "unreadable", "")
        if not ok:
            all_ok = False
        checks.append({
            "entity_type": entity_type,
            "required": True,
            "exists": exists,
            "status": status,
            "ok": ok,
        })

    for entity_type in deps["optional"]:
        path = resolve_path(args.project_id, entity_type)
        exists = os.path.exists(path)
        status = get_entity_status(path) if exists and os.path.isfile(path) else ("missing" if not exists else "dir")
        checks.append({
            "entity_type": entity_type,
            "required": False,
            "exists": exists,
            "status": status,
            "ok": True,  # 可选依赖不阻塞
        })

    print(json.dumps({
        "project_id": args.project_id,
        "skill": skill,
        "all_ready": all_ok,
        "checks": checks,
    }, ensure_ascii=False, indent=2))

    if not all_ok:
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="AI-DramaCore 数据总线：统一产物路径管理",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
实体类型列表:
  创作链路: creative_task, topic_options, characters, world_settings,
            episodes, scenes, consistency_reports, review_history
  机器处理: shot_plans, image_assets, dialogue_segments,
            media_generation_jobs, project_links, project_meta
  二进制资产: asset_manifest, source_images, raw_images, raw_videos,
              assembled_videos, subtitles

示例:
  # 获取 scenes 的默认路径
  python data-bus.py path my-drama scenes

  # 检查 shot_plans 是否存在且状态为 approved
  python data-bus.py check my-drama shot_plans --require-status approved

  # 检查 image-generation 的所有上游依赖是否就绪
  python data-bus.py check-deps my-drama image-generation
        """,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # path
    p_path = sub.add_parser("path", help="获取实体类型的默认绝对路径")
    p_path.add_argument("project_id", help="项目 ID")
    p_path.add_argument("entity_type", help="实体类型")
    p_path.set_defaults(func=cmd_path)

    # read
    p_read = sub.add_parser("read", help="读取实体内容")
    p_read.add_argument("project_id", help="项目 ID")
    p_read.add_argument("entity_type", help="实体类型")
    p_read.set_defaults(func=cmd_read)

    # list
    p_list = sub.add_parser("list", help="列出项目下所有产物")
    p_list.add_argument("project_id", help="项目 ID")
    p_list.set_defaults(func=cmd_list)

    # check
    p_check = sub.add_parser("check", help="检查产物是否存在及状态")
    p_check.add_argument("project_id", help="项目 ID")
    p_check.add_argument("entity_type", help="实体类型")
    p_check.add_argument("--require-status", default="", help="要求的状态值")
    p_check.set_defaults(func=cmd_check)

    # check-deps
    p_deps = sub.add_parser("check-deps", help="批量检查 Skill 的上游依赖")
    p_deps.add_argument("project_id", help="项目 ID")
    p_deps.add_argument("skill_name", help="Skill 名称", choices=list(SKILL_DEPS.keys()))
    p_deps.set_defaults(func=cmd_check_deps)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
