# -*- coding: utf-8 -*-
#!/usr/bin/env python3
"""批量生成3个镜头的参考图"""
import sys
import os
import requests
import json
import time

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
        print(f'[OK] API Key 解密成功')
        break

BASE_URL = "https://dashscope.aliyuncs.com/api/v1"

# 3个镜头的提示词
PROMPTS = [
    {
        "shot_id": "1-1-1",
        "output_name": "shot_1-1-1_ref.png",
        "prompt": """A powerful middle-aged Chinese warrior (35-40 years old), dignified and majestic appearance, thick eyebrows, big eyes, short beard. He wears exquisite silver-black battle armor with gold patterns and cloud motifs, a purple-gold crown on his head, and a flowing cape. He holds a silver halberd (Fangtian Huaji) with a red tassel at the end, pointing diagonally upward. He sits on a magnificent red warhorse (Chitu) with flowing mane, standing proudly. Behind him: massive ancient Chinese fortress gate (Hulao Pass) with stone walls, wooden gates with iron studs, black battle flags fluttering. Army of thousands of soldiers arrayed in formation. Wide battlefield plain, dust rising. Sunset golden hour, orange-red sky fading to dark blue on the horizon. Dramatic side lighting, long shadows. Epic Three Kingdoms war scene. Cinematic, realistic CG style, hyperrealistic, 8K."""
    },
    {
        "shot_id": "1-2-1",
        "output_name": "shot_1-2-1_ref.png",
        "prompt": """A powerful middle-aged Chinese warrior charging on horseback into battle. He wears exquisite silver-black battle armor with gold patterns and cloud motifs, a purple-gold crown on his head, and a flowing cape billowing in the wind. He wields a silver halberd (Fangtian Huaji) with a red tassel, swinging powerfully. He rides a magnificent red warhorse (Chitu) with flowing mane, hooves kicking up dust. Enemy soldiers being knocked aside and falling. Chaotic battlefield with dust clouds, weapons clashing. Wide battlefield plain, sunset lighting. Dramatic action scene, motion blur on horse hooves. Epic Three Kingdoms war scene. Cinematic, realistic CG style, hyperrealistic, 8K."""
    },
    {
        "shot_id": "1-3-1",
        "output_name": "shot_1-3-1_ref.png",
        "prompt": """A powerful middle-aged Chinese warrior on horseback, turning his head to look back with a majestic and proud expression. He wears exquisite silver-black battle armor with gold patterns and cloud motifs, a purple-gold crown on his head, and a flowing cape. The halberd (Fangtian Huaji) rests horizontally across the horse's back. The red warhorse (Chitu) rears up with front hooves in the air. Behind him: scattered enemy soldiers fleeing in defeat, broken weapons and fallen banners on the battlefield. Sunset backlighting creating a golden silhouette effect. Dramatic atmosphere. Epic Three Kingdoms war scene. Cinematic, realistic CG style, hyperrealistic, 8K."""
    }
]

NEGATIVE_PROMPT = "blur, distortion, artifacts, watermark, text, cartoon, anime, low quality"

def call_text2image(prompt, output_path):
    """调用 wan2.7-image-pro 文生图"""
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
            "size": "2K",
            "n": 1,
            "watermark": False,
            "thinking_mode": True
        }
    }
    
    response = requests.post(url, headers=headers, json=payload)
    result = response.json()
    
    if "output" in result and "task_id" in result["output"]:
        task_id = result["output"]["task_id"]
        return poll_task_status(task_id, output_path)
    
    print(f"[ERROR] 提交失败: {result}")
    return None

def poll_task_status(task_id, output_path, max_wait=180):
    """轮询任务状态"""
    url = f"{BASE_URL}/tasks/{task_id}"
    headers = {"Authorization": f"Bearer {API_KEY}"}
    
    print(f"  轮询中 (最多 {max_wait}s)...")
    
    for i in range(max_wait // 5):
        time.sleep(5)
        response = requests.get(url, headers=headers)
        result = response.json()
        
        status = result.get("output", {}).get("task_status", "UNKNOWN")
        print(f"  [{i*5}s] {status}")
        
        if status == "SUCCEEDED":
            choices = result.get("output", {}).get("choices", [])
            if choices:
                content = choices[0].get("message", {}).get("content", [])
                for item in content:
                    if item.get("type") == "image":
                        image_url = item["image"]
                        img_response = requests.get(image_url)
                        if img_response.status_code == 200:
                            os.makedirs(os.path.dirname(output_path), exist_ok=True)
                            with open(output_path, 'wb') as f:
                                f.write(img_response.content)
                            print(f"  [OK] 保存到: {output_path}")
                            return output_path
            return None
        
        elif status in ["FAILED", "CANCELED"]:
            print(f"  [ERROR] 任务失败")
            return None
    
    return None

if __name__ == "__main__":
    print("=" * 60)
    print("批量生成3个镜头的参考图")
    print("=" * 60)
    
    assets_dir = os.path.join(os.path.dirname(scripts_dir), 'assets', 'lu-bu-hulaoguan', 'raw', 'images')
    os.makedirs(assets_dir, exist_ok=True)
    
    results = []
    for i, item in enumerate(PROMPTS):
        print(f"\n[{i+1}/3] 生成镜头 {item['shot_id']}...")
        output_path = os.path.join(assets_dir, item['output_name'])
        result = call_text2image(item['prompt'], output_path)
        results.append({
            "shot_id": item['shot_id'],
            "output": result,
            "status": "OK" if result else "FAILED"
        })
        # 间隔5秒再提交下一个
        if i < len(PROMPTS) - 1:
            print("  等待5秒...")
            time.sleep(5)
    
    print("\n" + "=" * 60)
    print("生成结果汇总")
    print("=" * 60)
    for r in results:
        status_icon = "[OK]" if r['status'] == "OK" else "[FAIL]"
        print(f"{status_icon} {r['shot_id']}: {r['output'] or 'N/A'}")
