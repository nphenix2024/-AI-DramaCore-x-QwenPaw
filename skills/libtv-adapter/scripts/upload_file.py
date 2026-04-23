#!/usr/bin/env python3
"""上传图片/视频到 OSS：POST /openapi/upload（multipart/form-data）

新增功能：
- 自动压缩大图片（>max_size_kb）
- 上传失败自动重试
"""

import argparse
import json
import mimetypes
import os
import subprocess
import sys
import tempfile
import time
import uuid
import urllib.request
import urllib.error

sys.path.insert(0, os.path.dirname(__file__))
from _common import IM_BASE, ACCESS_KEY

# 允许的 MIME 类型前缀
ALLOWED_PREFIXES = ("image/", "video/")


def resize_image(input_path: str, max_size_kb: int = 500) -> str:
    """
    使用 ffmpeg 压缩图片到指定大小。
    返回压缩后的临时文件路径。
    """
    # 获取原始文件大小
    original_size_kb = os.path.getsize(input_path) / 1024
    
    if original_size_kb <= max_size_kb:
        return input_path
    
    print(f"图片 {original_size_kb:.1f}KB > {max_size_kb}KB，自动压缩中...")
    
    # 创建临时文件
    temp_file = tempfile.NamedTemporaryFile(suffix='.jpg', delete=False)
    temp_path = temp_file.name
    temp_file.close()
    
    try:
        # 尝试不同压缩级别直到文件小于 max_size_kb
        for q in [5, 4, 3, 2, 1]:
            subprocess.run([
                'ffmpeg', '-i', input_path,
                '-vf', 'scale=720:-1',
                '-q:v', str(q),
                '-y', temp_path
            ], check=True, capture_output=True)
            
            current_size_kb = os.path.getsize(temp_path) / 1024
            print(f"  压缩质量 q={q}: {current_size_kb:.1f}KB")
            
            if current_size_kb <= max_size_kb:
                print(f"压缩完成: {current_size_kb:.1f}KB")
                return temp_path
        
        # 如果还是太大，返回最后一个结果
        return temp_path
        
    except subprocess.CalledProcessError as e:
        print(f"压缩失败: {e.stderr.decode() if e.stderr else str(e)}")
        return input_path  # 失败时返回原文件


def upload_file(file_path: str, max_size_kb: int = 500, max_retries: int = 3) -> dict:
    """
    上传本地文件到 agent-im OSS。
    
    Args:
        file_path: 文件路径
        max_size_kb: 图片最大大小（KB），超过则自动压缩
        max_retries: 最大重试次数
    
    Returns:
        data: { url }
    """
    if not os.path.isfile(file_path):
        print(f"错误：文件不存在: {file_path}", file=sys.stderr)
        sys.exit(1)

    # 检查 MIME 类型
    mime_type, _ = mimetypes.guess_type(file_path)
    if mime_type and not any(mime_type.startswith(p) for p in ALLOWED_PREFIXES):
        print(f"错误：不支持的文件类型: {mime_type}，仅支持图片和视频", file=sys.stderr)
        sys.exit(1)

    # 图片自动压缩
    compressed_file = file_path
    temp_files_to_clean = []
    
    if mime_type and mime_type.startswith("image/"):
        compressed_file = resize_image(file_path, max_size_kb)
        if compressed_file != file_path:
            temp_files_to_clean.append(compressed_file)

    # 构建 multipart/form-data 请求体
    boundary = f"----PythonUpload{uuid.uuid4().hex}"
    filename = os.path.basename(compressed_file)

    body_parts = []

    # accessKey 字段
    body_parts.append(f"--{boundary}\r\n".encode())
    body_parts.append(b'Content-Disposition: form-data; name="accessKey"\r\n\r\n')
    body_parts.append(f"{ACCESS_KEY}\r\n".encode())

    # file 字段
    content_type = mime_type or "application/octet-stream"
    body_parts.append(f"--{boundary}\r\n".encode())
    body_parts.append(
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'.encode()
    )
    body_parts.append(f"Content-Type: {content_type}\r\n\r\n".encode())
    with open(compressed_file, "rb") as f:
        body_parts.append(f.read())
    body_parts.append(b"\r\n")

    # 结束边界
    body_parts.append(f"--{boundary}--\r\n".encode())

    data = b"".join(body_parts)

    url = f"{IM_BASE.rstrip('/')}/openapi/upload"
    
    # 重试机制
    last_error = None
    for attempt in range(max_retries):
        try:
            req = urllib.request.Request(
                url,
                data=data,
                method="POST",
                headers={
                    "Authorization": f"Bearer {ACCESS_KEY}",
                    "Content-Type": f"multipart/form-data; boundary={boundary}",
                },
            )
            with urllib.request.urlopen(req, timeout=300) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                
                # 清理临时文件
                for tf in temp_files_to_clean:
                    try:
                        if tf != file_path and os.path.exists(tf):
                            os.unlink(tf)
                    except:
                        pass
                
                return result.get("data", {})
                
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8") if e.fp else ""
            last_error = f"API 错误 {e.code}: {err_body}"
            print(f"上传失败 ({attempt + 1}/{max_retries}): {last_error}", file=sys.stderr)
            
        except urllib.error.URLError as e:
            last_error = f"网络错误: {e.reason}"
            print(f"上传失败 ({attempt + 1}/{max_retries}): {last_error}", file=sys.stderr)
        
        except Exception as e:
            last_error = str(e)
            print(f"上传失败 ({attempt + 1}/{max_retries}): {last_error}", file=sys.stderr)
        
        if attempt < max_retries - 1:
            wait_time = (attempt + 1) * 5  # 递增等待时间
            print(f"等待 {wait_time} 秒后重试...")
            time.sleep(wait_time)
    
    # 清理临时文件
    for tf in temp_files_to_clean:
        try:
            if tf != file_path and os.path.exists(tf):
                os.unlink(tf)
        except:
            pass
    
    print(f"上传失败，已重试 {max_retries} 次", file=sys.stderr)
    sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="上传图片或视频文件到 OSS（支持自动压缩和重试）",
        epilog="""
环境变量:
  LIBTV_ACCESS_KEY  必填，Bearer 鉴权
  OPENAPI_IM_BASE 或 IM_BASE_URL  可选，默认 https://im.liblib.tv

新增参数:
  --max-size   图片最大大小（KB），超过则自动压缩，默认 500KB
  --retries    最大重试次数，默认 3

示例:
  # 上传图片（自动压缩到 500KB 以内）
  python3 upload_file.py /path/to/image.png

  # 上传视频
  python3 upload_file.py /path/to/video.mp4
  
  # 指定最大 300KB，不压缩
  python3 upload_file.py /path/to/image.png --max-size 300
  
  # 失败重试 5 次
  python3 upload_file.py /path/to/image.png --retries 5
        """,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "file",
        help="要上传的图片或视频文件路径",
    )
    parser.add_argument(
        "--max-size",
        type=int,
        default=500,
        help="图片最大大小（KB），超过则自动压缩，默认 500",
    )
    parser.add_argument(
        "--retries",
        type=int,
        default=3,
        help="最大重试次数，默认 3",
    )
    args = parser.parse_args()

    data = upload_file(args.file, max_size_kb=args.max_size, max_retries=args.retries)
    oss_url = data.get("url", "")

    if not oss_url:
        print("错误：未返回 OSS 地址", file=sys.stderr)
        sys.exit(1)

    out = {"url": oss_url}
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
