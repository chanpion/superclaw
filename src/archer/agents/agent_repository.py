"""
Agent Repository - Agent 实体数据访问层
"""
from typing import Optional, List, Dict, Any
from sqlmodel import Session, select
import logging

# 直接从 db_models 模块导入，避免循环导入
from archer.agents.agent_entity import AgentConf

logger = logging.getLogger(__name__)


class AgentRepository:
    """Agent 数据仓库"""
    
    def __init__(self, session: Session):
        self.session = session
    
    def create(self, agent_id: str, agent_data: Dict[str, Any]) -> AgentConf:
        """创建 Agent"""
        db_agent = AgentConf(
            id=agent_id,
            **agent_data
        )
        self.session.add(db_agent)
        self.session.commit()
        self.session.refresh(db_agent)
        logger.info(f"Agent 创建成功 | id: {agent_id}, name: {agent_data.get('name')}")
        return db_agent
    
    def get(self, agent_id: str) -> Optional[AgentConf]:
        """根据 ID 获取 Agent"""
        statement = select(AgentConf).where(AgentConf.id == agent_id)
        result = self.session.exec(statement)
        return result.first()
    
    def get_by_name(self, name: str) -> Optional[AgentConf]:
        """根据名称获取 Agent"""
        statement = select(AgentConf).where(AgentConf.name == name)
        result = self.session.exec(statement)
        return result.first()
    
    def update(self, agent_id: str, agent_data: Dict[str, Any]) -> Optional[AgentConf]:
        """根据 ID 更新 Agent"""
        db_agent = self.get(agent_id)
        if not db_agent:
            return None
        
        for key, value in agent_data.items():
            setattr(db_agent, key, value)
        
        self.session.add(db_agent)
        self.session.commit()
        self.session.refresh(db_agent)
        logger.info(f"Agent 更新成功 | id: {agent_id}")
        return db_agent
    
    def update_by_name(self, name: str, agent_data: Dict[str, Any]) -> Optional[AgentConf]:
        """根据名称更新 Agent"""
        db_agent = self.get_by_name(name)
        if not db_agent:
            logger.warning(f"Agent 不存在 | name: {name}")
            return None
        
        for key, value in agent_data.items():
            setattr(db_agent, key, value)
        
        self.session.add(db_agent)
        self.session.commit()
        self.session.refresh(db_agent)
        logger.info(f"Agent 更新成功 | name: {name}")
        return db_agent
    
    def delete(self, agent_id: str) -> bool:
        """删除 Agent"""
        db_agent = self.get(agent_id)
        if not db_agent:
            return False
        
        self.session.delete(db_agent)
        self.session.commit()
        logger.info(f"Agent 删除成功 | id: {agent_id}")
        return True
    
    def list_all(self, skip: int = 0, limit: int = 100, 
                 status: Optional[str] = None, 
                 agent_type: Optional[str] = None) -> List[AgentConf]:
        """列出所有 Agents（支持筛选）"""
        statement = select(AgentConf)
        
        # 添加筛选条件
        if status:
            statement = statement.where(AgentConf.status == status)
        if agent_type:
            statement = statement.where(AgentConf.agent_type == agent_type)
        
        # 添加分页
        statement = statement.offset(skip).limit(limit)
        
        results = self.session.exec(statement)
        return results.all()
    
    def add_skill(self, agent_id: str, skill_id: str):
        """为 Agent 添加技能"""
        agent = self.get(agent_id)
        if not agent:
            raise ValueError(f"Agent {agent_id} not found")
        
        # 检查是否已存在
        if skill_id in (agent.skill_ids or []):
            return
        
        # 添加到 ID 列表
        if agent.skill_ids is None:
            agent.skill_ids = []
        agent.skill_ids.append(skill_id)
        
        self.session.add(agent)
        self.session.commit()
        self.session.refresh(agent)
        logger.info(f"Agent 添加技能 | agent_id: {agent_id}, skill_id: {skill_id}")
    
    def remove_skill(self, agent_id: str, skill_id: str):
        """移除 Agent 的技能"""
        agent = self.get(agent_id)
        if not agent or not agent.skill_ids:
            return
        
        # 从 ID 列表中移除
        if skill_id in agent.skill_ids:
            agent.skill_ids.remove(skill_id)
            self.session.add(agent)
            self.session.commit()
            self.session.refresh(agent)
        
        logger.info(f"Agent 移除技能 | agent_id: {agent_id}, skill_id: {skill_id}")
    
    def add_tool(self, agent_id: str, tool_id: str):
        """为 Agent 添加工具"""
        agent = self.get(agent_id)
        if not agent:
            raise ValueError(f"Agent {agent_id} not found")
        
        # 检查是否已存在
        if tool_id in (agent.tool_ids or []):
            return
        
        # 添加到 ID 列表
        if agent.tool_ids is None:
            agent.tool_ids = []
        agent.tool_ids.append(tool_id)
        
        self.session.add(agent)
        self.session.commit()
        self.session.refresh(agent)
        logger.info(f"Agent 添加工具 | agent_id: {agent_id}, tool_id: {tool_id}")
    
    def remove_tool(self, agent_id: str, tool_id: str):
        """移除 Agent 的工具"""
        agent = self.get(agent_id)
        if not agent or not agent.tool_ids:
            return
        
        # 从 ID 列表中移除
        if tool_id in agent.tool_ids:
            agent.tool_ids.remove(tool_id)
            self.session.add(agent)
            self.session.commit()
            self.session.refresh(agent)
        
        logger.info(f"Agent 移除工具 | agent_id: {agent_id}, tool_id: {tool_id}")
