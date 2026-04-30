@echo off
chcp 65001 >nul
title CloudClear AI Server
cd /d "%~dp0"

echo ============================================
echo   CloudClear AI - 智能遥感图像去云服务
echo ============================================
echo.

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未找到 Python，请先安装 Python 3.8+
    pause
    exit /b 1
)

echo Python:
python --version
echo.

REM 检查关键包
python -c "import flask; import torch; import cv2; import PIL; import numpy" >nul 2>&1
if %errorlevel% neq 0 (
    echo [提示] 缺少依赖包，正在安装...
    echo.
    echo 如果安装 PyTorch 失败，请手动安装 CPU 版本:
    echo   pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
    echo.
    pip install flask pillow opencv-python numpy werkzeug einops
    pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
    echo.
)

echo 启动服务器...
echo   访问地址: http://localhost:5000
echo   按 Ctrl+C 停止服务器
echo ============================================
echo.

python app.py
pause
