"""
蜂群算力 - P2P 引导服务器
功能：节点注册、发现、任务广播
"""
import asyncio
import json
import uuid
import time
from datetime import datetime
from dataclasses import dataclass, field
from typing import Set, Dict, Optional
import websockets
from websockets import WebSocketServerProtocol


@dataclass
class Node:
    """节点"""
    id: str
    wallet: str
    role: str  # publisher | miner
    ws: WebSocketServerProtocol
    registered_at: float = field(default_factory=time.time)
    last_seen: float = field(default_factory=time.time)


class BootstrapServer:
    """引导服务器"""
    
    def __init__(self, host: str = "0.0.0.0", port: int = 8765):
        self.host = host
        self.port = port
        self.nodes: Dict[str, Node] = {}
        self.tasks: Dict[str, dict] = {}
    
    async def register(self, ws: WebSocketServerProtocol, data: dict) -> dict:
        """节点注册"""
        node_id = data.get("node_id") or str(uuid.uuid4())
        wallet = data.get("wallet", "")
        role = data.get("role", "miner")
        
        node = Node(id=node_id, wallet=wallet, role=role, ws=ws)
        self.nodes[node_id] = node
        
        print(f"✅ 节点注册: {node_id} ({role})")
        
        # 返回节点列表
        peers = [
            {"id": n.id, "role": n.role, "wallet": n.wallet}
            for n in self.nodes.values() if n.id != node_id
        ]
        
        return {
            "type": "registered",
            "node_id": node_id,
            "peers": peers,
            "tasks": list(self.tasks.values())
        }
    
    async def handle_message(self, ws: WebSocketServerProtocol, data: dict):
        """处理消息"""
        msg_type = data.get("type")
        
        # 找到节点
        node = None
        for n in self.nodes.values():
            if n.ws == ws:
                node = n
                break
        
        if not node:
            return
        
        node.last_seen = time.time()
        
        if msg_type == "register":
            return await self.register(ws, data)
        
        elif msg_type == "publish_task":
            return await self.handle_publish_task(node, data)
        
        elif msg_type == "bid":
            return await self.handle_bid(node, data)
        
        elif msg_type == "task_result":
            return await self.handle_task_result(node, data)
        
        elif msg_type == "heartbeat":
            return {"type": "heartbeat_ack"}
        
        elif msg_type == "get_peers":
            peers = [
                {"id": n.id, "role": n.role, "wallet": n.wallet}
                for n in self.nodes.values() if n.id != node.id
            ]
            return {"type": "peers", "peers": peers}
    
    async def handle_publish_task(self, node: Node, data: dict) -> dict:
        """处理任务发布"""
        task = {
            "id": str(uuid.uuid4()),
            "publisher_id": node.id,
            "publisher_wallet": node.wallet,
            "model_hash": data.get("model_hash", ""),
            "input_sample": data.get("input_sample", ""),
            "max_price": data.get("max_price", 0.5),
            "status": "pending",
            "bids": [],
            "created_at": datetime.now().isoformat()
        }
        
        self.tasks[task["id"]] = task
        print(f"📝 任务发布: {task['id']} by {node.id}")
        
        # 广播给所有矿工
        await self.broadcast_task(task, exclude=node.id)
        
        return {"type": "task_published", "task": task}
    
    async def handle_bid(self, node: Node, data: dict) -> dict:
        """处理竞价"""
        task_id = data.get("task_id")
        price = data.get("price", 0.1)
        
        task = self.tasks.get(task_id)
        if not task:
            return {"type": "error", "message": "Task not found"}
        
        if task["status"] != "pending":
            return {"type": "error", "message": "Task not pending"}
        
        bid = {
            "miner_id": node.id,
            "miner_wallet": node.wallet,
            "price": price,
            "created_at": datetime.now().isoformat()
        }
        
        task["bids"].append(bid)
        print(f"💰 竞价: {task_id} by {node.id} @ {price}")
        
        # 通知发包方
        await self.notify_node(task["publisher_id"], {
            "type": "new_bid",
            "task_id": task_id,
            "bid": bid
        })
        
        return {"type": "bid_accepted", "bid": bid}
    
    async def handle_task_result(self, node: Node, data: dict) -> dict:
        """处理任务结果"""
        task_id = data.get("task_id")
        result = data.get("result", "")
        
        task = self.tasks.get(task_id)
        if not task:
            return {"type": "error", "message": "Task not found"}
        
        task["result"] = result
        task["status"] = "completed"
        task["miner_id"] = node.id
        task["completed_at"] = datetime.now().isoformat()
        
        print(f"✅ 任务完成: {task_id} by {node.id}")
        
        # 通知发包方
        await self.notify_node(task["publisher_id"], {
            "type": "task_completed",
            "task_id": task_id,
            "result": result,
            "miner_id": node.id
        })
        
        return {"type": "result_received"}
    
    async def broadcast_task(self, task: dict, exclude: str = None):
        """广播任务给所有矿工"""
        for node in self.nodes.values():
            if node.id != exclude and node.role == "miner":
                try:
                    await node.ws.send(json.dumps({
                        "type": "new_task",
                        "task": task
                    }))
                except:
                    pass
    
    async def notify_node(self, node_id: str, message: dict):
        """通知指定节点"""
        node = self.nodes.get(node_id)
        if node:
            try:
                await node.ws.send(json.dumps(message))
            except:
                pass
    
    async def handle(self, ws: WebSocketServerProtocol):
        """处理连接"""
        print(f"🔗 新连接: {ws.remote_address}")
        
        try:
            async for message in ws:
                data = json.loads(message)
                response = await self.handle_message(ws, data)
                
                if response:
                    await ws.send(json.dumps(response))
        
        except websockets.exceptions.ConnectionClosed:
            # 移除断开的节点
            for node_id, node in list(self.nodes.items()):
                if node.ws == ws:
                    del self.nodes[node_id]
                    print(f"❌ 节点断开: {node_id}")
    
    async def start(self):
        """启动服务器"""
        print(f"🚀 引导服务器启动: ws://{self.host}:{self.port}")
        async with websockets.serve(self.handle, self.host, self.port):
            await asyncio.Future()  # 永久运行


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    
    server = BootstrapServer(host=args.host, port=args.port)
    asyncio.run(server.start())


if __name__ == "__main__":
    main()
