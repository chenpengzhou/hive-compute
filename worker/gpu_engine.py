"""
蜂群算力 - 真实 GPU 推理引擎
支持 Qwen2, Llama3, Phi-3 等主流小模型
"""
import os
import time
import hashlib
from pathlib import Path
from typing import Optional
import httpx

# 推理框架
import torch
from transformers import (
    AutoTokenizer, 
    AutoModelForCausalLM,
    AutoModel,
    pipeline
)


class ModelManager:
    """模型管理器 - 下载/缓存"""
    
    DEFAULT_CACHE_DIR = os.path.expanduser("~/.cache/hive-compute/models")
    
    # 模型配置
    MODELS = {
        "qwen2-0.5b": {
            "name": "Qwen/Qwen2-0.5B",
            "type": "causal",
            "min_memory": 2 * 1024**3,  # 2GB
        },
        "qwen2-1.5b": {
            "name": "Qwen/Qwen2-1.5B",
            "type": "causal",
            "min_memory": 4 * 1024**3,  # 4GB
        },
        "phi3-mini": {
            "name": "microsoft/Phi-3-mini-4k-instruct",
            "type": "causal",
            "min_memory": 6 * 1024**3,  # 6GB
        },
        "tinyllama": {
            "name": "TinyLlama/TinyLlama-1.1B-Chat-v1.0",
            "type": "causal",
            "min_memory": 2 * 1024**3,
        },
    }
    
    def __init__(self, cache_dir: str = None):
        self.cache_dir = Path(cache_dir or self.DEFAULT_CACHE_DIR)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
    
    def get_model_info(self, model_key: str) -> dict:
        """获取模型信息"""
        return self.MODELS.get(model_key, {})
    
    def download_model(self, model_key: str, force: bool = False) -> str:
        """下载模型"""
        info = self.get_model_info(model_key)
        model_name = info["name"]
        
        print(f"📥 下载模型: {model_key} ({model_name})")
        
        # 预下载 tokenizer 和模型
        tokenizer = AutoTokenizer.from_pretrained(
            model_name,
            trust_remote_code=True,
            cache_dir=str(self.cache_dir)
        )
        
        model = AutoModelForCausalLM.from_pretrained(
            model_name,
            torch_dtype=torch.float16,
            device_map="auto",
            trust_remote_code=True,
            cache_dir=str(self.cache_dir)
        )
        
        # 保存配置
        config = {
            "model_key": model_key,
            "model_name": model_name,
            "type": info.get("type"),
            "downloaded_at": time.time()
        }
        
        config_path = self.cache_dir / f"{model_key}.json"
        import json
        config_path.write_text(json.dumps(config))
        
        print(f"   ✅ 模型已缓存到: {self.cache_dir}")
        return str(self.cache_dir)
    
    def is_downloaded(self, model_key: str) -> bool:
        """检查模型是否已下载"""
        return (self.cache_dir / f"{model_key}.json").exists()
    
    def get_cache_size(self) -> int:
        """获取缓存大小"""
        total = 0
        for f in self.cache_dir.rglob("*"):
            if f.is_file():
                total += f.stat().st_size
        return total


class GPUEngine:
    """真实 GPU 推理引擎"""
    
    def __init__(self, model_key: str = "qwen2-0.5b", cache_dir: str = None):
        self.model_key = model_key
        self.device = None
        self.model = None
        self.tokenizer = None
        self.pipeline = None
        
        self._init_gpu()
        self._load_model(cache_dir)
    
    def _init_gpu(self):
        """初始化 GPU"""
        print("\n🔌 [GPU] 初始化...")
        
        if torch.cuda.is_available():
            self.device = torch.device("cuda")
            gpu_name = torch.cuda.get_device_name(0)
            memory = torch.cuda.get_device_properties(0).total_memory / 1024**3
            memory_free = torch.cuda.mem_get_info()[0] / 1024**3
            
            print(f"   ✅ CUDA 可用: {gpu_name}")
            print(f"   📊 显存: {memory_free:.1f}GB 可用 / {memory:.1f}GB 总计")
        else:
            self.device = torch.device("cpu")
            print(f"   ⚠️ CUDA 不可用，使用 CPU")
    
    def _load_model(self, cache_dir: str = None):
        """加载模型"""
        manager = ModelManager(cache_dir)
        info = manager.get_model_info(self.model_key)
        model_name = info.get("name", self.model_key)
        
        print(f"\n📦 [GPU] 加载模型: {self.model_key}")
        
        try:
            # 加载
            self.tokenizer = AutoTokenizer.from_pretrained(
                model_name,
                trust_remote_code=True,
                cache_dir=cache_dir
            )
            
            # 加载模型
            self.model = AutoModelForCausalLM.from_pretrained(
                model_name,
                torch_dtype=torch.float16,
                device_map="auto",
                trust_remote_code=True,
                cache_dir=cache_dir
            )
            
            # 创建推理 pipeline
            self.pipeline = pipeline(
                "text-generation",
                model=self.model,
                tokenizer=self.tokenizer,
                device=0 if torch.cuda.is_available() else -1
            )
            
            print(f"   ✅ 模型加载成功!")
            print(f"   📱 设备: {self.device}")
            
        except Exception as e:
            print(f"   ❌ 加载失败: {e}")
            raise
    
    def infer(self, input_text: str, max_new_tokens: int = 128) -> str:
        """执行推理"""
        if not self.pipeline:
            raise RuntimeError("Model not loaded")
        
        print(f"\n🔢 [GPU] 推理中...")
        print(f"   输入: {input_text[:50]}...")
        
        try:
            # 构建 prompt
            prompt = f"<|user|>\n{input_text}<|end|>\n<|assistant|>\n"
            
            # 推理
            outputs = self.pipeline(
                prompt,
                max_new_tokens=max_new_tokens,
                do_sample=True,
                temperature=0.7,
                top_p=0.9,
                return_full_text=False
            )
            
            result = outputs[0]["generated_text"]
            
            print(f"   ✅ 推理完成: {result[:50]}...")
            return result.strip()
            
        except Exception as e:
            print(f"   ❌ 推理失败: {e}")
            raise
    
    def unload(self):
        """卸载模型释放显存"""
        if self.model:
            del self.model
            self.model = None
        
        if self.tokenizer:
            del self.tokenizer
            self.tokenizer = None
        
        if self.pipeline:
            del self.pipeline
            self.pipeline = None
        
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        
        print(f"\n🗑️ [GPU] 模型已卸载，显存已释放")


# ========== 测试 ==========

def test_gpu_engine():
    """测试 GPU 推理"""
    print("=" * 50)
    print("GPU 推理引擎测试")
    print("=" * 50)
    
    engine = GPUEngine(model_key="qwen2-0.5b")
    
    # 测试推理
    result = engine.infer("Hello, how are you?")
    print(f"\n📝 结果: {result}")
    
    # 卸载
    engine.unload()
    print("\n✅ 测试完成!")


if __name__ == "__main__":
    test_gpu_engine()
