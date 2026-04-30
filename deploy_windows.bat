@echo off
chcp 65001 >nul
title CloudClear AI — Windows Server 部署脚本
cd /d "%~dp0"

echo ================================================
echo   CloudClear AI — Windows Server 一键部署
echo ================================================
echo.

:: ── 1. 安装 Python (如果没有) ──────────────────────
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [1/6] 正在下载并安装 Python 3.12...
    curl -o "%TEMP%\python-installer.exe" https://www.python.org/ftp/python/3.12.5/python-3.12.5-amd64.exe
    "%TEMP%\python-installer.exe" /quiet InstallAllUsers=1 PrependPath=1 Include_test=0
    del "%TEMP%\python-installer.exe"
    echo Python 安装完成，请重新打开命令提示符运行此脚本
    pause
    exit /b
)

echo [1/6] Python 版本:
python --version
echo.

:: ── 2. 创建虚拟环境 ────────────────────────────────
echo [2/6] 创建 Python 虚拟环境...
if not exist "venv" (
    python -m venv venv
)
call venv\Scripts\activate.bat

:: ── 3. 安装依赖 ────────────────────────────────────
echo [3/6] 安装 Python 依赖包 (可能需要几分钟)...
python -m pip install --upgrade pip -q

echo 安装 PyTorch (CPU 版本)...
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu -q

echo 安装其他依赖...
pip install flask waitress pillow opencv-python numpy werkzeug einops -q

echo.
echo 依赖安装完成！
echo.

:: ── 4. 检查模型文件 ────────────────────────────────
echo [4/6] 检查模型文件...
if exist "best.pth" (
    echo 模型文件 best.pth 已就绪 (%best.pth:~0,5% bytes)
    for %%A in (best.pth) do echo   大小: %%~zA bytes
) else (
    echo [警告] 未找到 best.pth 模型文件，将以演示模式运行
)
echo.

:: ── 5. 创建必要目录 ────────────────────────────────
echo [5/6] 创建上传和结果目录...
if not exist "uploads" mkdir uploads
if not exist "results" mkdir results

:: ── 6. 配置 Windows 防火墙 ─────────────────────────
echo [6/6] 配置 Windows 防火墙 (允许端口 80)...
netsh advfirewall firewall add rule name="CloudClear HTTP" dir=in action=allow protocol=TCP localport=80 >nul 2>&1
netsh advfirewall firewall add rule name="CloudClear HTTP 5000" dir=in action=allow protocol=TCP localport=5000 >nul 2>&1
echo 防火墙规则已添加
echo.

:: ── 测试应用能否正常启动 ───────────────────────────
echo 测试应用导入...
python -c "from app import app; print('应用模块加载成功')" 2>&1
if %errorlevel% neq 0 (
    echo [错误] 应用加载失败，请检查上方错误信息
    pause
    exit /b 1
)
echo.

echo ================================================
echo   部署完成！
echo.
echo   启动方式 (选其一):
echo.
echo   [方式1 - 开发测试]
echo     venv\Scripts\python.exe app.py
echo     访问 http://localhost:5000
echo.
echo   [方式2 - 生产模式，端口 80，后台运行]
echo     venv\Scripts\python.exe server_prod.py
echo     访问 http://你的服务器IP
echo.
echo   [方式3 - 注册为 Windows 服务，开机自启]
echo     运行 register_service.bat
echo ================================================
echo.

choice /c 12 /n /m "请选择运行方式 [1=测试模式(5000端口) 2=生产模式(80端口)]: "
if errorlevel 2 goto :production
if errorlevel 1 goto :dev

:dev
echo.
echo 启动开发服务器 (Ctrl+C 停止)...
venv\Scripts\python.exe app.py
goto :end

:production
echo.
echo 启动生产服务器 (端口 80, 关闭窗口即停止)...
echo 请确保以管理员身份运行此脚本!
echo.
venv\Scripts\python.exe server_prod.py

:end
pause
