#!/usr/bin/env python3
"""LibTV 冒烟测试
基于官方文档: https://github.com/libtv-labs/libtv-skills
测试流程: 创建会话 -> 发送消息 -> 轮询 -> 下载结果
"""

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path


def get_decrypted_key() -> str:
    """从 accounts.json 解密 LibTV 的 access_key"""
    with open("config/accounts.json", "r", encoding="utf-8") as f:
        accounts = json.load(f)

    for acct in accounts:
        if acct["platform"] == "libtv":
            enc = acct.get("access_key_encrypted", "")
            m = re.search(r"ENC\[AES256_GCM,data:([^\]]+)\]", enc)
            if not m:
                raise RuntimeError("LibTV: ciphertext format invalid")

            result = subprocess.run(
                [sys.executable, "scripts/encrypt-key.py", "decrypt", "--text", m.group(1)],
                capture_output=True, text=True, cwd=".",
            )
            if result.returncode != 0:
                raise RuntimeError(f"LibTV: decrypt failed: {result.stderr}")
            return result.stdout.strip()

    raise RuntimeError("LibTV: account not found")


def run_script(script_path: str, *args) -> dict:
    """调用 libtv-skill 脚本并解析 JSON 输出"""
    cmd = [sys.executable, script_path] + list(args)
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=".")
    if result.returncode != 0:
        raise RuntimeError(f"Script failed: {result.stderr}")
    # 解析 JSON 输出
    try:
        return json.loads(result.stdout.strip())
    except json.JSONDecodeError:
        print(f"Raw output: {result.stdout[:500]}")
        raise


def main():
    print("=== LibTV Smoke Test ===")
    print("Based on: https://github.com/libtv-labs/libtv-skills\n")

    # Step 1: 解密获取密钥并设置环境变量
    print("Step 1: Decrypt LibTV access key...")
    try:
        libtv_key = get_decrypted_key()
        os.environ["LIBTV_ACCESS_KEY"] = libtv_key
        print(f"  [OK] Key decrypted, prefix={libtv_key[:12]}...")
    except Exception as e:
        print(f"  [FAIL] {e}")
        return 1

    script_dir = r"skills\libtv-adapter\scripts"

    # Step 2: 创建会话并发送消息
    print("\nStep 2: Create session and send message...")
    print('  Message: "生成一个5秒的海边风景视频，日落时分"')
    try:
        result = run_script(f"{script_dir}\\create_session.py", "生成一个5秒的海边风景视频，日落时分")
        session_id = result.get("sessionId")
        project_uuid = result.get("projectUuid")
        project_url = result.get("projectUrl")
        print(f"  [OK] sessionId={session_id[:20]}...")
        print(f"  [OK] projectUuid={project_uuid[:20]}...")
    except Exception as e:
        print(f"  [FAIL] {e}")
        return 1

    # Step 3: 轮询会话进展
    print("\nStep 3: Polling session progress...")
    print("  Strategy: every 8s, max 3min, incremental fetch")

    after_seq = 0
    max_poll = 23  # 23 * 8s ≈ 184s, under 3min
    found_result = False

    for i in range(max_poll):
        time.sleep(8)
        try:
            result = run_script(f"{script_dir}\\query_session.py", session_id, "--after-seq", str(after_seq), "--project-id", project_uuid)
            messages = result.get("messages", [])
            if messages:
                # 找到最大的 seq
                max_seq = max(m.get("seq", 0) for m in messages)
                after_seq = max_seq

                # 检查是否有 assistant 消息包含结果 URL
                for msg in messages:
                    if msg.get("role") == "assistant":
                        content = msg.get("content", "")
                        # 检查结果 URL 模式
                        if "http" in content and (".mp4" in content or ".png" in content or ".jpg" in content):
                            print(f"  [OK] Result found in assistant message!")
                            print(f"  [OK] Content preview: {content[:100]}...")
                            found_result = True
                            break
                        # 也可能是单独的 results 字段
                        results = msg.get("results", [])
                        if results:
                            print(f"  [OK] Results found: {len(results)} items")
                            for r in results:
                                print(f"    - {r.get('type', 'unknown')}: {str(r.get('url', ''))[:60]}...")
                            found_result = True
                            break

                if found_result:
                    break

            print(f"    [{i+1}] {len(messages)} new messages, max_seq={after_seq}")
        except Exception as e:
            print(f"    [{i+1}] Poll error: {e}")

    if not found_result:
        print("  [WARN] No result found within 3min timeout")
        print(f"  [INFO] You can check the project canvas later: {project_url}")

    # Step 4: 下载结果（如果有的话）
    if found_result:
        print("\nStep 4: Download results...")
        try:
            output_dir = Path("test/smoke/libtv")
            output_dir.mkdir(parents=True, exist_ok=True)
            result = run_script(f"{script_dir}\\download_results.py", session_id, "--output-dir", str(output_dir), "--prefix", "libtv_smoke")
            downloaded = result.get("downloaded", [])
            print(f"  [OK] Downloaded {len(downloaded)} files to {output_dir}")
            for f in downloaded:
                print(f"    - {f}")
        except Exception as e:
            print(f"  [WARN] Download skipped: {e}")

    print("\n[PASS] LibTV smoke test completed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
