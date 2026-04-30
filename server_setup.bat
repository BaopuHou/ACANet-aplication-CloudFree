@echo off
chcp 65001 >nul
echo ============================================
echo CloudClear Server Setup
echo ============================================

set PY="C:\Program Files\Python312\python.exe"

echo [1/4] Downloading VC++ Redist...
%PY% -c "import urllib.request; urllib.request.urlretrieve('https://aka.ms/vs/17/release/vc_redist.x64.exe', r'C:\vc_redist.x64.exe'); import os; print('Size:', os.path.getsize(r'C:\vc_redist.x64.exe'), 'bytes')"

echo [2/4] Installing VC++ Redist...
C:\vc_redist.x64.exe /quiet /norestart
echo Done.

echo [3/4] Installing PyTorch...
%PY% -m pip install torch torchvision -i https://pypi.tuna.tsinghua.edu.cn/simple/ --trusted-host pypi.tuna.tsinghua.edu.cn -q
echo Done.

echo [4/4] Verifying...
%PY% -c "import torch; print('torch', torch.__version__)"
echo.
echo ============================================
echo Setup Complete!
echo Starting server...
echo ============================================
cd /d C:\cloudclear
%PY% server_prod.py
