"""
蜂群算力 Worker - 核心执行单元
职责：任务拉取 → GPU 执行 → 结果提交
"""
import asyncio
import time
import signal
import sys
from datetime import datetime
from typing import Optional
import httpx


class GPUEngine:
    """GPU 推理引擎
    
    TODO: 替换为真实 PyTorch/TensorFlow 推理
    """
    
    def __init__(self):
        self.model_loaded = False
        self.model = None
    
    def load_model(self, model_url: str, model_hash: str) -> bool:
        """加载模型"""
        print(f"📦 [GPU] 加载模型 from {model_url}")
        print(f"   Hash: {model_hash}")
        
        # TODO: 真实模型加载
        # self.model = torch.load(model_url)
        
        time.sleep(0.5)  # 模拟加载
        self.model_loaded = True
        return True
    
    def infer(self, input_text: str) -> str:
        """执行推理"""
        if not self.model_loaded:
            raise RuntimeError("Model not loaded")
        
        print(f"🔢 [GPU] 推理中: {input_text[:50]}...")
        
        # TODO: 真实推理
        # output = self.model(input_text)
        
        time.sleep(1.0)  # 模拟推理
        
        # 模拟响应
        result = f"[Simulated AI Response] {input_text.upper()} -> PROCESSED"
        return result
    
    def unload(self):
        """卸载模型释放显存"""
        self.model = None
        self.model_loaded = False
        print("🗑️ [GPU] 模型已卸载")


class Worker:
    """Worker 核心类
    
    核心闭环：拉取任务 → GPU 执行 → 提交结果
    """
    
    def __init__(self, api_url: str = "http://localhost:8000", worker_id: str = "worker-001"):
        self.api_url = api_url.rstrip("/")
        self.worker_id = worker_id
        self.running = False
        self.gpu = GPUEngine()
        self.http = httpx.Client(timeout=60.0)
        self.current_task = None
        
        # 统计
        self.stats = {
            "tasks_completed": 0,
            "tasks_failed": 0,
            "start_time": None
        }
    
    def close(self):
        """关闭资源"""
        self.gpu.unload()
        self.http.close()
    
    # ========== 1. 任务拉取 ==========
    
    def fetch_tasks(self) -> list[dict]:
        """拉取待执行任务"""
        try:
            resp = self.http.get(f"{self.api_url}/api/tasks?status=running&miner_id={self.worker_id}")
            resp.raise_for_status()
            tasks = resp.json().get("tasks", [])
            
            # 过滤出分配给自己的任务
            my_tasks = [t for t in tasks if t.get("miner_id") == self.worker_id]
            return my_tasks
        except Exception as e:
            print(f"❌ 拉取任务失败: {e}")
            return []
    
    # ========== 2. GPU 执行 ==========
    
    def execute_task(self, task: dict) -> str:
        """GPU 执行推理"""
        task_id = task["id"]
        model_hash = task.get("model_hash")
        model_url = task.get("model_url")
        input_text = task.get("input_sample", "")
        
        print(f"\n⚡ [Worker] 开始执行任务 {task_id[:8]}")
        print(f"   模型: {model_hash[:16]}...")
        
        try:
            # 2.1 加载模型
            self.gpu.load_model(model_url, model_hash)
            
            # 2.2 执行推理
            result = self.gpu.infer(input_text)
            
            # 2.3 卸载模型释放资源
            self.gpu.unload()
            
            print(f"✅ [Worker] 推理完成: {result[:50]}...")
            return result
            
        except Exception as e:
            print(f"❌ [Worker] 执行失败: {e}")
            raise
    
    # ========== 3. 结果提交 ==========
    
    def submit_result(self, task_id: str, output: str) -> dict:
        """提交执行结果"""
        try:
            resp = self.http.post(
                f"{self.api_url}/api/tasks/{task_id}/submit",
                json={"output": output}
            )
            resp.raise_for_status()
            result = resp.json()
            
            passed = result.get("honey_pot_passed", False)
            print(f"📤 [Worker] 结果已提交, 混淆验证: {'✅ 通过' if passed else '❌ 失败'}")
            
            return result
        except Exception as e:
            print(f"❌ [Worker] 提交失败: {e}")
            raise
    
    # ========== 核心闭环 ==========
    
    def process_one_task(self, task: dict) -> bool:
        """处理单个任务：执行 → 提交"""
        task_id = task["id"]
        
        try:
            # GPU 执行
            result = self.execute_task(task)
            
            # 提交结果
            self.submit_result(task_id, result)
            
            self.stats["tasks_completed"] += 1
            return True
            
        except Exception as e:
            print(f"❌ 任务 {task_id[:8]} 处理失败: {e}")
            self.stats["tasks_failed"] += 1
            return False
    
    def run_loop(self, poll_interval: int = 5):
        """主循环"""
        self.running = True
        self.stats["start_time"] = datetime.now()
        
        print(f"🔷 Worker 启动 (ID: {self.worker_id})")
        print(f"   API: {self.api_url}")
        print(f"   轮询间隔: {poll_interval}s")
        
        cycle = 0
        while self.running:
            cycle += 1
            print(f"\n--- 轮询 #{cycle} [{datetime.now().strftime('%H:%M:%S')}] ---")
            
            # 拉取任务
            tasks = self.fetch_tasks()
            
            if not tasks:
                print("📭 暂无待执行任务")
            else:
                # 执行任务
                for task in tasks:
                    self.process_one_task(task)
            
            # 等待
            time.sleep(poll_interval)
        
        print(f"\n🔶 Worker 已停止")
        print(f"   完成: {self.stats['tasks_completed']}, 失败: {self.stats['tasks_failed']}")
    
    def stop(self):
        """停止 Worker"""
        self.running = False


# ========== 启动入口 ==========

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="蜂群算力 Worker")
    parser.add_argument("--api", default="http://localhost:8000", help="API 地址")
    parser.add_argument("--worker-id", default="miner-001", help="Worker ID")
    parser.add_argument("--interval", type=int, default=5, help="轮询间隔")
    
    args = parser.parse_args()
    
    worker = Worker(api_url=args.api, worker_id=args.worker_id)
    
    # 信号处理
    def signal_handler(sig, frame):
        print("\n🛑 收到停止信号...")
        worker.stop()
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        worker.run_loop(poll_interval=args.interval)
    finally:
        worker.close()


if __name__ == "__main__":
    main()
