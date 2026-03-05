"""
蜂群算力 Demo - 用户 API
简化版：跳过钱包登录，直接创建用户
"""
from fastapi import APIRouter, HTTPException, status
from typing import Optional
from models.schemas import User, UserRole
from services.database import db

router = APIRouter(prefix="/api", tags=["users"])


# ========== 用户 API ==========

@router.post("/users", response_model=User, status_code=status.HTTP_201_CREATED)
def create_user(wallet_address: str, role: UserRole = UserRole.PUBLISHER):
    """
    创建用户（简化版：跳过钱包登录）
    """
    # 检查是否已存在
    existing = db.get_user_by_address(wallet_address)
    if existing:
        return existing
    
    user = User(
        wallet_address=wallet_address,
        role=role
    )
    
    return db.create_user(user)


@router.get("/users/me", response_model=User)
def get_current_user(user_id: Optional[str] = None):
    """获取当前用户信息"""
    if user_id:
        user = db.get_user(user_id)
        if user:
            return user
    
    # 默认返回测试发包方
    return db.get_user("pub-001")


@router.get("/users/{user_id}", response_model=User)
def get_user(user_id: str):
    """获取指定用户信息"""
    user = db.get_user(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


# ========== 模拟钱包（Demo 用）==========

@router.get("/wallet/balance")
def get_balance(user_id: Optional[str] = None):
    """获取余额（Demo 模拟）"""
    user = db.get_user(user_id) if user_id else db.get_user("pub-001")
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {
        "user_id": user.id,
        "wallet_address": user.wallet_address,
        "balance": user.deposit,
        "credit_score": user.credit_score
    }
