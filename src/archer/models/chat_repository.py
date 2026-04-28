"""
对话历史数据访问层
"""
from typing import Optional, List, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session
import logging

from archer.models.chat_models import ChatMessage, ChatSession

logger = logging.getLogger(__name__)


class ChatHistoryRepository:
    """对话历史数据仓库"""

    def __init__(self, db: Session):
        self.db = db

    # ===== ChatSession 操作 =====

    def create_session(self, session_id: str, user_id: Optional[str] = None, title: Optional[str] = None) -> ChatSession:
        """创建新的会话"""
        session = ChatSession(
            session_id=session_id,
            user_id=user_id,
            title=title,
            message_count=0,
            is_active=True
        )
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        logger.info(f"创建会话成功 | session_id: {session_id}")
        return session

    def get_session(self, session_id: str) -> Optional[ChatSession]:
        """获取会话信息"""
        return self.db.query(ChatSession).filter(
            ChatSession.session_id == session_id
        ).first()

    def update_session(self, session_id: str, **kwargs) -> Optional[ChatSession]:
        """更新会话信息"""
        session = self.get_session(session_id)
        if not session:
            return None

        for key, value in kwargs.items():
            if hasattr(session, key):
                setattr(session, key, value)

        session.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(session)
        return session

    def increment_message_count(self, session_id: str) -> Optional[ChatSession]:
        """增加会话消息计数"""
        session = self.get_session(session_id)
        if session:
            session.message_count += 1
            session.last_message_at = datetime.utcnow()
            session.updated_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(session)
        return session

    def list_sessions(self, user_id: Optional[str] = None, skip: int = 0, limit: int = 50, active_only: bool = True) -> List[ChatSession]:
        """列出会话（支持分页和过滤）"""
        query = self.db.query(ChatSession)

        if user_id:
            query = query.filter(ChatSession.user_id == user_id)

        if active_only:
            query = query.filter(ChatSession.is_active == True)

        query = query.order_by(ChatSession.updated_at.desc())
        query = query.offset(skip).limit(limit)

        return query.all()

    def delete_session(self, session_id: str) -> bool:
        """删除会话及其所有消息"""
        # 先删除该会话的所有消息
        self.db.query(ChatMessage).filter(
            ChatMessage.session_id == session_id
        ).delete()

        # 再删除会话
        result = self.db.query(ChatSession).filter(
            ChatSession.session_id == session_id
        ).delete()

        self.db.commit()
        return result > 0

    # ===== ChatMessage 操作 =====

    def add_message(self, session_id: str, role: str, content: str, 
                    user_id: Optional[str] = None, metadata: Optional[Dict[str, Any]] = None) -> ChatMessage:
        """添加消息"""
        message = ChatMessage(
            session_id=session_id,
            user_id=user_id,
            role=role,
            content=content,
            metadata_json=metadata
        )
        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)

        # 更新会话统计
        self.increment_message_count(session_id)

        logger.debug(f"添加消息成功 | session_id: {session_id}, role: {role}")
        return message

    def get_messages(self, session_id: str, skip: int = 0, limit: int = 100, 
                     order: str = "asc") -> List[ChatMessage]:
        """获取会话的消息列表"""
        query = self.db.query(ChatMessage).filter(
            ChatMessage.session_id == session_id
        )

        if order == "desc":
            query = query.order_by(ChatMessage.created_at.desc())
        else:
            query = query.order_by(ChatMessage.created_at.asc())

        query = query.offset(skip).limit(limit)
        return query.all()

    def get_last_n_messages(self, session_id: str, n: int = 10) -> List[ChatMessage]:
        """获取最近 N 条消息"""
        return self.db.query(ChatMessage).filter(
            ChatMessage.session_id == session_id
        ).order_by(
            ChatMessage.created_at.desc()
        ).limit(n).all()[::-1]  # 反转以保持时间顺序

    def delete_messages(self, session_id: str) -> int:
        """删除会话的所有消息"""
        result = self.db.query(ChatMessage).filter(
            ChatMessage.session_id == session_id
        ).delete()
        self.db.commit()
        return result

    # ===== 便捷方法 =====

    def get_conversation_history(self, session_id: str, format_as_list: bool = True) -> List[Dict[str, Any]]:
        """
        获取对话历史（格式化为 OpenAI 风格）
        
        Args:
            session_id: 会话 ID
            format_as_list: 是否格式化为字典列表
            
        Returns:
            对话历史列表
        """
        messages = self.get_messages(session_id, order="asc")
        
        if format_as_list:
            return [
                {
                    "role": msg.role,
                    "content": msg.content,
                    "created_at": msg.created_at.isoformat() if msg.created_at else None,
                    "metadata": msg.metadata_json
                }
                for msg in messages
            ]
        
        return messages
