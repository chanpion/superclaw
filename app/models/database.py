"""
数据库连接和管理
"""
from sqlmodel import SQLModel, create_engine, Session
from sqlalchemy.orm import sessionmaker
from typing import Generator
import logging

from app.core.config import settings

logger = logging.getLogger(__name__)


class DatabaseManager:
    """数据库管理器"""
    
    def __init__(self):
        """初始化数据库"""
        self.engine = None
        self.SessionLocal = None
    
    def connect(self):
        """连接到数据库"""
        database_url = settings.DATABASE_URL
        
        # 处理 SQLite URL
        if database_url.startswith("sqlite"):
            self.engine = create_engine(
                database_url,
                connect_args={"check_same_thread": False}  # SQLite 需要
            )
        else:
            # 其他数据库（PostgreSQL, MySQL 等）
            self.engine = create_engine(database_url)
        
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine,
            class_=Session
        )
        
        logger.info(f"数据库连接成功：{database_url}")
    
    def create_tables(self):
        """创建所有表"""
        if self.engine:
            from .db_models import SkillConfig, Tool
            from archer.agents.db_models import Agent, AgentSkillLink, AgentToolLink
            from archer.models.chat_models import ChatMessage, ChatSession  # 添加对话历史模型
            SQLModel.metadata.create_all(self.engine)
            logger.info("数据库表创建成功")
    
    def drop_tables(self):
        """删除所有表"""
        if self.engine:
            SQLModel.metadata.drop_all(self.engine)
            logger.info("数据库表已删除")
    
    def get_session(self) -> Generator[Session, None, None]:
        """获取数据库会话"""
        if not self.SessionLocal:
            self.connect()
        
        session = self.SessionLocal()
        try:
            yield session
        finally:
            session.close()
    
    def reset_database(self):
        """重置数据库（删除并重新创建）"""
        self.drop_tables()
        self.create_tables()
        logger.info("数据库已重置")


# 创建全局数据库管理器实例
db_manager = DatabaseManager()


def get_db_session() -> Generator[Session, None, None]:
    """获取数据库会话的依赖注入函数"""
    yield from db_manager.get_session()
