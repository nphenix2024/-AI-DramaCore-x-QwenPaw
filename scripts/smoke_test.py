#!/usr/bin/env python3
"""
AI-DramaCore 真实 API 冒烟测试
基于官方文档：
- DashScope 文生图: https://help.aliyun.com/zh/model-studio/text-to-image-api-reference
- DashScope 图生视频: https://help.aliyun.com/zh/model-studio/image-to-video-general-api-reference
- LibTV: https://github.com/libtv-labs/libtv-skills

测试要求: 单张图片，视频总长度不超过5秒
"""

import base64
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
import urllib.error
import ssl
from pathlib import Path


def get_decrypted_key(platform: str) -> str:
    """从 accounts.json 解密指定平台的 access_key"""
    with open("config/accounts.json", "r", encoding="utf-8") as f:
        accounts = json.load(f)

    for acct in accounts:
        if acct["platform"] == platform:
            enc = acct.get("access_key_encrypted", "")
            m = re.search(r"ENC\[AES256_GCM,data:([^\]]+)\]", enc)
            if not m:
                raise RuntimeError(f"{platform}: ciphertext format invalid")

            result = subprocess.run(
                [sys.executable, "scripts/encrypt-key.py", "decrypt", "--text", m.group(1)],
                capture_output=True, text=True, cwd=".",
            )
            if result.returncode != 0:
                raise RuntimeError(f"{platform}: decrypt failed: {result.stderr}")
            return result.stdout.strip()

    raise RuntimeError(f"{platform}: account not found")


def dashscope_api_post(api_key: str, endpoint: str, payload: dict) -> dict:
    """DashScope HTTP POST 通用方法"""
    ctx = ssl.create_default_context()
    req = urllib.request.Request(
        f"https://dashscope.aliyuncs.com/api/v1{endpoint}",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "X-DashScope-Async": "enable",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30, context=ctx) as resp:
            return {"status_code": resp.status, "body": json.loads(resp.read().decode())}
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        return {"status_code": e.code, "error": body}


