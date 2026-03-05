"""
蜂群算力 Demo - API 测试
核心流程：发包 → 分包 → 算力使用 → 任务完成
"""
import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


# ========== 完整流程测试 ==========

def test_full_flow():
    """完整核心流程测试"""
    
    # 1. 发包方发布任务
    response = client.post("/api/tasks", json={
        "model_hash": "sha256-abc123",
        "model_url": "ipfs://QmTest",
        "input_sample": "Hello, how are you?",
        "expected_output": "I am fine",
        "max_price": 0.5,
        "honey_pot_ratio": 0.1
    })
    assert response.status_code == 201
    task = response.json()
    task_id = task["id"]
    assert task["status"] == "pending"
    print(f"✅ 1. 发布任务成功: {task_id}")
    
    # 2. 矿工查看待抢单任务
    response = client.get("/api/tasks/pending")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    print(f"✅ 2. 矿工查看待抢单任务: {data['total']} 个任务")
    
    # 3. 矿工出价抢单
    response = client.post(f"/api/tasks/{task_id}/bid", json={
        "task_id": task_id,
        "price": 0.3
    })
    assert response.status_code == 201
    bid = response.json()
    bid_id = bid["id"]
    print(f"✅ 3. 矿工出价: {bid['price']} USDT")
    
    # 4. 发包方接受报价
    response = client.post(f"/api/tasks/{task_id}/accept/{bid_id}")
    assert response.status_code == 200
    task = response.json()["task"]
    assert task["status"] == "running"
    assert task["miner_id"] == "miner-001"
    print(f"✅ 4. 发包方接受报价，任务状态: {task['status']}")
    
    # 5. 矿工提交结果
    response = client.post(f"/api/tasks/{task_id}/submit", json={
        "output": "I am fine, thank you!"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["honey_pot_passed"] == True
    print(f"✅ 5. 矿工提交结果，混淆验证: {'通过' if data['honey_pot_passed'] else '失败'}")
    
    # 6. 发包方确认结果
    response = client.post(f"/api/tasks/{task_id}/confirm")
    assert response.status_code == 200
    data = response.json()
    assert "confirmed" in data["message"]
    print(f"✅ 6. 发包方确认结果，任务完成")
    
    print("\n🎉 核心流程闭环测试通过！")


# ========== 独立测试 ==========

def test_health():
    """健康检查"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_root():
    """根路径"""
    response = client.get("/")
    assert response.status_code == 200
    assert "蜂群算力" in response.json()["name"]


def test_get_user():
    """获取用户"""
    response = client.get("/api/users/me")
    assert response.status_code == 200
    assert "wallet_address" in response.json()


def test_get_balance():
    """获取余额"""
    response = client.get("/api/wallet/balance")
    assert response.status_code == 200
    assert "balance" in response.json()


def test_create_user():
    """创建用户"""
    response = client.post("/api/users?wallet_address=0xTest123&role=publisher")
    assert response.status_code == 201
    assert response.json()["wallet_address"] == "0xTest123"
