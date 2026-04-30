import paramiko

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect('8.136.142.132', port=22, username='administrator', password='Hbp20010408', timeout=15)

def run(cmd):
    stdin, stdout, stderr = ssh.exec_command(cmd)
    out = stdout.read().decode('gbk', errors='replace')
    err = stderr.read().decode('gbk', errors='replace')
    return (out + err).strip()

PY = r'"C:\Program Files\Python312\python.exe"'

# Step 1: Check if vc_redist exists anywhere
print("=== 查找 vc_redist ===")
print(run("dir /s /b C:\\vc_redist* 2>&1"))

# Step 2: Use a known-good Microsoft direct link
print("\n=== 下载 VC++ Redist (微软直链) ===")
url = "https://download.visualstudio.microsoft.com/download/pr/9c5a0e69-6c6a-4e23-a54f-ef42f5f4e77c/3EB0C945D9A4AEE0ECA1FD827C2AACE9B7BD1F0B70E84334E26BD2F2E2CF66B9/VC_redist.x64.exe"
cmd = f'curl.exe -L -o C:\\vc_redist.x64.exe "{url}"'
print(run(cmd))

# Step 3: Verify file
print("\n=== 验证文件 ===")
print(run("dir C:\\vc_redist.x64.exe 2>&1"))

# Step 4: Check file size with Python
check_cmd = f'{PY} -c "import os; f=r\"C:\\\\vc_redist.x64.exe\"; print(os.path.getsize(f) if os.path.exists(f) else 0)"'
print(run(check_cmd))

# Step 5: Install
print("\n=== 安装 VC++ Redist ===")
print(run("C:\\vc_redist.x64.exe /quiet /norestart 2>&1"))
print("Install command executed")

# Step 6: Wait a bit and verify
import time
time.sleep(3)

print("\n=== 验证 PyTorch ===")
result = run(f'{PY} -c "import torch; print(\"torch\", torch.__version__)" 2>&1')
print(result)

ssh.close()
