"""
蜂群算力 - P2P 客户端
功能：连接引导服务器、发布任务、抢单、执行
"""
import asyncio
import json
import uuid
import time
import threading
from datetime import datetime
from typing import Optional, Callable
import websockets
from websockets import WebSocketClientProtocol


class P2PClient:
    """P2P 客户端"""
    
    def __init__(
        self,
        server_url: str = "ws://localhost:8765",
        wallet: str = None,
        role: str = "miner",
        on_task_received: Callable = None,
        on_result_received: Callable = None
    ):
        self.server_url = server_url
        self.wallet = wallet or f"0x{uuid.uuid4().hex[:40]}"
        self.role = role
        self.node_id = None
        self.ws: Optional[WebSocketClientProtocol] = None
        self.running = False
        self.tasks = {}
        
        # 回调
        self.on_task_received = on_task_received
        self.on_result_received = on_result_received
    
    async def connect(self) -> bool:
        """连接引导服务器"""
        try:
            self.ws = await websockets.connect(self.server_url)
            
            # 注册
            await self.ws.send(json.dumps({
                "type": "register",
                "wallet": self.wallet,
                "role": self.role,
                "node_id": self.node_id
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
            
            if self.on_task_received:
                self.on_task_received(task)
        
        elif msg_type == "new_bid":
            print(f"💰 收到新竞价: {data.get('bid')}")
        
        elif msg_type == "task_completed":
            print(f"✅ 任务完成: {data.get('task_id')}")
            
            if self.on_result_received:
                self.on_result_received(data.get("task_id"), data.get("result"))
        
        elif msg_type == "peers":
            print(f"👥 节点列表: {len(data.get('peers', []))}")
    
    # ========== 业务操作 ==========
    
    async def publish_task(self, model_hash: str, input_sample: str, max_price: float = 0.5) -> Optional[dict]:
        """发布任务"""
        if self.role != "publisher":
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
        if self.role != "miner":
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
        if self.ws:
            await self.ws.close()


# ========== 简化 API ==========

class HiveP2P:
    """简化版 P2P 接口"""
    
    def __init__(self, server_url: str = "ws://localhost:8765", role: str = "miner"):
        self.server_url = server_url
        self.role = role
        self.client: Optional[P2PClient] = None
        self._loop = None
        self._thread = None
    
    def start(self):
        """启动"""
        def run():
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)
            self._loop.run_until_complete(self._run())
        
        self._thread = threading.Thread(target=run, daemon=True)
        self._thread.start()
        
        # 等待连接
        time.sleep(1)
    
    async def _run(self):
        self.client = P2PClient(
            server_url=self.server_url,
            role=self.role,
            on_task_received=self._on_task
        )
        
        if await self.client.connect():
            await self.client.listen()
    
    def _on_task(self, task):
        """收到任务回调"""
        print(f"📥 回调: 收到任务 {task['id']}")
    
    def publish_task(self, model_hash: str, input_sample: str, max_price: float = 0.5) -> Optional[str]:
        """发布任务"""
        if not self.client:
            return None
        
        # 在新事件循环中执行
        async def _publish():
            return await self.client.publish_task(model_hash, input_sample, max_price)
        
        return asyncio.run_coroutine_threadsafe(_publish(), self._loop).result(timeout=10)
    
    def bid_task(self, task_id: str, price: float = 0.1) -> bool:
        """竞价"""
        if not self.client:
            return False
        
        async def _bid():
            return await self.client.bid_task(task_id, price)
        
        return asyncio.run_coroutine_threadsafe(_bid(), self._loop).result(timeout=10)
    
    def submit_result(self, task_id: str, result: str) -> bool:
        """提交结果"""
        if not self.client:
            return False
        
        async def _submit():
            return await self.client.submit_result(task_id, result)
        
        return asyncio.run_coroutine_threadsafe(_submit(), self._loop).result(timeout=10)
    
    def stop(self):
        """停止"""
        if self.client:
            self.client.running = False


# ========== 测试 ==========

async def test_publisher():
    """测试发包方"""
    client = P2PClient(server_url="ws://localhost:8765", role="publisher")
    
    if await client.connect():
        # 发布任务
        task = await client.publish_task(
            model_hash="sha256-test",
            input_sample="Hello AI",
            max_price=0.5
        )
        print(f"发布任务: {task}")
        
        # 等待
        await asyncio.sleep(5)
        
        await client.close()


async def test_miner():
    """测试矿工"""
    client = P2PClient(server_url="ws://localhost:8765", role="miner")
    
    if await client.connect():
        # 监听任务
        print("等待任务...")
        await asyncio.sleep(30)
        
        await client.close()


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("用法: python client.py <publisher|miner>")
        sys.exit(1)
    
    role = sys.argv[1]
    
    if role == "publisher":
        asyncio.run(test_publisher())
    else:
        asyncio.run(test_miner())
