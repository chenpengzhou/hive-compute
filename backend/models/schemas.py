"""
蜂群算力 Demo - 数据模型
"""
from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field
import uuid


class UserRole(str, Enum):
    PUBLISHER = "publisher"
    MINER = "miner"


class TaskStatus(str, Enum):
    PENDING = "pending"          # 待抢单
    RUNNING = "running"          # 执行中
    COMPLETED = "completed"       # 已完成
    FAILED = "failed"            # 执行失败
    CANCELED = "canceled"        # 已取消


class BidStatus(str, Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


# ========== 用户模型 ==========
class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    wallet_address: str = ""
    role: UserRole = UserRole.PUBLISHER
    credit_score: int = 100
    deposit: float = 0.0
    created_at: datetime = Field(default_factory=datetime.utcnow)


class UserCreate(BaseModel):
    wallet_address: str
    role: UserRole


# ========== 任务模型 ==========
class Task(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    publisher_id: str
    model_hash: str
    model_url: str
    input_sample: str              # 输入样例（含 10% 混淆）
    expected_output: str           # 混淆部分的期望输出（用于验证）
    max_price: float               # 价格上限 (USDT)
    honey_pot_ratio: float = 0.1   # 混淆比例
    status: TaskStatus = TaskStatus.PENDING
    miner_id: Optional[str] = None
    accepted_price: Optional[float] = None
    result: Optional[str] = None
    honey_pot_passed: Optional[bool] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class TaskCreate(BaseModel):
    model_hash: str
    model_url: str
    input_sample: str
    expected_output: str
    max_price: float
    honey_pot_ratio: float = 0.1


# ========== 出价模型 ==========
class Bid(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    task_id: str
    miner_id: str
    price: float
    status: BidStatus = BidStatus.PENDING
    created_at: datetime = Field(default_factory=datetime.utcnow)


class BidCreate(BaseModel):
    task_id: str
    price: float


# ========== 结果提交 ==========
class ResultSubmit(BaseModel):
    output: str


# ========== API 响应 ==========
class TaskListResponse(BaseModel):
    tasks: list[Task]
    total: int


class BidListResponse(BaseModel):
    bids: list[Bid]
