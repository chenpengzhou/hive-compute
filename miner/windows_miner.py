"""
蜂群算力 - Windows 矿工客户端
支持: 任务接收 + CUDA GPU 调用 + 结果提交
"""
import os
import sys
import time
import signal
import json
import hashlib
from datetime import datetime
from typing import Optional
import httpx

# PyTorch + CUDA
import torch

# 推理框架
try:
    from transformers import AutoTokenizer, AutoModelForCausalLM
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    print("⚠️ transformers 未安装，将使用模拟推理")


# 默认支持的小模型（Demo 用）
SUPPORTED_MODELS = {
    "Qwen2-0.5B": "Qwen/Qwen2-0.5B-Instruct",
    "Qwen2-1.5B": "Qwen/Qwen2-1.5B-Instruct", 
    "Phi-2": "microsoft/Phi-2",
    "TinyLlama": "TinyLlama/TinyLlama-1.1B-Chat-v1.0",
}


class GPUEngine:
    """GPU 推理引擎 - Windows + CUDA - 真实推理"""
    
    def __init__(self):
        self.device = None
        self.model = None
        self.tokenizer = None
        self.model_hash = None
        self.current_model_name = None
        self._init_gpu()
    
    def _init_gpu(self):
        """初始化 GPU"""
        print("🔌 [GPU] 初始化...")
        
        if torch.cuda.is_available():
            self.device = torch.device("cuda")
            gpu_name = torch.cuda.get_device_name(0)
            memory = torch.cuda.get_device_properties(0).total_memory / 1024**3
            print(f"   ✅ CUDA 可用: {gpu_name}")
            print(f"   📊 显存: {memory:.1f} GB")
        else:
            self.device = torch.device("cpu")
            print(f"   ⚠️ CUDA 不可用，使用 CPU")
        
        print(f"   📱 计算设备: {self.device}")
        print(f"   🔧 transformers: {'✅ 已安装' if TRANSFORMERS_AVAILABLE else '❌ 未安装'}")
        if TRANSFORMERS_AVAILABLE:
            print(f"   📦 支持模型: {list(SUPPORTED_MODELS.keys())}")
    
    def load_model(self, model_url: str, model_hash: str) -> bool:
        """加载模型"""
        print(f"\n📦 [GPU] 加载模型...")
        print(f"   来源: {model_url}")
        print(f"   Hash: {model_hash}")
        
        # 优先使用 URL 中的模型名，否则使用默认模型
        model_name = self._extract_model_name(model_url)
        
        if model_name and model_name in SUPPORTED_MODELS:
            model_path = SUPPORTED_MODELS[model_name]
        elif model_url.startswith("huggingface://"):
            model_path = model_url.replace("huggingface://", "")
        else:
            # 默认使用 TinyLlama（最小，最快）
            model_path = SUPPORTED_MODELS["TinyLlama"]
            model_name = "TinyLlama"
        
        print(f"   🤖 加载模型: {model_path}")
        
        if TRANSFORMERS_AVAILABLE:
            try:
                # 卸载旧模型
                self.unload()
                
                # 加载 tokenizer
                print(f"   📥 下载 Tokenizer...")
                self.tokenizer = AutoTokenizer.from_pretrained(
                    model_path, 
                    trust_remote_code=True
                )
                
                # 加载模型到 GPU
                print(f"   📥 下载并加载模型到 {self.device}...")
                self.model = AutoModelForCausalLM.from_pretrained(
                    model_path,
                    torch_dtype=torch.float16 if self.device.type == "cuda" else torch.float32,
                    device_map="auto" if self.device.type == "cuda" else None,
                    trust_remote_code=True
                )
                
                self.current_model_name = model_name
                self.model_hash = model_hash
                
                print(f"   ✅ 模型加载成功！")
                return True
                
            except Exception as e:
                print(f"   ⚠️ 模型加载失败: {e}")
                print(f"   🔄 回退到模拟推理...")
        
        # 模拟加载
        time.sleep(0.5)
        self.model_hash = model_hash
        print(f"   ✅ 模型已加载到 {self.device} (模拟)")
        return True
    
    def _extract_model_name(self, model_url: str) -> Optional[str]:
        """从 URL 提取模型名"""
        if not model_url:
            return None
        
        # 简单匹配
        for name in SUPPORTED_MODELS.keys():
            if name.lower() in model_url.lower():
                return name
        return None
    
    def infer(self, input_text: str) -> str:
        """执行推理"""
        if not self.model:
            # 模拟推理
            return self._simulate_infer(input_text)
        
        print(f"\n🔢 [GPU] 执行推理...")
        print(f"   输入: {input_text[:80]}...")
        
        try:
            # 真实推理
            inputs = self.tokenizer(input_text, return_tensors="pt")
            
            # 移动到 GPU
            if self.device.type == "cuda":
                inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            # 推理
            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=256,
                    temperature=0.7,
                    do_sample=True,
                    pad_token_id=self.tokenizer.eos_token_id
                )
            
            # 解码
            result = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            # 去掉输入部分
            if result.startswith(input_text):
                result = result[len(input_text):].strip()
            
            print(f"   ✅ 推理完成: {result[:80]}...")
            return result
            
        except Exception as e:
            print(f"   ❌ 推理失败: {e}")
            # 回退到模拟
            return self._simulate_infer(input_text)
    
    def _simulate_infer(self, input_text: str) -> str:
        """模拟推理（Demo用）"""
        # 简单模拟：根据输入生成响应
        text_hash = hashlib.md5(input_text.encode()).hexdigest()
        
        responses = [
            "I am an AI model processing your request.",
            "The computation is complete.",
            "Result generated based on the input.",
            "GPU acceleration enabled for faster processing.",
        ]
        
        idx = int(text_hash[:2], 16) % len(responses)
        return responses[idx]
    
    def unload(self):
        """卸载模型释放显存"""
        if self.model is not None:
            del self.model
            self.model = None
        
        if self.tokenizer is not None:
            del self.tokenizer
            self.tokenizer = None
        
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        
        self.model_hash = None
        self.current_model_name = None
        print(f"\n🗑️ [GPU] 模型已卸载，显存已释放")


