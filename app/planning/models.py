"""
规划相关的数据模型
"""
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
from enum import Enum
import time
import uuid


class TaskStatus(str, Enum):
    """任务状态枚举"""
    PENDING = "pending"  # 等待执行
    RUNNING = "running"  # 执行中
    COMPLETED = "completed"  # 已完成
    FAILED = "failed"  # 失败
    CANCELLED = "cancelled"  # 已取消


class SubTask(BaseModel):
    """子任务模型"""
    id: str = Field(default_factory=lambda: f"subtask_{uuid.uuid4().hex[:8]}")
    name: str  # 任务名称
    description: str  # 任务描述
    agent_type: str = "general"  # 需要的 Agent 类型：researcher, engineer, writer, etc.
    status: TaskStatus = TaskStatus.PENDING
    parameters: Dict[str, Any] = Field(default_factory=dict)  # 任务参数
    result: Optional[Any] = None  # 执行结果
    error: Optional[str] = None  # 错误信息
    parent_id: Optional[str] = None  # 父任务 ID
    dependencies: List[str] = Field(default_factory=list)  # 依赖的子任务 ID 列表
    estimated_time: int = 300  # 预估执行时间（秒）
    actual_time: Optional[float] = None  # 实际执行时间
    created_at: float = Field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    
    def start(self):
        """开始任务"""
        self.status = TaskStatus.RUNNING
        self.started_at = time.time()
    
    def complete(self, result: Any = None):
        """完成任务"""
        self.status = TaskStatus.COMPLETED
        self.completed_at = time.time()
        self.actual_time = self.completed_at - self.started_at if self.started_at else None
        self.result = result
    
    def fail(self, error: str):
        """失败任务"""
        self.status = TaskStatus.FAILED
        self.completed_at = time.time()
        self.error = error


class Plan(BaseModel):
    """任务计划模型"""
    id: str = Field(default_factory=lambda: f"plan_{uuid.uuid4().hex[:8]}")
    goal: str  # 总体目标
    original_request: str  # 原始用户请求
    subtasks: List[SubTask] = Field(default_factory=list)  # 子任务列表
    task_graph: Dict[str, List[str]] = Field(default_factory=dict)  # 任务依赖图 {task_id: [dependent_ids]}
    status: TaskStatus = TaskStatus.PENDING
    context: Dict[str, Any] = Field(default_factory=dict)  # 上下文信息
    metadata: Dict[str, Any] = Field(default_factory=dict)  # 元数据
    created_at: float = Field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    
    def add_subtask(self, subtask: SubTask):
        """添加子任务"""
        self.subtasks.append(subtask)
        # 更新依赖图
        if subtask.parent_id:
            if subtask.parent_id not in self.task_graph:
                self.task_graph[subtask.parent_id] = []
            self.task_graph[subtask.parent_id].append(subtask.id)
    
    def get_ready_tasks(self) -> List[SubTask]:
        """获取可以执行的任务（所有依赖已完成）"""
        ready = []
        for task in self.subtasks:
            if task.status != TaskStatus.PENDING:
                continue
            
            # 检查所有依赖是否完成
            deps_completed = all(
                any(t.id == dep_id and t.status == TaskStatus.COMPLETED 
                    for t in self.subtasks)
                for dep_id in task.dependencies
            )
            
            if deps_completed:
                ready.append(task)
        
        return ready
    
    def is_complete(self) -> bool:
        """检查计划是否完成"""
        return all(t.status == TaskStatus.COMPLETED for t in self.subtasks)
    
    def is_failed(self) -> bool:
        """检查计划是否失败"""
        return any(t.status == TaskStatus.FAILED for t in self.subtasks)
    
    def start(self):
        """开始计划"""
        self.status = TaskStatus.RUNNING
        self.started_at = time.time()
    
    def complete(self):
        """完成计划"""
        self.status = TaskStatus.COMPLETED
        self.completed_at = time.time()