def dashscope_api_get(api_key: str, endpoint: str) -> dict:
    """DashScope HTTP GET 通用方法（查询任务状态）"""
    ctx = ssl.create_default_context()
    req = urllib.request.Request(
        f"https://dashscope.aliyuncs.com/api/v1{endpoint}",
        headers={
            "Authorization": f"Bearer {api_key}",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30, context=ctx) as resp:
            return {"status_code": resp.status, "body": json.loads(resp.read().decode())}
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        return {"status_code": e.code, "error": body}


def submit_text2image(api_key: str) -> dict:
    """提交 DashScope 文生图任务"""
    payload = {
        "model": "wanx-v1",
        "input": {
            "prompt": "A cinematic scene, a serene lakeside at golden hour, pine trees swaying softly, snow-capped mountain in the background, cinematic lighting, 4K quality",
        },
        "parameters": {
            "style": "<photography>",
            "size": "720*1280",
            "n": 1,
        }
    }
    return dashscope_api_post(api_key, "/services/aigc/text2image/image-synthesis", payload)


def submit_i2v(api_key: str, image_url: str) -> dict:
    """提交 DashScope 图生视频任务（i2v）
    
    基于官方文档 endpoint: /services/aigc/video-generation/video-synthesis
    """
    payload = {
        "model": "wan2.7-i2v",
        "input": {
            "prompt": "A cinematic scene with gentle camera movement, sunlight filtering through trees, peaceful atmosphere",
            "media": [
                {
                    "type": "first_frame",
                    "url": image_url,
                }
            ]
        },
        "parameters": {
            "resolution": "720P",
            "duration": 5,
            "watermark": False,
            "prompt_extend": False,
        }
    }
    return dashscope_api_post(api_key, "/services/aigc/video-generation/video-synthesis", payload)


def poll_task(api_key: str, task_id: str, max_wait: int = 300) -> dict:
    """轮询 DashScope 异步任务状态"""
    print(f"  Polling task {task_id}...")
    for i in range(max_wait):
        result = dashscope_api_get(api_key, f"/tasks/{task_id}")
        if result.get("body"):
            output = result["body"].get("output", {})
            status = output.get("task_status", "UNKNOWN")
            print(f"    [{i+1}s] status={status}")
            if status == "SUCCEEDED":
                return result["body"]
            if status in ("FAILED", "CANCELLED"):
                return result["body"]
        time.sleep(5)
    return {"output": {"task_status": "TIMEOUT"}}


def libtv_create_session(libtv_key: str) -> dict:
    """LibTV 创建空会话测试鉴权"""
    ctx = ssl.create_default_context()
    req = urllib.request.Request(
        "https://im.liblib.tv/openapi/session",
        data=json.dumps({}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {libtv_key}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15, context=ctx) as resp:
            return {"status_code": resp.status, "body": json.loads(resp.read().decode())}
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        return {"status_code": e.code, "error": body}


def download_file(url: str, save_path: str):
    """下载文件到本地"""
    ctx = ssl.create_default_context()
    req = urllib.request.Request(url, headers={"User-Agent": "AI-DramaCore/1.0"})
    with urllib.request.urlopen(req, timeout=60, context=ctx) as resp:
        with open(save_path, "wb") as f:
            f.write(resp.read())
    print(f"  Saved: {save_path}")


def main():
    print("=== AI-DramaCore Smoke Test ===")
    print("Based on official docs: DashScope + LibTV")
    print("Test: single image -> 5s video\n")

    # Step 1: 解密获取密钥
    print("Step 1: Decrypt account keys...")
    try:
        dash_key = get_decrypted_key("wan27")
        libtv_key = get_decrypted_key("libtv")
        print(f"  [OK] DashScope key: {dash_key[:12]}...")
        print(f"  [OK] LibTV key: {libtv_key[:12]}...")
    except Exception as e:
        print(f"  [FAIL] {e}")
        return 1

    # Step 2: LibTV 鉴权测试
    print("\nStep 2: LibTV API connectivity test...")
    try:
        result = libtv_create_session(libtv_key)
        if result["status_code"] == 200:
            data = result["body"].get("data", {})
            print(f"  [OK] HTTP 200, sessionId={data.get('sessionId', 'N/A')[:16]}...")
        else:
            print(f"  [WARN] HTTP {result['status_code']}: {result.get('error', '')[:200]}")
    except Exception as e:
        print(f"  [WARN] LibTV test skipped: {e}")

    # Step 3: DashScope 文生图
    print("\nStep 3: DashScope text-to-image (wanx-v1, 720*1280)...")
    try:
        result = submit_text2image(dash_key)
        print(f"  HTTP {result['status_code']}")
        if result.get("body"):
            body = result["body"]
            output = body.get("output", {})
            task_id = output.get("task_id")
            print(f"  [OK] task_id={task_id}")

            # 轮询等待图片生成
            final = poll_task(dash_key, task_id, max_wait=120)
            output = final.get("output", {})
            if output.get("task_status") == "SUCCEEDED":
                results = output.get("results", [])
                if results:
                    image_url = results[0].get("url")
                    print(f"  [OK] Image URL: {image_url[:60]}...")

                    # 下载图片
                    test_dir = Path("test/smoke")
                    test_dir.mkdir(parents=True, exist_ok=True)
                    img_path = test_dir / "generated_720x1280.png"
                    download_file(image_url, str(img_path))
                else:
                    print(f"  [FAIL] No results in output")
                    return 1
            else:
                print(f"  [FAIL] Image task failed: {output}")
                return 1
        else:
            print(f"  [FAIL] {result.get('error', 'unknown')[:500]}")
            return 1
    except Exception as e:
        print(f"  [FAIL] {e}")
        return 1

    # Step 4: DashScope i2v（用生成的图片做首帧，5秒视频）
    print("\nStep 4: DashScope i2v (wan2.7-i2v, 5s, 720P)...")
    print(f"  Using image URL: {image_url[:60]}...")
    try:
        result = submit_i2v(dash_key, image_url)
        print(f"  HTTP {result['status_code']}")
        if result.get("body"):
            body = result["body"]
            output = body.get("output", {})
            task_id = output.get("task_id")
            print(f"  [OK] task_id={task_id}")

            # 轮询等待视频生成
            final = poll_task(dash_key, task_id, max_wait=300)
            output = final.get("output", {})
            if output.get("task_status") == "SUCCEEDED":
                video_url = output.get("video_url")
                print(f"  [OK] Video URL: {video_url[:60]}...")

                # 下载视频
                video_path = test_dir / "generated_5s_video.mp4"
                download_file(video_url, str(video_path))
                print(f"\n[SUCCESS] All tests passed!")
                print(f"  Image: {img_path}")
                print(f"  Video: {video_path}")
            else:
                print(f"  [FAIL] Video task failed: {output}")
                return 1
        else:
            print(f"  [FAIL] {result.get('error', 'unknown')[:500]}")
            return 1
    except Exception as e:
        print(f"  [FAIL] {e}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
