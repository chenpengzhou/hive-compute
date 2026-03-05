"""
蜂群算力 - 积分系统
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Optional


@dataclass
class CreditRecord:
    """积分记录"""
    node_id: str
    task_id: str
    action: str  # publish, bid, complete, cancel
    amount: float
    timestamp: str


class CreditSystem:
    """积分系统"""
    
    # 积分规则
    RULES = {
        "publish_task": -1,      # 发布任务扣分
        "bid_task": 0,            # 竞价不扣分
        "complete_task": 10,       # 完成奖励
        "honey_pot_fail": -5,     # 混淆验证失败
        "cancel_task": -2,        # 取消任务
    }
    
    def __init__(self):
        self.credits: Dict[str, float] = {}  # node_id -> credit
        self.records: list[CreditRecord] = []
    
    def get_credit(self, node_id: str) -> float:
        """获取积分"""
        return self.credits.get(node_id, 100.0)
    
    def record(self, node_id: str, task_id: str, action: str) -> float:
        """记录积分变动"""
        amount = self.RULES.get(action, 0)
        
        # 初始化
        if node_id not in self.credits:
            self.credits[node_id] = 100.0
        
        # 积分变动
        self.credits[node_id] += amount
        
        # 记录
        record = CreditRecord(
            node_id=node_id,
            task_id=task_id,
            action=action,
            amount=amount,
            timestamp=datetime.now().isoformat()
        )
        self.records.append(record)
        
        print(f"💎 积分变动: {node_id} {action} {amount:+} = {self.credits[node_id]}")
        
        return self.credits[node_id]
    
    def get_rankings(self, limit: int = 10) -> list:
        """排行榜"""
        sorted_nodes = sorted(
            self.credits.items(),
            key=lambda x: x[1],
            reverse=True
        )
        return [
            {"node_id": node_id, "credit": credit}
            for node_id, credit in sorted_nodes[:limit]
        ]


# 全局积分系统
credit_system = CreditSystem()
