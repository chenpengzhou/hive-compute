"""
蜂群算力 Demo - 矿工客户端
功能：接收任务 → GPU执行 → 提交结果
"""
import asyncio
import json
import time
import hashlib
from datetime import datetime
from typing import Optional
import httpx


class GPUSimulator:
    """GPU 模拟器 - Demo 用"""
    
    @staticmethod
    def execute(model_hash: str, input_text: str) -> str:
        """
        模拟 GPU 执行推理
        实际部署时替换为 PyTorch/TensorFlow 调用
        """
        print(f"🔧 [GPU] 加载模型: {model_hash[:16]}...")
        time.sleep(0.5)  # 模拟模型加载
        
        print(f"🔧 [GPU] 执行推理，输入: {input_text[:30]}...")
        time.sleep(1.0)  # 模拟推理计算
        
        # 简单的模拟响应
        responses = [
            "I am doing well, thank you for asking!",
            "The weather is nice today.",
            "This is a simulated AI response.",
            "Processing complete. Result ready."
        ]
        result = responses[int(hashlib.md5(input_text.encode()).hexdigest()[0], 16) % len(responses)]
        
        print(f"🔧 [GPU] 推理完成: {result[:30]}...")
        return result


class MinerClient:
    """矿工客户端"""
    
    def __init__(self, api_base: str = "http://localhost:8000", miner_id: str = "miner-001"):
        self.api_base = api_base.rstrip("/")
        self.miner_id = miner_id
        self.running = False
        self.gpu = GPUSimulator()
        self.client = httpx.Client(timeout=30.0)
    
    def close(self):
        self.client.close()
    
    # ========== 任务相关 ==========
    
    def get_pending_tasks(self) -> list[dict]:
        """获取待抢单任务"""
        resp = self.client.get(f"{self.api_base}/api/tasks/pending")
        resp.raise_for_status()
        data = resp.json()
        return data.get("tasks", [])
    
    def get_my_tasks(self) -> list[dict]:
        """获取我的任务（已抢单）"""
        resp = self.client.get(f"{self.api_base}/api/tasks?miner_id={self.miner_id}")
        resp.raise_for_status()
        data = resp.json()
        return data.get("tasks", [])
    
    def bid_task(self, task_id: str, price: float) -> dict:
        """出价抢单"""
        resp = self.client.post(
            f"{self.api_base}/api/tasks/{task_id}/bid",
            json={"task_id": task_id, "price": price}
        )
        resp.raise_for_status()
        return resp.json()
    
    def get_task_detail(self, task_id: str) -> dict:
        """获取任务详情"""
        resp = self.client.get(f"{self.api_base}/api/tasks/{task_id}")
        resp.raise_for_status()
        return resp.json()
    
    # ========== 执行相关 ==========
    
    def execute_task(self, task: dict) -> str:
        """执行任务（GPU 推理）"""
        model_hash = task.get("model_hash")
        input_sample = task.get("input_sample", "")
        
        print(f"\n🚀 开始执行任务: {task['id']}")
        print(f"   模型哈希: {model_hash}")
        print(f"   输入样例: {input_sample}")
        
        # 调用 GPU 执行
        result = self.gpu.execute(model_hash, input_sample)
        
        return result
    
    def submit_result(self, task_id: str, output: str) -> dict:
        """提交结果"""
        resp = self.client.post(
            f"{self.api_base}/api/tasks/{task_id}/submit",
            json={"output": output}
        )
        resp.raise_for_status()
        return resp.json()
    
    # ========== 自动抢单模式 ==========
    
    def auto_bid(self, max_price: float = 0.5):
        """自动抢单"""
        tasks = self.get_pending_tasks()
        if not tasks:
            print("📭 暂无待抢单任务")
            return None
        
        # 抢最便宜的任务
        tasks.sort(key=lambda t: t.get("max_price", 999))
        
        for task in tasks:
            if task.get("max_price", 999) <= max_price:
                try:
                    bid = self.bid_task(task["id"], task["max_price"] * 0.9)  # 9折报价
                    print(f"✅ 抢单成功: {task['id']}, 出价: {bid['price']}")
                    return task
                except Exception as e:
                    print(f"❌ 抢单失败: {e}")
        
        return None
    
    # ========== 自动执行模式 ==========
    
    def process_running_tasks(self):
        """处理运行中的任务"""
        tasks = self.get_my_tasks()
        running = [t for t in tasks if t.get("status") == "running"]
        
        if not running:
            print("📭 暂无执行中的任务")
            return []
        
        completed = []
        for task in running:
            try:
                # 执行推理
                result = self.execute_task(task)
                
                # 提交结果
                submit = self.submit_result(task["id"], result)
                
                print(f"✅ 任务完成: {task['id']}")
                print(f"   混淆验证: {'通过' if submit.get('honey_pot_passed') else '失败'}")
                completed.append(task["id"])
            except Exception as e:
                print(f"❌ 执行失败: {task['id']}, {e}")
        
        return completed
    
    # ========== 主循环 ==========
    
    def run(self, interval: int = 10):
        """运行矿工客户端主循环"""
        self.running = True
        print(f"🔷 矿工客户端启动 (miner_id: {self.miner_id})")
        print(f"   API: {self.api_base}")
        print(f"   轮询间隔: {interval}秒")
        
        cycle = 0
        while self.running:
            cycle += 1
            print(f"\n--- 轮询 #{cycle} ---")
            
            try:
                # 1. 自动抢单
                task = self.auto_bid()
                if task:
                    print(f"🎯 抢到新任务: {task['id']}")
                
                # 2. 执行任务
                self.process_running_tasks()
                
            except Exception as e:
                print(f"❌ 错误: {e}")
            
            # 等待
            time.sleep(interval)
        
        print("🔶 矿工客户端已停止")
    
    def stop(self):
        """停止客户端"""
        self.running = False


# ========== CLI 入口 ==========

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="蜂群算力 - 矿工客户端")
    parser.add_argument("--api", default="http://localhost:8000", help="API 地址")
    parser.add_argument("--miner-id", default="miner-001", help="矿工 ID")
    parser.add_argument("--interval", type=int, default=10, help="轮询间隔(秒)")
    parser.add_argument("--once", action="store_true", help="单次执行")
    
    args = parser.parse_args()
    
    client = MinerClient(api_base=args.api, miner_id=args.miner_id)
    
    try:
        if args.once:
            # 单次执行
            print("🔄 执行单次轮询...")
            client.auto_bid()
            client.process_running_tasks()
        else:
            # 持续运行
            client.run(interval=args.interval)
    finally:
        client.close()


if __name__ == "__main__":
    main()
