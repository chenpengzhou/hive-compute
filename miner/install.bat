@echo off
echo ========================================
echo   蜂群算力 - 矿工客户端一键安装
echo ========================================
echo.

echo [0/5] 检查 Visual C++ Redistributable...
reg query "HKLM\SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64" >nul 2>&1
if errorlevel 1 (
    echo ⚠️ 缺少 Visual C++ Redistributable
    echo    请先下载安装:
    echo    https://aka.ms/vs/17/release/vc_redist.x64.exe
    echo.
    echo    安装完成后重新运行本脚本
    pause
    exit /b 1
)
echo ✅ Visual C++ Redistributable 已安装

echo.
echo [1/5] 检查 Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python 未安装，请先安装 Python 3.9+
    echo    下载地址: https://www.python.org/downloads/
    pause
    exit /b 1
)
echo ✅ Python 已安装

echo.
echo [2/5] 创建虚拟环境...
python -m venv venv
call venv\Scripts\activate.bat
echo ✅ 虚拟环境已创建

echo.
echo [3/5] 安装依赖...
pip install --upgrade pip >nul 2>&1
pip install torch transformers httpx accelerate
if errorlevel 1 (
    echo ⚠️ GPU 版本安装失败，尝试 CPU 版本...
    pip install torch --index-url https://download.pytorch.org/whl/cpu
    pip install transformers httpx accelerate
)
echo ✅ 依赖安装完成

echo.
echo [4/5] 检查 GPU...
python -c "import torch; print('✅ CUDA 可用' if torch.cuda.is_available() else '⚠️ CUDA 不可用，将使用 CPU')"
echo.

echo [5/5] 检查依赖完整性...
python -c "import torch; import transformers; import httpx; import accelerate; print('✅ 所有依赖正常')"
echo.

echo ========================================
echo   安装完成！
echo ========================================
echo.
echo 启动客户端:
echo   call venv\Scripts\activate.bat
echo   python windows_miner.py --api http://你的服务器IP:8000
echo.
pause
