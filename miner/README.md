# 蜂群算力 - 矿工客户端

## ⚠️ 重要：运行前必须安装 Visual C++ Redistributable

错误码 0xc000007b 是因为缺少 Visual C++ 运行库。

**解决方案**：安装 Visual C++ Redistributable
```
下载链接: https://aka.ms/vs/17/release/vc_redist.x64.exe
```

## 一键安装

### 方法 1: Windows 一键安装（推荐）

```powershell
# 1. 先安装 Visual C++ Redistributable
#    https://aka.ms/vs/17/release/vc_redist.x64.exe

# 2. 下载本目录
# 3. 双击运行 install.bat
# 4. 等待安装完成

# 双击运行 run.bat 启动客户端
```

### 方法 2: 命令行安装

```powershell
# 1. 先安装 Visual C++ Redistributable
#    https://aka.ms/vs/17/release/vc_redist.x64.exe

# 2. 创建虚拟环境
python -m venv venv
call venv\Scripts\activate.bat

# 3. 安装依赖（GPU 版本）
pip install torch transformers httpx accelerate

# 或 CPU 版本（无 NVIDIA 显卡时）
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install transformers httpx accelerate

# 4. 启动
python windows_miner.py --api http://你的服务器IP:8000
```

## 使用

```powershell
# 激活环境
call venv\Scripts\activate.bat

# 启动客户端
python windows_miner.py --api http://localhost:8000
```

## 参数说明

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--api` | API 服务器地址 | http://localhost:8000 |
| `--miner-id` | 矿工ID（可选） | 自动生成 |
| `--interval` | 轮询间隔(秒) | 10 |

## 示例

```powershell
# 连接到指定服务器
python windows_miner.py --api http://192.168.1.100:8000

# 指定矿工ID
python windows_miner.py --api http://localhost:8000 --miner-id my-miner-001

# 缩短轮询间隔
python windows_miner.py --api http://localhost:8000 --interval 5
```

## 首次运行

首次运行会自动下载模型（约 1-3GB），后续运行会使用缓存。

支持的模型：
- TinyLlama（默认，~1GB）
- Qwen2-0.5B
- Qwen2-1.5B
- Phi-2

## 依赖

- Python 3.9+
- **Visual C++ Redistributable 2015-2022 (x64)** ⭐ 必须
- PyTorch
- transformers
- httpx
- accelerate

## 故障排查

| 错误码 | 原因 | 解决方案 |
|--------|------|----------|
| 0xc000007b | 缺少 VC++ Redistributable | 安装 vc_redist.x64.exe |
| 0xc0000135 | DLL 缺失 | 安装 VC++ Redistributable |
| CUDA not available | 无 NVIDIA 显卡或驱动 | 使用 CPU 版本 |
