"""
Agent 配置模型 - 定义 Agent 的配置结构
"""
from datetime import datetime
from typing import Optional, List

from sqlalchemy import JSON as SA_JSON
from sqlmodel import SQLModel, Field, Column


class AgentConf(SQLModel):
    """
    Agent 配置类 - 用于 Agent 的定义和管理
    
    包含 Agent 的所有配置信息，支持数据库存储和内存使用
    """
    # 基础信息
    id: Optional[str] = Field(default=None, primary_key=True, description="Agent ID")
    name: str = Field(..., description="Agent 名称", max_length=100)
    description: str = Field(..., description="Agent 描述")
    agent_type: str = Field(default="general", description="Agent 类型", max_length=50)
    
    # 提示词和配置
    system_prompt: Optional[str] = Field(
        default=None,
        description="系统提示词 (System Prompt)",
        sa_column_kwargs={"sa_type": SA_JSON, "nullable": True}
    )
    config: Optional[str] = Field(
        default=None,
        description="Agent 配置 (JSON 字符串)",
        sa_column_kwargs={"sa_type": SA_JSON, "nullable": True}
    )
    
    # 状态和时间戳
    status: str = Field(default="active", description="Agent 状态", max_length=20)
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="更新时间")
    
    # 关联关系（直接存储 ID 列表）
    skill_ids: Optional[List[str]] = Field(
        default=None,
        description="关联的 Skill ID 列表",
        sa_column=Column(SA_JSON, nullable=True)
    )
    tool_ids: Optional[List[str]] = Field(
        default=None,
        description="关联的 Tool ID 列表",
        sa_column=Column(SA_JSON, nullable=True)
    )
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "agent_type": self.agent_type,
            "system_prompt": self.system_prompt,
            "config": self.config,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "skill_ids": self.skill_ids or [],
            "tool_ids": self.tool_ids or []
        }
