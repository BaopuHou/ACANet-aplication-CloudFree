"""Final setup script - runs via SSH on the Windows server"""
import paramiko
import time

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect('8.136.142.132', port=22, username='administrator', password='Hbp20010408', timeout=30)

def run(cmd):
    stdin, stdout, stderr = ssh.exec_command(cmd)
    out = stdout.read().decode('gbk', errors='replace')
    err = stderr.read().decode('gbk', errors='replace')
    return (out + err).strip()

PY = r'"C:\Program Files\Python312\python.exe"'

# Step 1: Use Python's urllib to download VC++ redist (most reliable)
print("Step 1: Download VC++ redist via Python...")
dl_script = """
import urllib.request
url = "https://aka.ms/vs/17/release/vc_redist.x64.exe"
print("Downloading...")
urllib.request.urlretrieve(url, r"C:\\vc_redist.x64.exe")
import os
size = os.path.getsize(r"C:\\vc_redist.x64.exe")
print(f"Downloaded: {size} bytes")
"""
# Write script to server
cmd = f'echo {dl_script} > C:\\dl_vc.py'
# Actually this won't work with multiline. Let me use a different approach.

# Use urllib directly in Python
py_dl = (
    f'{PY} -c '
    '"import urllib.request; '
    'urllib.request.urlretrieve(\\"https://aka.ms/vs/17/release/vc_redist.x64.exe\\", \\"C:\\\\vc_redist.x64.exe\\"); '
    'import os; '
    'print(\\"Size:\\", os.path.getsize(\\"C:\\\\vc_redist.x64.exe\\"))"'
)
result = run(py_dl)
print("Download result:", result)

# Step 2: Install
print("\nStep 2: Install VC++...")
result = run("C:\\vc_redist.x64.exe /quiet /norestart")
print("Install:", result if result else "OK")

time.sleep(3)

# Step 3: Reinstall PyTorch
print("\nStep 3: Install PyTorch...")
result = run(f'{PY} -m pip install torch torchvision -i https://pypi.tuna.tsinghua.edu.cn/simple/ --trusted-host pypi.tuna.tsinghua.edu.cn -q')
print(result[-200:] if len(result) > 200 else result)

# Step 4: Verify
print("\nStep 4: Verify PyTorch...")
result = run(f'{PY} -c "import torch; print(\"torch version:\", torch.__version__)"')
print(result)

ssh.close()
