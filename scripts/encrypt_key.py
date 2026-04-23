#!/usr/bin/env python3
"""
AI-DramaCore 账号配置加密/解密工具
使用 AES-256-GCM 加密，密钥从环境变量 DRAMACORE_ENCRYPTION_KEY 读取
"""

import argparse
import base64
import json
import os
import sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def get_key() -> bytes:
    """从环境变量读取加密密钥并转为 32 字节"""
    key_env = os.environ.get("DRAMACORE_ENCRYPTION_KEY")
    if not key_env:
        raise RuntimeError(
            "环境变量 DRAMACORE_ENCRYPTION_KEY 未设置。\n"
            "请先设置: $env:DRAMACORE_ENCRYPTION_KEY='your-32-char-long-secret-key-here'"
        )
    # 将密钥哈希为 32 字节（AES-256 需要 256 位密钥）
    import hashlib

    return hashlib.sha256(key_env.encode("utf-8")).digest()


def encrypt(plaintext: str) -> str:
    """加密字符串，返回 base64 编码的密文（含 nonce）"""
    key = get_key()
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)  # GCM 推荐 96 位 nonce
    ciphertext = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), None)
    # 拼接 nonce + ciphertext 后 base64 编码
    combined = nonce + ciphertext
    return base64.b64encode(combined).decode("utf-8")


def decrypt(ciphertext_b64: str) -> str:
    """解密 base64 编码的密文"""
    key = get_key()
    aesgcm = AESGCM(key)
    combined = base64.b64decode(ciphertext_b64)
    nonce = combined[:12]
    ciphertext = combined[12:]
    plaintext = aesgcm.decrypt(nonce, ciphertext, None)
    return plaintext.decode("utf-8")


def encrypt_account_file(input_path: str, output_path: str | None = None) -> None:
    """加密 accounts.json 中的 access_key 字段"""
    with open(input_path, "r", encoding="utf-8") as f:
        accounts = json.load(f)

    for acct in accounts:
        raw_key = acct.get("access_key")
        if raw_key and not raw_key.startswith("ENC["):
            encrypted = encrypt(raw_key)
            acct["access_key_encrypted"] = f"ENC[AES256_GCM,data:{encrypted}]"
            if "access_key" in acct:
                del acct["access_key"]

    out = output_path or input_path
    with open(out, "w", encoding="utf-8") as f:
        json.dump(accounts, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"已加密并保存到: {out}")


def main():
    parser = argparse.ArgumentParser(description="AES-256-GCM 加密/解密工具")
    parser.add_argument("action", choices=["encrypt", "decrypt", "test"], help="操作类型")
    parser.add_argument("--text", "-t", help="要加密/解密的文本")
    parser.add_argument("--input", "-i", help="输入文件路径（用于批量加密）")
    parser.add_argument("--output", "-o", help="输出文件路径")
    args = parser.parse_args()

    if args.action == "test":
        print("=== encrypt-key.py 自测 ===")
        test_text = "test_access_key_12345"
        try:
            encrypted = encrypt(test_text)
            print(f"原文: {test_text}")
            print(f"密文: {encrypted[:40]}...")
            decrypted = decrypt(encrypted)
            print(f"解密: {decrypted}")
            assert decrypted == test_text
            print("[PASS] 加密/解密一致性测试通过")
        except RuntimeError as e:
            print(f"[SKIP] 跳过测试（密钥未设置）: {e}")
            sys.exit(0)
        except Exception as e:
            print(f"[FAIL] 测试失败: {e}")
            sys.exit(1)
        return

    if args.action == "encrypt":
        if args.input:
            encrypt_account_file(args.input, args.output)
        elif args.text:
            print(encrypt(args.text))
        else:
            print("请提供 --text 或 --input 参数")
            sys.exit(1)

    elif args.action == "decrypt":
        if not args.text:
            print("请提供 --text 参数")
            sys.exit(1)
        print(decrypt(args.text))


if __name__ == "__main__":
    main()
