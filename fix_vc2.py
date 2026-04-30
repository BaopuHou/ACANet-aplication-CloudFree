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

# Use PowerShell to download with proper redirect handling
print("=== PowerShell 下载 VC++ Redist ===")
ps_cmd = (
    'powershell -Command "'
    '[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; '
    'Invoke-WebRequest -Uri https://aka.ms/vs/17/release/vc_redist.x64.exe '
    '-OutFile C:\\vc_redist.x64.exe"'
)
print(run(ps_cmd))

# Check
print("\n=== 文件检查 ===")
check = f'{PY} -c "import os; sz=os.path.getsize(r\"C:\\\\vc_redist.x64.exe\") if os.path.exists(r\"C:\\\\vc_redist.x64.exe\") else 0; print(f\"Size: {sz} bytes\")" 2>&1'
print(run(check))

# Install
print("\n=== 安装 ===")
print(run("C:\\vc_redist.x64.exe /quiet /norestart 2>&1"))

# Wait
import time
time.sleep(5)

# Verify
print("\n=== 安装 PyTorch (清华镜像) ===")
out = run(f'{PY} -m pip install torch torchvision -i https://pypi.tuna.tsinghua.edu.cn/simple/ --trusted-host pypi.tuna.tsinghua.edu.cn -q 2>&1')
print(out[-300:] if len(out) > 300 else out)

print("\n=== 验证 PyTorch ===")
result = run(f'{PY} -c "import torch; print(\"torch\", torch.__version__)" 2>&1')
print(result)

ssh.close()
