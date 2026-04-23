#!/usr/bin/env python3
"""
AI-DramaCore 通用 JSON 工具脚本
提供实体读写、版本管理、历史记录和状态校验功能
"""

import json
import os
import re
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

import yaml


def now_iso() -> str:
    """返回当前时间的 ISO 8601 格式字符串（带时区）"""
    return datetime.now(timezone(timedelta(hours=8))).isoformat()


from datetime import timedelta


def load_json(path: str | Path) -> Any:
    """读取 JSON 文件，如不存在返回 None"""
    p = Path(path)
    if not p.exists():
        return None
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: str | Path, data: Any, indent: int = 2) -> None:
    """保存数据到 JSON 文件，自动创建父目录"""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=indent)
        f.write("\n")


_MD_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n(.*)$", re.DOTALL)


def load_md(path: str | Path) -> dict | None:
    """
    读取 Markdown 文件，提取 YAML frontmatter 和 Markdown 正文。
    返回 {"frontmatter": dict, "body": str}，如不存在返回 None。
    """
    p = Path(path)
    if not p.exists():
        return None
    with open(p, "r", encoding="utf-8") as f:
        content = f.read()
    m = _MD_FRONTMATTER_RE.match(content)
    if not m:
        raise ValueError(f"文件 {path} 不符合 YAML frontmatter + Markdown 正文格式")
    frontmatter = yaml.safe_load(m.group(1))
    body = m.group(2).strip()
    return {"frontmatter": frontmatter, "body": body}


def save_md(path: str | Path, frontmatter: dict, body: str = "") -> None:
    """保存为 Markdown 文件（YAML frontmatter + Markdown 正文），自动创建父目录"""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    yaml_str = yaml.safe_dump(frontmatter, allow_unicode=True, sort_keys=False)
    with open(p, "w", encoding="utf-8") as f:
        f.write("---\n")
        f.write(yaml_str)
        f.write("---\n")
        if body:
            f.write(body)
            if not body.endswith("\n"):
                f.write("\n")


def update_entity(
    entity: dict,
    updates: dict,
    operator: str = "system",
    comment: str = "",
    status_transition: dict | None = None,
) -> dict:
    """
    更新实体字段，自动处理 version 和 history（通用版本，适用于 JSON 和 Markdown）

    Args:
        entity: 原始实体字典
        updates: 要更新的字段字典
        operator: 操作者名称
        comment: 变更说明
        status_transition: 状态流转规则 {当前状态: [允许的目标状态]}

    Returns:
        更新后的实体字典

    Raises:
        ValueError: 状态流转不合法时抛出
    """
    if not isinstance(entity, dict):
        raise TypeError("entity 必须是字典")

    # 深拷贝避免修改原始对象
    updated = json.loads(json.dumps(entity))

    # 状态校验
    if status_transition and "status" in updates:
        current_status = updated.get("status")
        new_status = updates["status"]
        allowed = status_transition.get(current_status, [])
        if new_status not in allowed and current_status != new_status:
            raise ValueError(
                f"状态流转不合法: {current_status} -> {new_status}, "
                f"允许的目标状态: {allowed}"
            )

    # 记录变更字段
    fields_changed = []
    for key, value in updates.items():
        if key not in updated or updated[key] != value:
            fields_changed.append(key)
        updated[key] = value

    if not fields_changed:
        return updated

    # 更新版本号和时间戳
    updated["version"] = updated.get("version", 0) + 1
    updated["updated_at"] = now_iso()
    updated["updated_by"] = operator

    # 追加历史记录
    history_item = {
        "version": updated["version"],
        "timestamp": now_iso(),
        "operator": operator,
        "action": "修改",
        "fields_changed": fields_changed,
        "comment": comment,
    }
    if "history" not in updated:
        updated["history"] = []
    updated["history"].append(history_item)

    return updated


