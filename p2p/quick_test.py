#!/usr/bin/env python3
"""
蜂群算力 P2P Demo - 快速测试
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from p2p.bootstrap.server import BootstrapServer
from p2p.node import P2PNode


async def quick_test():
    """快速测试"""
    print("🐝 P2P Demo 快速测试")
    print("-" * 40)
    
    # 1. 启动服务器
    print("[1] 启动引导服务器...")
    server = BootstrapServer("127.0.0.1", 8767)
    server_task = asyncio.create_task(server.start())
    await asyncio.sleep(0.5)
    print("    ✅ 服务器启动\n")
    
    # 2. 发包方
    print("[2] 发包方连接...")
    pub = P2PNode("ws://127.0.0.1:8767", "0xPub", "publisher", False)
    if await pub.connect():
        print("    ✅ 发包方已连接\n")
    
    # 3. 矿工
    print("[3] 矿工连接...")
    miner = P2PNode("ws://127.0.0.1:8767", "0xMiner", "miner", False)
    if await miner.connect():
        print("    ✅ 矿工已连接\n")
    
    miner_task = asyncio.create_task(miner.listen())
    
    # 4. 发布任务
    print("[4] 发布任务...")
    task = await pub.publish_task("sha256-test", "Hello AI", 0.5)
    print(f"    ✅ 任务: {task['id']}\n")
    
    # 5. 等待执行
    print("[5] 等待矿工执行...")
    await asyncio.sleep(2)
    
    # 6. 清理
    print("[6] 清理...")
    await pub.close()
    await miner.close()
    miner_task.cancel()
    server_task.cancel()
    
    print("\n" + "=" * 40)
    print("🎉 测试完成!")
    print("=" * 40)


if __name__ == "__main__":
    asyncio.run(quick_test())
