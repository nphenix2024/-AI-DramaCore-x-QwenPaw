# -*- coding: utf-8 -*-
#!/usr/bin/env python3
"""测试 Wan 2.7 API 连接"""
import sys
import os
import requests
import json
import time

# 添加 scripts 目录到路径
scripts_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, scripts_dir)

from encrypt_key import decrypt

# 解密 API Key
accounts_path = os.path.join(os.path.dirname(scripts_dir), 'config', 'accounts.json')
with open(accounts_path, 'r', encoding='utf-8') as f:
    accounts = json.load(f)

API_KEY = None
for acct in accounts:
    if acct.get('provider') == 'dashscope':
        encrypted = acct['access_key_encrypted'].replace('ENC[AES256_GCM,data:', '').rstrip(']')
        API_KEY = decrypt(encrypted)
        print(f'[OK] API Key 解密成功，长度: {len(API_KEY)}')
        break

if not API_KEY:
    print('[ERROR] 未找到 DashScope 账号配置')
    sys.exit(1)

BASE_URL = "https://dashscope.aliyuncs.com/api/v1"

# 测试 Prompt - 镜头1
PROMPT_1 = """A powerful middle-aged Chinese warrior (35-40 years old), dignified and majestic appearance, thick eyebrows, big eyes, short beard. He wears exquisite silver-black battle armor with gold patterns and cloud motifs, a purple-gold crown on his head, and a flowing cape. He holds a silver halberd (Fangtian Huaji) with a red tassel at the end, pointing diagonally upward. He sits on a magnificent red warhorse (Chitu) with flowing mane, standing proudly. Behind him: massive ancient Chinese fortress gate (Hulao Pass) with stone walls, wooden gates with iron studs, black battle flags fluttering. Army of thousands of soldiers arrayed in formation. Wide battlefield plain, dust rising. Sunset golden hour, orange-red sky fading to dark blue on the horizon. Dramatic side lighting, long shadows. Epic Three Kingdoms war scene. Cinematic, realistic CG style, hyperrealistic, 8K."""

NEGATIVE_PROMPT = "blur, distortion, artifacts, watermark, text, cartoon, anime, low quality"

def call_text2image(prompt, output_path, size="2K"):
    """调用 wan2.7-image-pro 文生图"""
    # 正确的 endpoint
    url = f"{BASE_URL}/services/aigc/image-generation/generation"
    
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
        "X-DashScope-Async": "enable"
    }
    
    payload = {
        "model": "wan2.7-image-pro",
        "input": {
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"text": prompt}
                    ]
                }
            ]
        },
        "parameters": {
            "size": size,
            "n": 1,
            "watermark": False,
            "thinking_mode": True
        }
    }
    
    print(f"正在调用 wan2.7-image-pro...")
    print(f"Endpoint: {url}")
    
    response = requests.post(url, headers=headers, json=payload)
    result = response.json()
    print(f"提交响应: {json.dumps(result, indent=2, ensure_ascii=False)}")
    
    if "output" in result and "task_id" in result["output"]:
        task_id = result["output"]["task_id"]
        print(f"Task ID: {task_id}")
        return poll_task_status(task_id, output_path)
    
    return None

def poll_task_status(task_id, output_path, max_wait=180):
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
            # 获取图片 URL
            choices = result.get("output", {}).get("choices", [])
            if choices:
                content = choices[0].get("message", {}).get("content", [])
                for item in content:
                    if item.get("type") == "image":
                        image_url = item["image"]
                        print(f"[OK] 生成成功! 图片URL: {image_url}")
                        
                        # 下载图片
                        img_response = requests.get(image_url)
                        if img_response.status_code == 200:
                            os.makedirs(os.path.dirname(output_path), exist_ok=True)
                            with open(output_path, 'wb') as f:
                                f.write(img_response.content)
                            print(f"[OK] 图片已保存到: {output_path}")
                            return output_path
            
            print(f"[ERROR] 无法解析图片URL: {result}")
            return None
        
        elif status in ["FAILED", "CANCELED"]:
            print(f"[ERROR] 任务失败: {result}")
            return None
    
    print(f"[ERROR] 轮询超时")
    return None

if __name__ == "__main__":
    print("=" * 60)
    print("测试 Wan 2.7 文生图 API")
    print("=" * 60)
    
    # 测试生成一张图片
    output_path = os.path.join(os.path.dirname(scripts_dir), 'assets', 'lu-bu-hulaoguan', 'raw', 'images', 'shot_1-1-1_ref.png')
    result = call_text2image(PROMPT_1, output_path)
    
    if result:
        print(f"\n[OK] 测试成功! 图片路径: {result}")
    else:
        print("\n[ERROR] 测试失败")
