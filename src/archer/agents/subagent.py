"""
SubAgent 模块 - 提供子智能体配置和执行功能
"""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


@dataclass
class SubagentConfig:
    """子智能体配置
    
    Attributes:
        name: 子智能体的唯一标识符
        description: 描述何时应该委托给这个子智能体
        system_prompt: 指导子智能体行为的系统提示词
        tools: 允许使用的工具名称列表。如果为 None，则继承所有工具
        disallowed_tools: 禁止使用的工具名称列表
        model: 使用的模型 - 'inherit' 表示使用父级的模型
        max_turns: 停止前的最大回合数
        timeout_seconds: 最大执行时间（秒），默认 900 秒（15 分钟）
    """

    name: str
    description: str
    system_prompt: str
    tools: list[str] | None = None
    disallowed_tools: list[str] | None = field(default_factory=lambda: ["task"])
    model: str = "inherit"
    max_turns: int = 50
    timeout_seconds: int = 900


class SubagentStatus(Enum):
    """子智能体执行状态"""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMED_OUT = "timed_out"


@dataclass
class SubagentResult:
    """子智能体执行结果
    
    Attributes:
        task_id: 执行的唯一标识符
        trace_id: 分布式追踪的 Trace ID（链接父级和子智能体日志）
        status: 当前执行状态
        result: 最终结果消息（如果完成）
        error: 错误消息（如果失败）
        started_at: 开始执行时间
        completed_at: 完成执行时间
        ai_messages: 执行过程中生成的完整 AI 消息列表（字典形式）
    """

    task_id: str
    trace_id: str
    status: SubagentStatus
    result: str | None = None
    error: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    ai_messages: list[dict[str, Any]] | None = None

    def __post_init__(self):
        """初始化可变默认值"""
        if self.ai_messages is None:
            self.ai_messages = []
