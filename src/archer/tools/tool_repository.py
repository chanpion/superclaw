"""
Tool Repository - Tool 实体数据访问层
"""
from typing import Optional, List, Dict, Any
from sqlmodel import Session, select
import logging

from ..models.db_models import Tool

logger = logging.getLogger(__name__)


class ToolRepository:
    """Tool 数据仓库"""
    
    def __init__(self, session: Session):
        self.session = session
    
    def create(self, tool_data: Dict[str, Any]) -> Tool:
        """创建 Tool"""
        db_tool = Tool(**tool_data)
        self.session.add(db_tool)
        self.session.commit()
        self.session.refresh(db_tool)
        logger.info(f"Tool 创建成功 | id: {tool_data['tool_id']}, name: {tool_data['name']}")
        return db_tool
    
    def get(self, tool_id: str) -> Optional[Tool]:
        """获取 Tool"""
        statement = select(Tool).where(Tool.tool_id == tool_id)
        result = self.session.exec(statement)
        return result.first()
    
    def update(self, tool_id: str, tool_data: Dict[str, Any]) -> Optional[Tool]:
        """更新 Tool"""
        db_tool = self.get(tool_id)
        if not db_tool:
            return None
        
        for key, value in tool_data.items():
            if key != 'tool_id':  # tool_id 不可修改
                setattr(db_tool, key, value)
        
        self.session.add(db_tool)
        self.session.commit()
        self.session.refresh(db_tool)
        logger.info(f"Tool 更新成功 | id: {tool_id}")
        return db_tool
    
    def delete(self, tool_id: str) -> bool:
        """删除 Tool"""
        db_tool = self.get(tool_id)
        if not db_tool:
            return False
        
        self.session.delete(db_tool)
        self.session.commit()
        logger.info(f"Tool 删除成功 | id: {tool_id}")
        return True
    
    def list_all(self, skip: int = 0, limit: int = 100) -> List[Tool]:
        """列出所有 Tools"""
        statement = select(Tool).offset(skip).limit(limit)
        results = self.session.exec(statement)
        return results.all()
    
    def exists(self, tool_id: str) -> bool:
        """检查 Tool 是否存在"""
        return self.get(tool_id) is not None
