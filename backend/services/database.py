"""
蜂群算力 Demo - 内存数据库服务
简化版：使用内存存储，Demo 验证用
"""
from typing import Optional
from datetime import datetime
from models.schemas import User, Task, Bid, TaskStatus, BidStatus, UserRole


class Database:
    """内存数据库"""
    
    def __init__(self):
        self.users: dict[str, User] = {}
        self.tasks: dict[str, Task] = {}
        self.bids: dict[str, Bid] = {}
        
        # 创建测试用户
        self._init_test_data()
    
    def _init_test_data(self):
        """初始化测试数据"""
        # 发包方
        publisher = User(
            id="pub-001",
            wallet_address="0xPublisher123",
            role=UserRole.PUBLISHER,
            credit_score=100
        )
        self.users[publisher.id] = publisher
        
        # 矿工
        miner = User(
            id="miner-001",
            wallet_address="0xMiner456",
            role=UserRole.MINER,
            credit_score=100
        )
        self.users[miner.id] = miner
    
    # ========== 用户操作 ==========
    def get_user(self, user_id: str) -> Optional[User]:
        return self.users.get(user_id)
    
    def get_user_by_address(self, wallet_address: str) -> Optional[User]:
        for user in self.users.values():
            if user.wallet_address == wallet_address:
                return user
        return None
    
    def create_user(self, user: User) -> User:
        self.users[user.id] = user
        return user
    
    # ========== 任务操作 ==========
    def get_task(self, task_id: str) -> Optional[Task]:
        return self.tasks.get(task_id)
    
    def list_tasks(self, status: Optional[TaskStatus] = None, 
                   publisher_id: Optional[str] = None,
                   miner_id: Optional[str] = None) -> list[Task]:
        tasks = list(self.tasks.values())
        
        if status:
            tasks = [t for t in tasks if t.status == status]
        if publisher_id:
            tasks = [t for t in tasks if t.publisher_id == publisher_id]
        if miner_id:
            tasks = [t for t in tasks if t.miner_id == miner_id]
        
        # 按创建时间倒序
        tasks.sort(key=lambda t: t.created_at, reverse=True)
        return tasks
    
    def create_task(self, task: Task) -> Task:
        self.tasks[task.id] = task
        return task
    
    def update_task(self, task: Task) -> Task:
        task.updated_at = datetime.utcnow()
        self.tasks[task.id] = task
        return task
    
    # ========== 出价操作 ==========
    def get_bid(self, bid_id: str) -> Optional[Bid]:
        return self.bids.get(bid_id)
    
    def list_bids(self, task_id: str) -> list[Bid]:
        bids = [b for b in self.bids.values() if b.task_id == task_id]
        bids.sort(key=lambda b: b.created_at)
        return bids
    
    def create_bid(self, bid: Bid) -> Bid:
        self.bids[bid.id] = bid
        return bid
    
    def update_bid(self, bid: Bid) -> Bid:
        self.bids[bid.id] = bid
        return bid


# 全局数据库实例
db = Database()
