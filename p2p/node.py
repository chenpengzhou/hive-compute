"""
蜂群算力 - P2P 节点（集成 GPU 推理）
支持：任务接收 → GPU 执行 → 结果提交
"""
import asyncio
import json
import uuid
import time
import sys
import os
from datetime import datetime
from typing import Optional, Callable
import websockets
from websockets import WebSocketClientProtocol


class P2PNode:
    """P2P 节点（支持 GPU 推理）"""
    
    def __init__(
        self,
        server_url: str = "ws://localhost:8765",
        wallet: str = None,
        role: str = "miner",  # publisher, miner, both
        gpu_enabled: bool = True
    ):
        self.server_url = server_url
        self.wallet = wallet or f"0x{uuid.uuid4().hex[:40]}"
        self.role = role
        self.node_id = None
        self.ws: Optional[WebSocketClientProtocol] = None
        self.running = False
        self.tasks = {}
        
        # GPU 引擎
        self.gpu_enabled = gpu_enabled
        self.gpu_engine = None
        
        # 回调
        self.on_task_received = None
        self.on_result_received = None
    
    def init_gpu(self):
        """初始化 GPU"""
        if not self.gpu_enabled:
            print("⚠️ GPU 已禁用")
            return
        
        try:
            # 尝试导入 GPU 引擎
            sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'worker'))
            from gpu_engine import GPUEngine
            
            self.gpu_engine = GPUEngine(model_key="qwen2-0.5b")
            print("✅ GPU 引擎已初始化")
        except Exception as e:
            print(f"⚠️ GPU 引擎初始化失败: {e}")
            print("   将使用模拟推理")
            self.gpu_engine = None
    
    async def connect(self) -> bool:
        """连接引导服务器"""
        try:
            self.ws = await websockets.connect(self.server_url)
            
            # 注册
            await self.ws.send(json.dumps({
                "type": "register",
                "wallet": self.wallet,
                "role": self.role
            }))
            
            # 等待注册响应
            response = await asyncio.wait_for(self.ws.recv(), timeout=10)
            data = json.loads(response)
            
            if data.get("type") == "registered":
                self.node_id = data["node_id"]
                self.running = True
                print(f"✅ 已连接: {self.node_id} ({self.role})")
                return True
            
        except Exception as e:
            print(f"❌ 连接失败: {e}")
        
        return False
    
    async def listen(self):
        """监听消息"""
        try:
            async for message in self.ws:
                await self.handle_message(json.loads(message))
        except websockets.exceptions.ConnectionClosed:
            print("❌ 连接断开")
            self.running = False
    
    async def handle_message(self, data: dict):
        """处理接收到的消息"""
        msg_type = data.get("type")
        
        if msg_type == "new_task":
            task = data.get("task", {})
            self.tasks[task["id"]] = task
            print(f"📥 收到新任务: {task['id']}")
            print(f"   模型: {task.get('model_hash')}")
            print(f"   输入: {task.get('input_sample')}")
            
            # 自动执行（矿工模式）
            if self.role in ["miner", "both"]:
                await self.execute_and_submit(task)
            
            if self.on_task_received:
                self.on_task_received(task)
        
        elif msg_type == "bid_accepted":
            print(f"✅ 竞价被接受: {data.get('bid', {})}")
        
        elif msg_type == "task_completed":
            print(f"✅ 任务完成: {data.get('task_id')}")
            if self.on_result_received:
                self.on_result_received(data.get("task_id"), data.get("result"))
    
    async def execute_and_submit(self, task: dict):
        """执行任务并提交结果"""
        task_id = task["id"]
        input_text = task.get("input_sample", "")
        
        print(f"\n⚡ 开始执行任务: {task_id}")
        
        try:
            # GPU 推理
            if self.gpu_engine:
                print("   🔧 使用 GPU 推理...")
                result = self.gpu_engine.infer(input_text)
            else:
                # 模拟推理
                print("   🔧 模拟推理...")
                await asyncio.sleep(1)
                result = f"[Simulated] Processed: {input_text}"
            
            print(f"   ✅ 结果: {result[:50]}...")
            
            # 提交结果
            await self.submit_result(task_id, result)
            
        except Exception as e:
            print(f"   ❌ 执行失败: {e}")
    
    # ========== 业务操作 ==========
    
    async def publish_task(self, model_hash: str, input_sample: str, max_price: float = 0.5) -> Optional[dict]:
        """发布任务"""
        if self.role not in ["publisher", "both"]:
            print("⚠️ 只有发包方可以发布任务")
            return None
        
        await self.ws.send(json.dumps({
            "type": "publish_task",
            "model_hash": model_hash,
            "input_sample": input_sample,
            "max_price": max_price
        }))
        
        response = await self.ws.recv()
        data = json.loads(response)
        
        if data.get("type") == "task_published":
            task = data.get("task")
            self.tasks[task["id"]] = task
            print(f"📝 任务已发布: {task['id']}")
            return task
        
        return None
    
    async def bid_task(self, task_id: str, price: float) -> bool:
        """竞价"""
        if self.role not in ["miner", "both"]:
            print("⚠️ 只有矿工可以竞价")
            return False
        
        await self.ws.send(json.dumps({
            "type": "bid",
            "task_id": task_id,
            "price": price
        }))
        
        response = await self.ws.recv()
        data = json.loads(response)
        
        return data.get("type") == "bid_accepted"
    
    async def submit_result(self, task_id: str, result: str) -> bool:
        """提交结果"""
        await self.ws.send(json.dumps({
            "type": "task_result",
            "task_id": task_id,
            "result": result
        }))
        
        response = await self.ws.recv()
        data = json.loads(response)
        
        return data.get("type") == "result_received"
    
    async def get_peers(self) -> list:
        """获取节点列表"""
        await self.ws.send(json.dumps({"type": "get_peers"}))
        response = await self.ws.recv()
        data = json.loads(response)
        return data.get("peers", [])
    
    async def close(self):
        """关闭连接"""
        self.running = False
        if self.gpu_engine:
            self.gpu_engine.unload()
        if self.ws:
            await self.ws.close()


# ========== 主程序 ==========

async def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="蜂群算力 P2P 节点")
    parser.add_argument("--server", default="ws://localhost:8765", help="引导服务器地址")
    parser.add_argument("--role", choices=["publisher", "miner", "both"], default="miner", help="角色")
    parser.add_argument("--wallet", help="钱包地址")
    parser.add_argument("--no-gpu", action="store_true", help="禁用 GPU")
    parser.add_argument("--publish", help="发布任务（仅发包方）")
    
    args = parser.parse_args()
    
    # 创建节点
    node = P2PNode(
        server_url=args.server,
        wallet=args.wallet,
        role=args.role,
        gpu_enabled=not args.no_gpu
    )
    
    # 初始化 GPU
    if node.gpu_enabled and args.role in ["miner", "both"]:
        node.init_gpu()
    
    # 连接
    if not await node.connect():
        print("连接失败，退出")
        return
    
    # 启动监听
    listener = asyncio.create_task(node.listen())
    
    # 发布任务（可选）
    if args.publish and args.role in ["publisher", "both"]:
        await node.publish_task(
            model_hash="sha256-qwen",
            input_sample=args.publish,
            max_price=0.5
        )
    
    # 等待
    print("\n按 Ctrl+C 退出...")
    try:
        await asyncio.Future()
    except KeyboardInterrupt:
        pass
    finally:
        await node.close()
        listener.cancel()


if __name__ == "__main__":
    asyncio.run(main())
