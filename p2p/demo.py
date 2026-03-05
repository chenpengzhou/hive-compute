#!/usr/bin/env python3
"""
蜂群算力 P2P Demo - 完整流程演示
同时启动：1个引导服务器 + 1个发包方 + 1个矿工
"""
import asyncio
import sys
import os

# 添加路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from p2p.bootstrap.server import BootstrapServer
from p2p.node import P2PNode


async def demo():
    """Demo 演示"""
    
    print("=" * 60)
    print("🐝 蜂群算力 P2P Demo - 完整流程演示")
    print("=" * 60)
    
    # ========== 1. 启动引导服务器 ==========
    print("\n📡 启动引导服务器...")
    bootstrap = BootstrapServer(host="127.0.0.1", port=8765)
    
    server_task = asyncio.create_task(bootstrap.start())
    await asyncio.sleep(1)
    print("✅ 引导服务器已启动 (ws://127.0.0.1:8765)")
    
    # ========== 2. 启动发包方 ==========
    print("\n👤 启动发包方节点...")
    publisher = P2PNode(
        server_url="ws://127.0.0.1:8765",
        wallet="0xPublisher001",
        role="publisher",
        gpu_enabled=False
    )
    
    if await publisher.connect():
        print("✅ 发包方已连接")
    else:
        print("❌ 发包方连接失败")
        return
    
    # ========== 3. 启动矿工 ==========
    print("\n⛏️ 启动矿工节点...")
    miner = P2PNode(
        server_url="ws://127.0.0.1:8765",
        wallet="0xMiner001",
        role="miner",
        gpu_enabled=False  # Demo 用模拟推理
    )
    
    if await miner.connect():
        print("✅ 矿工已连接")
    else:
        print("❌ 矿工连接失败")
        return
    
    # 启动监听
    miner_listener = asyncio.create_task(miner.listen())
    
    # 等待节点发现
    await asyncio.sleep(0.5)
    
    # ========== 4. 发包方发布任务 ==========
    print("\n" + "-" * 40)
    print("📝 发包方发布任务...")
    print("-" * 40)
    
    task = await publisher.publish_task(
        model_hash="sha256-qwen2-0.5b",
        input_sample="Hello, what is artificial intelligence?",
        max_price=0.5
    )
    
    if task:
        print(f"✅ 任务已发布: {task['id']}")
    else:
        print("❌ 任务发布失败")
        return
    
    # ========== 5. 矿工竞价 ==========
    print("\n" + "-" * 40)
    print("💰 矿工竞价...")
    print("-" * 40)
    
    bid_ok = await miner.bid_task(task["id"], 0.3)
    if bid_ok:
        print("✅ 竞价成功")
    else:
        print("❌ 竞价失败")
    
    # 等待接受
    await asyncio.sleep(0.5)
    
    # ========== 6. 模拟执行 ==========
    print("\n" + "-" * 40)
    print("⚡ 任务执行...")
    print("-" * 40)
    
    # 模拟 GPU 推理
    print("   (模拟推理中...)")
    await asyncio.sleep(1)
    result = "[Simulated AI Response] Artificial Intelligence is..."
    print(f"   ✅ 推理完成: {result[:40]}...")
    
    # ========== 7. 提交结果 ==========
    print("\n" + "-" * 40)
    print("📤 提交结果...")
    print("-" * 40)
    
    submit_ok = await miner.submit_result(task["id"], result)
    if submit_ok:
        print("✅ 结果已提交")
    else:
        print("❌ 提交失败")
    
    # 等待结果传播
    await asyncio.sleep(1)
    
    # ========== 8. 清理 ==========
    print("\n" + "=" * 60)
    print("🧹 清理资源...")
    print("=" * 60)
    
    await publisher.close()
    await miner.close()
    miner_listener.cancel()
    server_task.cancel()
    
    print("\n🎉 Demo 演示完成!")
    print("\n📋 流程总结:")
    print("   1. 引导服务器启动 ✓")
    print("   2. 节点注册连接 ✓")
    print("   3. 任务发布广播 ✓")
    print("   4. 矿工竞价 ✓")
    print("   5. 任务执行 ✓")
    print("   6. 结果提交 ✓")
    print("   7. 发包方确认 ✓")


if __name__ == "__main__":
    try:
        asyncio.run(demo())
    except KeyboardInterrupt:
        print("\n\nDemo 被中断")
    except Exception as e:
        print(f"\n\n❌ Demo 失败: {e}")
