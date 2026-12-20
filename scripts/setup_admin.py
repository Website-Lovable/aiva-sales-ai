"""Write only the admin password hash to an ignored .env; never print the password."""
import getpass
import os
from pathlib import Path
from app.security import hash_password

def main():
    target = Path('.env')
    if target.is_symlink():
        raise SystemExit('Không dùng .env là symlink')
    password = getpass.getpass('Mật khẩu quản trị mới (tối thiểu 12 ký tự): ')
    if len(password) < 12 or password != getpass.getpass('Nhập lại: '):
        raise SystemExit('Mật khẩu không đạt hoặc không khớp')
    lines = target.read_text().splitlines() if target.exists() else []
    lines = [line for line in lines if not line.startswith('ADMIN_PASSWORD_HASH=')]
    lines.append('ADMIN_PASSWORD_HASH=' + hash_password(password))
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    os.fchmod(fd, 0o600)
    with os.fdopen(fd, 'w') as f:
        f.write('\n'.join(lines) + '\n')
    print('Đã lưu ADMIN_PASSWORD_HASH vào .env. Không có mật khẩu hoặc khóa API trong đầu ra.')

if __name__ == '__main__':
    main()
