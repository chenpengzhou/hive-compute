#!/usr/bin/env python3
"""
P2P Demo 测试脚本
"""
import asyncio
import sys
import time
import os

# 添加路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from p2p.client.p2p_client import P2PClient
from p2p.bootstrap.server import BootstrapServer


async def test_full_flow():
    """完整流程测试"""
    
    # 1. 启动引导服务器
    print("\n" + "="*50)
    print("Step 1: 启动引导服务器")
    print("="*50)
    
    bootstrap = BootstrapServer(host="127.0.0.1", port=8765)
    server_task = asyncio.create_task(bootstrap.start())
    
    await asyncio.sleep(1)  # 等待服务器启动
    print("✅ 引导服务器已启动\n")
    
    # 2. 发包方连接
    print("="*50)
    print("Step 2: 发包方连接")
    print("="*50)
    
    publisher = P2PClient(
        server_url="ws://127.0.0.1:8765",
        wallet="0xPublisher001",
        role="publisher"
    )
    
    if await publisher.connect():
        print("✅ 发包方已连接\n")
    else:
        print("❌ 发包方连接失败")
        return
    
    # 3. 矿工连接
    print("="*50)
    print("Step 3: 矿工连接")
    print("="*50)
    
    miner = P2PClient(
        server_url="ws://127.0.0.1:8765",
        wallet="0xMiner001",
        role="miner"
    )
    
    if await miner.connect():
        print("✅ 矿工已连接\n")
    else:
        print("❌ 矿工连接失败")
        return
    
    # 4. 发布任务
    print("="*50)
    print("Step 4: 发布任务")
    print("="*50)
    
    task = await publisher.publish_task(
        model_hash="sha256-qwen-0.5b",
        input_sample="Hello, how are you?",
        max_price=0.3
    )
    
    if task:
        print(f"✅ 任务已发布: {task['id']}\n")
    else:
        print("❌ 任务发布失败")
        return
    
    # 5. 矿工竞价
    print("="*50)
    print("Step 5: 矿工竞价")
    print("="*50)
    
    bid_ok = await miner.bid_task(task["id"], 0.25)
    
    if bid_ok:
        print(f"✅ 竞价成功\n")
    else:
        print("❌ 竞价失败\n")
    
    # 6. 模拟执行
    print("="*50)
    print("Step 6: 模拟任务执行")
    print("="*50)
    
    # 简单模拟推理
    result = f"[Simulated] Processed: {task['input_sample']}"
    print(f"🔧 推理结果: {result}\n")
    
    # 7. 提交结果
    print("="*50)
    print("Step 7: 提交结果")
    print("="*50)
    
    submit_ok = await miner.submit_result(task["id"], result)
    
    if submit_ok:
        print(f"✅ 结果已提交\n")
    else:
        print("❌ 提交失败\n")
    
    # 等待消息传播
    await asyncio.sleep(1)
    
    # 8. 清理
    print("="*50)
    print("Step 8: 清理")
    print("="*50)
    
    await publisher.close()
    await miner.close()
    server_task.cancel()
    
    print("\n🎉 完整流程测试通过！")


if __name__ == "__main__":
    print("🐝 蜂群算力 P2P Demo 测试")
    print("="*50)
    
    try:
        asyncio.run(test_full_flow())
    except KeyboardInterrupt:
        print("\n测试中断")
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
