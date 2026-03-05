@echo off
echo 启动蜂群算力矿工客户端...
echo.

:: 激活虚拟环境
call venv\Scripts\activate.bat

:: 检查依赖
python -c "import torch, transformers, httpx" 2>nul
if errorlevel 1 (
    echo ❌ 依赖未安装，请先运行 install.bat
    pause
    exit /b 1
)

:: 启动客户端
python windows_miner.py --api http://localhost:8000
pause
