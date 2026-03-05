#!/bin/bash
# 蜂群算力 P2P Demo 启动脚本

echo "🐝 蜂群算力 P2P Demo"
echo "====================="

# 安装依赖
echo "[1/3] 安装依赖..."
pip3 install websockets --break-system-packages -q 2>/dev/null

# 启动引导服务器
echo "[2/3] 启动引导服务器 (端口 8765)..."
cd "$(dirname "$0")"
python3 bootstrap/server.py --port 8765 &
SERVER_PID=$!

sleep 2

# 启动测试客户端
echo "[3/3] 启动测试客户端..."
python3 test_p2p.py

# 清理
kill $SERVER_PID 2>/dev/null

echo "Done!"
