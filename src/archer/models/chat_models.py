"""
对话历史数据库模型
"""
from typing import Optional, List
from datetime import datetime
from sqlmodel import SQLModel, Field
from sqlalchemy import JSON as SA_JSON


class ChatMessage(SQLModel, table=True):
    """对话消息数据库表"""
    __tablename__ = "chat_messages"

    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: str = Field(..., description="会话 ID", max_length=100, index=True)
    user_id: Optional[str] = Field(None, description="用户 ID", max_length=100, index=True)
    role: str = Field(..., description="角色 (user/assistant/system)", max_length=20)
    content: str = Field(..., description="消息内容")
    metadata_json: Optional[dict] = Field(
        default=None,
        description="元数据 (JSON 对象)",
        sa_column_kwargs={"sa_type": SA_JSON, "nullable": True}
    )
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间", index=True)

    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "session_123",
                "user_id": "user_456",
                "role": "user",
                "content": "你好",
                "metadata_json": {"model": "gpt-4", "tokens": 10}
            }
        }


class ChatSession(SQLModel, table=True):
    """对话会话数据库表"""
    __tablename__ = "chat_sessions"

    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: str = Field(..., description="会话 ID", max_length=100, unique=True, index=True)
    user_id: Optional[str] = Field(None, description="用户 ID", max_length=100, index=True)
    title: Optional[str] = Field(None, description="会话标题", max_length=200)
    message_count: int = Field(default=0, description="消息数量")
    last_message_at: Optional[datetime] = Field(None, description="最后消息时间", index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="更新时间")
    is_active: bool = Field(default=True, description="是否活跃")

    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "session_123",
                "user_id": "user_456",
                "title": "关于 Python 的讨论",
                "message_count": 10
            }
        }
