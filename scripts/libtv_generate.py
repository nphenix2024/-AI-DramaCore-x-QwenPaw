# -*- coding: utf-8 -*-
#!/usr/bin/env python3
"""LibTV 视频生成脚本"""
import sys
import os
import json
import time
import subprocess
import re

project_root = "D:/QwenPaw/WorkSpace/dramacore"
sys.path.insert(0, os.path.join(project_root, "skills", "libtv-adapter", "scripts"))

# 统一使用镜头2的参考图作为首帧
REFERENCE_IMAGE = os.path.join(project_root, "assets/lu-bu-hulaoguan/raw/images/shot_1-2-1_ref.png")

# 3个镜头的配置
SHOTS = [
    {
        "shot_id": "1-1-1",
        "duration": 3,
        "dialogue": "据虎牢，战三英，戏中多少英雄事",
        "prompt": """生成一个三国题材视频，吕布骑赤兔马伫立虎牢关前。

场景：虎牢关前，黄昏时分，雄伟石砌城楼矗立，旌旗飘扬，万马千军陈列。

角色：中年男性勇士（约35-40岁），身穿银黑色精美铠甲，头戴紫金冠，手持方天画戟（银白色，戟尾有红缨），骑火红色赤兔马。

镜头：远景→全景，镜头缓缓推进

动作：吕布勒马伫立，目视前方，威严审视战场

情感：肃穆、威严、蓄势待发

台词："据虎牢，战三英，戏中多少英雄事"（中年男性配音，威武霸气）

风格：真人风格CG，肃杀壮烈的史诗感，黄昏金红色光线"""
    },
    {
        "shot_id": "1-2-1", 
        "duration": 4,
        "dialogue": "画戟扫沙场",
        "prompt": """生成一个三国题材视频，吕布策马冲锋。

场景：虎牢关前开阔战场，尘土飞扬，刀光剑影

角色：中年男性勇士（约35-40岁），身穿银黑色精美铠甲，头戴紫金冠，手持方天画戟（银白色，戟尾有红缨），骑火红色赤兔马。

镜头：中景→全景，跟拍

动作：吕布策马冲锋，方天画戟横扫敌军，敌军士兵人仰马翻，马蹄扬起尘土

情感：热血、激烈、势不可挡

台词："画戟扫沙场"（中年男性配音，威武霸气）

风格：真人风格CG，快节奏战斗画面，黄昏光线"""
    },
    {
        "shot_id": "1-3-1",
        "duration": 3,
        "dialogue": "无双立万事",
        "prompt": """生成一个三国题材视频，吕布回首傲视战场。

场景：敌阵中央，战场上尸横遍野，敌军溃败

角色：中年男性勇士（约35-40岁），身穿银黑色精美铠甲，头戴紫金冠，手持方天画戟横于马背，骑火红色赤兔马。

镜头：中景→近景→特写，镜头缓缓推进

动作：吕布勒马回缰，缓缓回首傲视战场，目光如电，披风猎猎

情感：壮烈、霸气、睥睨天下

台词："无双立万事"（中年男性配音，威武霸气）

风格：真人风格CG，夕阳逆光为英雄镀上金边，特写定格"""
    }
]

def upload_image(image_path):
    """上传图片到 LibTV OSS"""
    print(f"[1] 上传参考图: {os.path.basename(image_path)}")
    
    upload_script = os.path.join(project_root, "skills", "libtv-adapter", "scripts", "upload_file.py")
    
    cmd = [sys.executable, upload_script, image_path, "--max-size", "500", "--retries", "3"]
    
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=project_root)
    
    output = result.stdout + result.stderr
    
    # 解析 URL
    match = re.search(r'https?://[^\s"\'\\]+(?:png|jpg|jpeg)', output, re.IGNORECASE)
    if match:
        url = match.group(0)
        print(f"    [OK] URL: {url}")
        return url
    
    print(f"    [ERROR] 无法解析URL: {output}")
    return None

def create_video_session(prompt, ref_image_url, duration, voice="male"):
    """创建视频生成会话"""
    print(f"[2] 创建会话 (duration={duration}s, voice={voice})")
    
    create_script = os.path.join(project_root, "skills", "libtv-adapter", "scripts", "create_session.py")
    
    cmd = [
        sys.executable, create_script,
        prompt,
        "--new-session",
        "--duration", str(duration),
        "--voice", voice,
        "--ref-image", ref_image_url
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=project_root)
    
    try:
        data = json.loads(result.stdout)
        session_id = data.get("sessionId", "")
        project_uuid = data.get("projectUuid", "")
        project_url = data.get("projectUrl", "")
        
        print(f"    Session ID: {session_id}")
        print(f"    Project URL: {project_url}")
        
        return session_id, project_uuid, project_url
    except:
        print(f"    [ERROR] {result.stdout}")
        return None, None, None

def poll_session(session_id, max_wait=600):
    """轮询会话状态"""
    print(f"[3] 轮询状态 (最多 {max_wait}s)...")
    
    query_script = os.path.join(project_root, "skills", "libtv-adapter", "scripts", "query_session.py")
    
    cmd = [sys.executable, query_script, session_id, "--watch", "--poll-interval", "10", "--max-wait", str(max_wait)]
    
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=project_root)
    
    output = result.stdout + result.stderr
    print(output)
    
    # 检查是否成功
    if "SUCCEEDED" in output or "completed" in output.lower() or "完成" in output:
        return "completed"
    elif "timeout" in output.lower() or "超时" in output:
        return "timeout"
    else:
        return "unknown"

if __name__ == "__main__":
    print("=" * 60)
    print("LibTV 视频生成 - 吕布虎牢关")
    print("=" * 60)
    
    # 1. 上传参考图
    ref_url = upload_image(REFERENCE_IMAGE)
    if not ref_url:
        print("[ERROR] 参考图上传失败，退出")
        sys.exit(1)
    
    # 2. 为每个镜头创建视频
    results = []
    for i, shot in enumerate(SHOTS):
        print(f"\n--- 镜头 {shot['shot_id']} [{i+1}/3] ---")
        
        session_id, project_uuid, project_url = create_video_session(
            prompt=shot["prompt"],
            ref_image_url=ref_url,
            duration=shot["duration"],
            voice="male"
        )
        
        if session_id:
            status = poll_session(session_id)
            
            results.append({
                "shot_id": shot["shot_id"],
                "session_id": session_id,
                "project_uuid": project_uuid,
                "project_url": project_url,
                "status": status,
                "duration": shot["duration"]
            })
        
        # 间隔
        if i < len(SHOTS) - 1:
            print("\n  等待5秒...")
            time.sleep(5)
    
    # 3. 保存结果
    print("\n" + "=" * 60)
    print("生成结果")
    print("=" * 60)
    
    for r in results:
        print(f"镜头 {r['shot_id']}: {r['status']}")
        print(f"  Session: {r['session_id']}")
        print(f"  URL: {r['project_url']}")
    
    # 保存到文件
    output_file = os.path.join(project_root, "data", "projects", "lu-bu-hulaoguan", "media-generation-jobs.json")
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"\n[OK] 结果已保存: {output_file}")