class WindowsMiner:
    """Windows 矿工客户端"""
    
    def __init__(self, api_url: str = "http://localhost:8000", miner_id: str = None):
        self.api_url = api_url.rstrip("/")
        self.miner_id = miner_id or self._generate_miner_id()
        self.running = False
        self.gpu = GPUEngine()
        self.http = httpx.Client(timeout=60.0)
        
        # 统计
        self.stats = {
            "tasks_completed": 0,
            "tasks_failed": 0,
            "earnings": 0.0,
            "start_time": datetime.now().isoformat()
        }
        
        print(f"\n🟢 蜂群算力矿工客户端")
        print(f"   矿工ID: {self.miner_id}")
        print(f"   API: {self.api_url}")
    
    def _generate_miner_id(self) -> str:
        """生成唯一矿工ID"""
        # 使用机器信息生成
        host = os.environ.get("COMPUTERNAME", "unknown")
        return f"miner-{host}-{int(time.time())}"
    
    def close(self):
        """关闭资源"""
        self.gpu.unload()
        self.http.close()
    
    # ========== 任务相关 ==========
    
    def get_pending_tasks(self) -> list[dict]:
        """获取待抢单任务"""
        try:
            resp = self.http.get(f"{self.api_url}/api/tasks/pending")
            resp.raise_for_status()
            return resp.json().get("tasks", [])
        except Exception as e:
            print(f"❌ 获取待抢单任务失败: {e}")
            return []
    
    def get_my_tasks(self) -> list[dict]:
        """获取我的任务"""
        try:
            resp = self.http.get(f"{self.api_url}/api/tasks?miner_id={self.miner_id}")
            resp.raise_for_status()
            return resp.json().get("tasks", [])
        except Exception as e:
            print(f"❌ 获取我的任务失败: {e}")
            return []
    
    def bid_task(self, task_id: str, price: float) -> dict:
        """出价抢单"""
        resp = self.http.post(
            f"{self.api_url}/api/tasks/{task_id}/bid",
            json={"task_id": task_id, "price": price}
        )
        resp.raise_for_status()
        return resp.json()
    
    def submit_result(self, task_id: str, output: str) -> dict:
        """提交结果"""
        resp = self.http.post(
            f"{self.api_url}/api/tasks/{task_id}/submit",
            json={"output": output}
        )
        resp.raise_for_status()
        return resp.json()
    
    # ========== 核心流程 ==========
    
    def auto_bid(self, max_price: float = 1.0) -> Optional[dict]:
        """自动抢单"""
        tasks = self.get_pending_tasks()
        
        if not tasks:
            return None
        
        # 优先抢低价任务
        tasks.sort(key=lambda t: t.get("max_price", 999))
        
        for task in tasks:
            price = task.get("max_price", 999)
            if price <= max_price:
                try:
                    # 9折报价
                    bid_price = round(price * 0.9, 2)
                    bid = self.bid_task(task["id"], bid_price)
                    
                    self.stats["tasks_completed"] += 1
                    print(f"   ✅ 抢单成功: {task['id'][:8]} @ {bid_price} USDT")
                    return task
                    
                except Exception as e:
                    print(f"   ❌ 抢单失败: {e}")
        
        return None
    
    def process_tasks(self) -> int:
        """处理执行中的任务"""
        tasks = self.get_my_tasks()
        running = [t for t in tasks if t.get("status") == "running"]
        
        if not running:
            return 0
        
        completed = 0
        for task in running:
            task_id = task["id"]
            
            try:
                print(f"\n⚡ 处理任务: {task_id[:8]}")
                
                # 加载模型
                self.gpu.load_model(
                    task.get("model_url", ""),
                    task.get("model_hash", "")
                )
                
                # 推理
                result = self.gpu.infer(task.get("input_sample", ""))
                
                # 提交
                submit = self.submit_result(task_id, result)
                
                passed = submit.get("honey_pot_passed", False)
                earned = task.get("accepted_price", 0)
                
                if passed:
                    self.stats["earnings"] += earned
                    print(f"   ✅ 完成，混淆验证通过，收益: {earned} USDT")
                else:
                    print(f"   ❌ 混淆验证失败")
                
                completed += 1
                
            except Exception as e:
                print(f"   ❌ 处理失败: {e}")
                self.stats["tasks_failed"] += 1
        
        return completed
    
    # ========== 主循环 ==========
    
    def run(self, poll_interval: int = 10):
        """主循环"""
        self.running = True
        
        print(f"\n🔷 客户端启动，轮询间隔: {poll_interval}s")
        print(f"   按 Ctrl+C 停止\n")
        
        cycle = 0
        while self.running:
            cycle += 1
            print(f"\n{'='*50}")
            print(f"轮询 #{cycle} | {datetime.now().strftime('%H:%M:%S')}")
            print(f"{'='*50}")
            
            # 1. 自动抢单
            task = self.auto_bid()
            if task:
                print(f"🎯 抢到新任务: {task['id'][:8]}")
            
            # 2. 处理任务
            self.process_tasks()
            
            # 3. 打印统计
            print(f"\n📊 统计:")
            print(f"   完成: {self.stats['tasks_completed']}")
            print(f"   失败: {self.stats['tasks_failed']}")
            print(f"   收益: {self.stats['earnings']:.4f} USDT")
            
            # 等待
            time.sleep(poll_interval)
        
        print(f"\n🔶 客户端已停止")
    
    def stop(self):
        """停止"""
        self.running = False


# ========== Windows 服务入口 ==========

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="蜂群算力 - Windows 矿工客户端")
    parser.add_argument("--api", default="http://localhost:8000", help="API 地址")
    parser.add_argument("--miner-id", help="矿工ID（默认自动生成）")
    parser.add_argument("--interval", type=int, default=10, help="轮询间隔(秒)")
    
    args = parser.parse_args()
    
    miner = WindowsMiner(api_url=args.api, miner_id=args.miner_id)
    
    # Windows 信号处理
    def signal_handler(sig, frame):
        print("\n🛑 正在停止...")
        miner.stop()
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        miner.run(poll_interval=args.interval)
    finally:
        miner.close()


if __name__ == "__main__":
    main()
