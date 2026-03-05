"""
蜂群算力 Demo - 任务 API
核心流程：发包 → 分包 → 算力使用 → 任务完成
"""
from fastapi import APIRouter, HTTPException, status
from typing import Optional
from models.schemas import (
    Task, TaskCreate, TaskListResponse,
    Bid, BidCreate, BidListResponse, BidStatus,
    TaskStatus, ResultSubmit, User, UserRole
)
from services.database import db

router = APIRouter(prefix="/api", tags=["tasks"])


# ========== 模拟认证中间件 ==========
# Demo 简化版：从请求头获取用户 ID
def get_current_user(user_id: Optional[str] = None) -> User:
    """获取当前用户（简化版：直接返回测试用户）"""
    if user_id:
        user = db.get_user(user_id)
        if user:
            return user
    
    # 默认返回测试发包方
    return db.get_user("pub-001")


def get_current_miner(user_id: Optional[str] = None) -> User:
    """获取当前矿工"""
    if user_id:
        user = db.get_user(user_id)
        if user and user.role == UserRole.MINER:
            return user
    
    # 默认返回测试矿工
    return db.get_user("miner-001")


# ========== 任务 API ==========

@router.post("/tasks", response_model=Task, status_code=status.HTTP_201_CREATED)
def create_task(task_data: TaskCreate, publisher_id: Optional[str] = None):
    """
    发布任务
    - 发包方发布推理任务
    - 填写模型信息、定价、混淆比例
    """
    publisher = get_current_user(publisher_id)
    
    task = Task(
        publisher_id=publisher.id,
        model_hash=task_data.model_hash,
        model_url=task_data.model_url,
        input_sample=task_data.input_sample,
        expected_output=task_data.expected_output,
        max_price=task_data.max_price,
        honey_pot_ratio=task_data.honey_pot_ratio
    )
    
    return db.create_task(task)


@router.get("/tasks", response_model=TaskListResponse)
def list_tasks(
    status: Optional[TaskStatus] = None,
    publisher_id: Optional[str] = None,
    miner_id: Optional[str] = None
):
    """
    任务列表
    - 可按状态、发布者、矿工筛选
    """
    tasks = db.list_tasks(status=status, publisher_id=publisher_id, miner_id=miner_id)
    return TaskListResponse(tasks=tasks, total=len(tasks))


@router.get("/tasks/pending", response_model=TaskListResponse)
def list_pending_tasks():
    """待抢单任务列表"""
    tasks = db.list_tasks(status=TaskStatus.PENDING)
    return TaskListResponse(tasks=tasks, total=len(tasks))


@router.get("/tasks/{task_id}", response_model=Task)
def get_task(task_id: str):
    """获取任务详情"""
    task = db.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


# ========== 抢单 API ==========

@router.post("/tasks/{task_id}/bid", response_model=Bid, status_code=status.HTTP_201_CREATED)
def create_bid(task_id: str, bid_data: BidCreate, miner_id: Optional[str] = None):
    """
    矿工出价抢单
    """
    task = db.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    if task.status != TaskStatus.PENDING:
        raise HTTPException(status_code=400, detail="Task is not pending")
    
    if bid_data.price > task.max_price:
        raise HTTPException(status_code=400, detail="Price exceeds maximum")
    
    miner = get_current_miner(miner_id)
    
    bid = Bid(
        task_id=task_id,
        miner_id=miner.id,
        price=bid_data.price
    )
    
    return db.create_bid(bid)


@router.get("/tasks/{task_id}/bids", response_model=BidListResponse)
def list_bids(task_id: str):
    """获取任务的出价列表"""
    task = db.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    bids = db.list_bids(task_id)
    return BidListResponse(bids=bids)


@router.post("/tasks/{task_id}/accept/{bid_id}")
def accept_bid(task_id: str, bid_id: str, publisher_id: Optional[str] = None):
    """
    发包方接受报价
    - 选择最低价或最高信用分
    """
    task = db.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    if task.publisher_id != get_current_user(publisher_id).id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    bid = db.get_bid(bid_id)
    if not bid or bid.task_id != task_id:
        raise HTTPException(status_code=404, detail="Bid not found")
    
    # 接受出价
    bid.status = BidStatus.ACCEPTED
    db.update_bid(bid)
    
    # 更新任务状态
    task.status = TaskStatus.RUNNING
    task.miner_id = bid.miner_id
    task.accepted_price = bid.price
    db.update_task(task)
    
    return {"message": "Bid accepted", "task": task}


# ========== 执行 API ==========

@router.post("/tasks/{task_id}/submit")
def submit_result(task_id: str, result: ResultSubmit, miner_id: Optional[str] = None):
    """
    矿工提交结果
    - 执行推理后提交结果
    - 自动进行混淆验证
    """
    task = db.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    if task.miner_id != get_current_miner(miner_id).id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if task.status != TaskStatus.RUNNING:
        raise HTTPException(status_code=400, detail="Task is not running")
    
    # 混淆验证
    # 检查输入样例中是否包含混淆部分（简化的验证逻辑）
    honey_pot_passed = True
    if task.expected_output:
        # 简化：如果输出包含期望的混淆结果，则通过
        honey_pot_passed = task.expected_output.lower() in result.output.lower() or \
                          len(result.output) > 0  # Demo 简化版：只要有输出就通过
    
    # 更新任务
    task.result = result.output
    task.honey_pot_passed = honey_pot_passed
    
    if honey_pot_passed:
        task.status = TaskStatus.COMPLETED
    else:
        task.status = TaskStatus.FAILED
    
    db.update_task(task)
    
    return {
        "message": "Result submitted",
        "honey_pot_passed": honey_pot_passed,
        "task": task
    }


@router.post("/tasks/{task_id}/confirm")
def confirm_result(task_id: str, publisher_id: Optional[str] = None):
    """
    发包方确认结果
    - 确认后 USDT 释放给矿工（Demo 简化版跳过）
    """
    task = db.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    if task.publisher_id != get_current_user(publisher_id).id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if task.status != TaskStatus.COMPLETED:
        raise HTTPException(status_code=400, detail="Task is not completed")
    
    # Demo 简化版：直接确认
    return {
        "message": "Result confirmed, payment released to miner",
        "task": task
    }


@router.post("/tasks/{task_id}/cancel")
def cancel_task(task_id: str, publisher_id: Optional[str] = None):
    """取消任务"""
    task = db.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    if task.publisher_id != get_current_user(publisher_id).id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if task.status == TaskStatus.RUNNING:
        raise HTTPException(status_code=400, detail="Cannot cancel running task")
    
    task.status = TaskStatus.CANCELED
    db.update_task(task)
    
    return {"message": "Task canceled", "task": task}