def update_md_entity(
    md_path: str | Path,
    frontmatter_updates: dict,
    body_updates: str | None = None,
    operator: str = "system",
    comment: str = "",
    status_transition: dict | None = None,
) -> dict:
    """
    更新 Markdown 实体文件（YAML frontmatter + Markdown 正文）。
    自动处理 version 和 history，保存回文件。

    Args:
        md_path: Markdown 文件路径
        frontmatter_updates: 要更新的 frontmatter 字段
        body_updates: 如提供，替换 Markdown 正文
        operator: 操作者名称
        comment: 变更说明
        status_transition: 状态流转规则

    Returns:
        更新后的 {"frontmatter": dict, "body": str}
    """
    data = load_md(md_path)
    if data is None:
        raise FileNotFoundError(f"文件不存在: {md_path}")

    frontmatter = data["frontmatter"]
    body = data["body"]

    # 使用通用 update_entity 更新 frontmatter
    updated_frontmatter = update_entity(
        frontmatter,
        frontmatter_updates,
        operator=operator,
        comment=comment,
        status_transition=status_transition,
    )

    # 如提供了正文更新，直接替换
    if body_updates is not None:
        body = body_updates

    save_md(md_path, updated_frontmatter, body)
    return {"frontmatter": updated_frontmatter, "body": body}


def validate_entity(entity: dict, required_fields: list[str]) -> list[str]:
    """
    校验实体必填字段

    Returns:
        缺失字段列表，空列表表示校验通过
    """
    missing = []
    for field in required_fields:
        if field not in entity or entity[field] is None or entity[field] == "":
            missing.append(field)
    return missing


def main():
    """命令行入口：测试 JSON 和 Markdown 实体功能"""
    print("=== json-utils.py 自测 ===")

    # 测试 update_entity
    entity = {
        "id": "task_test001",
        "status": "draft",
        "version": 1,
        "genre": "家庭伦理",
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "created_by": "system",
        "updated_by": "system",
        "history": [],
    }

    status_rules = {
        "draft": ["consistency_checking", "reviewing"],
        "consistency_checking": ["reviewing", "draft"],
        "reviewing": ["approved", "draft"],
        "approved": ["draft"],
    }

    try:
        updated = update_entity(
            entity,
            {"status": "reviewing", "genre": "都市情感"},
            operator="编剧小王",
            comment="根据导演反馈调整题材方向",
            status_transition=status_rules,
        )
        print(f"版本号: {updated['version']} (期望: 2)")
        print(f"history 长度: {len(updated['history'])} (期望: 1)")
        assert updated["version"] == 2
        assert len(updated["history"]) == 1
        print("[PASS] update_entity 测试通过")
    except Exception as e:
        print(f"[FAIL] update_entity 测试失败: {e}")
        sys.exit(1)

    # 测试状态流转不合法
    try:
        update_entity(
            updated,
            {"status": "completed"},  # 不合法状态
            status_transition=status_rules,
        )
        print("[FAIL] 状态校验测试失败: 应抛出 ValueError")
        sys.exit(1)
    except ValueError:
        print("[PASS] 状态校验测试通过（正确拦截不合法流转）")

    # 测试 validate_entity
    missing = validate_entity(updated, ["id", "status", "version", "missing_field"])
    assert "missing_field" in missing
    print("[PASS] validate_entity 测试通过")

    # 测试 Markdown 读写
    print("\n--- Markdown 测试 ---")
    import tempfile
    import os as os_mod

    test_md = tempfile.mktemp(suffix=".md")
    test_frontmatter = {
        "id": "scene_test001",
        "status": "draft",
        "version": 1,
        "location": "林家豪宅客厅",
    }
    test_body = "# 测试场次\n\n这是正文内容。\n"

    try:
        save_md(test_md, test_frontmatter, test_body)
        loaded = load_md(test_md)
        assert loaded["frontmatter"]["id"] == "scene_test001"
        assert loaded["frontmatter"]["location"] == "林家豪宅客厅"
        assert "测试场次" in loaded["body"]
        print("[PASS] load_md / save_md 测试通过")

        # 测试 update_md_entity
        updated_md = update_md_entity(
            test_md,
            {"status": "reviewing"},
            operator="导演老张",
            comment="提交审阅",
            status_transition=status_rules,
        )
        assert updated_md["frontmatter"]["version"] == 2
        assert updated_md["frontmatter"]["status"] == "reviewing"
        assert len(updated_md["frontmatter"]["history"]) == 1
        print("[PASS] update_md_entity 测试通过")
    except Exception as e:
        print(f"[FAIL] Markdown 测试失败: {e}")
        sys.exit(1)
    finally:
        if os_mod.path.exists(test_md):
            os_mod.remove(test_md)

    print("\n全部测试通过")


if __name__ == "__main__":
    main()
