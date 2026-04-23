#!/usr/bin/env python3
"""
使用 DashScope wan2.7-image-pro 文生图
"""

import os
import requests
import json
import time

# 从环境变量读取 API Key
API_KEY = os.environ.get("DASHSCOPE_API_KEY")
if not API_KEY:
    # 尝试从配置文件解密
    from encrypt_key import decrypt
    with open("config/accounts.json", "r", encoding="utf-8") as f:
        accounts = json.load(f)
    for acct in accounts:
        if acct.get("provider") == "dashscope":
            encrypted = acct["access_key_encrypted"].replace("ENC[AES256_GCM,data:", "").rstrip("]")
            API_KEY = decrypt(encrypted)
            break

BASE_URL = "https://dashscope.aliyuncs.com/api/v1"

# 吕布角色视觉描述
PROMPT = """Chinese middle-aged male warrior, 35-40 years old, strong jawline, sharp hawk-like eyes, 
black hair tied up with purple-gold crown, short black beard. Wearing exquisite black-iron 
armor with gold patterns, beast-shaped shoulder plates, bronze chest mirror. Wielding a 
Halberd (Fangtian Huaji), holding reins of a crimson warhorse (Red Hare). Backlit silhouette 
against ancient Chinese fortress, sunset battlefield, golden dusk lighting, dramatic backlight,
epic cinematic composition, 3D CG realistic style, dark gold color palette."""

NEGATIVE_PROMPT = """blur, distortion, low quality, watermark, text, cartoon, anime, ugly, deformed"""

def call_text2image(prompt, output_path=None):
    """调用 wan2.7-image-pro 文生图"""
    url = f"{BASE_URL}/services/aigc/text2image/image-synthesis"
    
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
        "X-DashScope-Async": "enable"
    }
    
    payload = {
        "model": "wan2.7-image-pro",  # 修正：使用 wan2.7-image-pro
        "input": {
            "prompt": prompt,
            "negative_prompt": NEGATIVE_PROMPT
        },
        "parameters": {
            "style": "<auto>",
            "size": "720*1280",
            "n": 1
        }
    }
    
    print("正在调用 wan2.7-image-pro 文生图...")
    print(f"Prompt: {prompt[:100]}...")
    
    response = requests.post(url, headers=headers, json=payload)
    result = response.json()
    print(f"Response: {json.dumps(result, indent=2)}")
    
    if "output" in result and "task_id" in result["output"]:
        task_id = result["output"]["task_id"]
        print(f"Task ID: {task_id}")
        return poll_task_status(task_id, output_path)
    
    return None

def poll_task_status(task_id, output_path, max_wait=120):
    """轮询任务状态"""
    url = f"{BASE_URL}/tasks/{task_id}"
    headers = {"Authorization": f"Bearer {API_KEY}"}
    
    print(f"轮询任务状态 (最多等待 {max_wait} 秒)...")
    
    for i in range(max_wait // 5):
        time.sleep(5)
        response = requests.get(url, headers=headers)
        result = response.json()
        
        status = result.get("output", {}).get("task_status", "UNKNOWN")
        print(f"[{i*5}s] Status: {status}")
        
        if status == "SUCCEEDED":
            images = result.get("output", {}).get("results", [])
            if images:
                image_url = images[0].get("url", "")
                print(f"生成成功！图片URL: {image_url}")
                
                # 下载图片
                if output_path:
                    download_image(image_url, output_path)
                
                return image_url
        elif status == "FAILED":
            print(f"任务失败: {result}")
            return None
    
    print("轮询超时")
    return None

def download_image(url, output_path):
    """下载图片到本地"""
    print(f"下载图片到: {output_path}")
    response = requests.get(url)
    if response.status_code == 200:
        with open(output_path, "wb") as f:
            f.write(response.content)
        print(f"下载完成！文件大小: {os.path.getsize(output_path)} bytes")
    else:
        print(f"下载失败: {response.status_code}")

if __name__ == "__main__":
    import sys
    
    output_path = sys.argv[1] if len(sys.argv) > 1 else "assets/lvbu-hlk-20260422-154218/source/images/lvbu_keyframe.png"
    
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    result = call_text2image(PROMPT, output_path)
    
    if result:
        print("\n✅ 参考图生成成功！")
        print(f"本地路径: {output_path}")
        print(f"远程URL: {result}")
    else:
        print("\n❌ 参考图生成失败")