"""远程部署脚本 — 通过 SSH 部署到 Windows Server"""
import paramiko
import os
import sys

HOST = "8.136.142.132"
USER = "administrator"
PASS = "Hbp20010408"
APP_DIR = r"C:\cloudclear"
PYTHON = r'"C:\Program Files\Python312\python.exe"'
LOCAL_DIR = os.path.dirname(os.path.abspath(__file__))

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(HOST, port=22, username=USER, password=PASS, timeout=15)

def run(cmd):
    stdin, stdout, stderr = ssh.exec_command(cmd)
    out = stdout.read().decode('gbk', errors='replace')
    err = stderr.read().decode('gbk', errors='replace')
    return (out + err).strip()

# ── 1. 创建目录 ──
print("[1/6] 创建项目目录...")
run(f"mkdir {APP_DIR}")
run(f"mkdir {APP_DIR}\\uploads")
run(f"mkdir {APP_DIR}\\results")
print("  目录已创建")

# ── 2. 安装依赖 ──
print("[2/6] 安装 PyTorch CPU 版 (可能需要几分钟)...")
out = run(f'{PYTHON} -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu -q')
print(out if out else "  PyTorch 已安装或安装完成")

print("[3/6] 安装其他依赖...")
out = run(f'{PYTHON} -m pip install flask pillow opencv-python numpy werkzeug einops waitress -q')
print(out if out else "  依赖安装完成")

# ── 3. 上传文件 ──
print("[4/6] 上传项目文件...")
sftp = ssh.open_sftp()

files_to_upload = [
    "app.py", "network.py", "BasicBlock.py", "server_prod.py",
    "static", "templates", "best.pth"
]

for fname in files_to_upload:
    local_path = os.path.join(LOCAL_DIR, fname)
    remote_path = f"{APP_DIR}\\{fname}"

    if os.path.isdir(local_path):
        # 上传目录
        try:
            sftp.mkdir(remote_path)
        except:
            pass
        for root, dirs, files in os.walk(local_path):
            rel_root = os.path.relpath(root, local_path)
            for d in dirs:
                try:
                    sftp.mkdir(f"{remote_path}\\{rel_root}\\{d}")
                except:
                    pass
            for f in files:
                lp = os.path.join(root, f)
                rp = f"{remote_path}\\{os.path.join(rel_root, f)}"
                size_mb = os.path.getsize(lp) / 1024 / 1024
                print(f"  上传 {rel_root}\\{f} ({size_mb:.1f} MB)..." if size_mb > 1 else f"  上传 {rel_root}\\{f}...")
                sftp.put(lp, rp)
    else:
        size_mb = os.path.getsize(local_path) / 1024 / 1024
        print(f"  上传 {fname} ({size_mb:.1f} MB)..." if size_mb > 1 else f"  上传 {fname}...")
        sftp.put(local_path, remote_path)

sftp.close()
print("  文件上传完成")

# ── 4. 验证 ──
print("[5/6] 验证部署...")
out = run(f'{PYTHON} -c "from app import app; print(\"App OK\")" 2>&1')
print(f"  {out}")

# ── 5. 添加防火墙规则 ──
print("[6/6] 添加防火墙规则 (端口 80)...")
run('netsh advfirewall firewall add rule name="CloudClear HTTP 80" dir=in action=allow protocol=TCP localport=80')

print("\n" + "=" * 50)
print(" 部署完成！")
print("=" * 50)
print(f"  服务文件: {APP_DIR}")
print("\n  启动命令 (在服务器上以管理员身份运行):")
print(f"    cd {APP_DIR}")
print(f"    {PYTHON} server_prod.py")
print("\n  访问地址: http://8.136.142.132")
ssh.close()
