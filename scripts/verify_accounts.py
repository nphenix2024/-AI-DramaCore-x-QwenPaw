#!/usr/bin/env python3
"""验证 accounts.json 加密/解密链路"""
import json
import re
import subprocess
import sys


def decrypt_text(ciphertext_b64: str) -> str:
    """调用 encrypt-key.py 解密"""
    result = subprocess.run(
        [sys.executable, "scripts/encrypt-key.py", "decrypt", "--text", ciphertext_b64],
        capture_output=True,
        text=True,
        cwd=".",
    )
    if result.returncode != 0:
        raise RuntimeError(f"解密失败: {result.stderr}")
    return result.stdout.strip()


def main():
    with open("config/accounts.json", "r", encoding="utf-8") as f:
        accounts = json.load(f)

    all_ok = True
    for acct in accounts:
        enc = acct.get("access_key_encrypted", "")
        m = re.search(r"ENC\[AES256_GCM,data:([^\]]+)\]", enc)
        if m:
            try:
                plain = decrypt_text(m.group(1))
                print(
                    f"[OK] {acct['platform']} ({acct.get('provider', 'libtv')}): "
                    f"decrypt OK, prefix={plain[:8]}..."
                )
            except Exception as e:
                print(f"[FAIL] {acct['platform']}: decrypt failed - {e}")
                all_ok = False
        else:
            print(f"[WARN] {acct['platform']}: ciphertext format invalid")
            all_ok = False

    if all_ok:
        print("\n[PASS] 全部账号解密验证通过")
        return 0
    else:
        print("\n[FAIL] 部分账号解密失败")
        return 1


if __name__ == "__main__":
    sys.exit(main())
