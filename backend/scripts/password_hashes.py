"""Create Render password hashes without putting passwords in command history."""

from getpass import getpass
import sys

from backend.runtime.access import hash_password


def main():
    if not sys.stdin.isatty():
        raise SystemExit("Run this command in an interactive terminal.")
    admin = getpass("Mật khẩu quản trị mới (15–128 ký tự): ")
    kiosk = getpass("Mật khẩu trạm mới (15–128 ký tự): ")
    if admin == kiosk:
        raise SystemExit("Hai mật khẩu phải khác nhau.")
    if admin != getpass("Nhập lại mật khẩu quản trị: ") or kiosk != getpass("Nhập lại mật khẩu trạm: "):
        raise SystemExit("Mật khẩu xác nhận chưa khớp.")
    try:
        values = hash_password(admin), hash_password(kiosk)
    except ValueError as error:
        raise SystemExit(str(error)) from None
    print(f"FACE_ADMIN_PASSWORD_HASH={values[0]}")
    print(f"FACE_KIOSK_PASSWORD_HASH={values[1]}")


if __name__ == "__main__":
    main()
