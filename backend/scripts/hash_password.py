"""Create an `ADMIN_ACCOUNTS` entry (PRD 10.2).

Usage (in backend/):  uv run python scripts/hash_password.py <username>
The password is typed without echo. Paste the printed line into ADMIN_ACCOUNTS in .env
(several accounts: join with commas). Wrap the whole value in single quotes in .env.
"""

import argparse
import getpass
import re
import sys

from argon2 import PasswordHasher

USERNAME_RE = re.compile(r"[A-Za-z0-9_.-]{1,64}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Tạo dòng 'username:argon2_hash' cho ADMIN_ACCOUNTS.")
    parser.add_argument("username", help="Tên đăng nhập admin (không phải email), 1-64 ký tự [A-Za-z0-9_.-]")
    args = parser.parse_args()
    if not USERNAME_RE.fullmatch(args.username):
        print("Tên đăng nhập không hợp lệ: chỉ dùng chữ, số, '_', '.', '-' (1-64 ký tự).", file=sys.stderr)
        return 2
    password = getpass.getpass("Mật khẩu: ")
    if not password or password != getpass.getpass("Nhập lại mật khẩu: "):
        print("Mật khẩu rỗng hoặc hai lần nhập không khớp.", file=sys.stderr)
        return 1
    print(f"{args.username}:{PasswordHasher().hash(password)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
