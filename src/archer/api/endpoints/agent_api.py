"""
SubAgent 管理 API - 实现子智能体的 CRUD 操作
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from datetime import datetime
import logging

from src.archer.models.database import get_db_session
from sqlalchemy.orm import Session

from archer.agents import AgentRepository, AgentConf
from src.archer.skills import SkillRepository
from src.archer.tools import ToolRepository

# 配置日志
logger = logging.getLogger(__name__)

router = APIRouter()


# ============== Schema 定义 ==============

class SubAgentCreate(BaseModel):
    """创建 SubAgent 的请求模型"""
    name: str
    description: str
    agent_type: Optional[str] = "subagent"
    system_prompt: Optional[Dict[str, Any]] = None  # 系统提示词配置
    config: Optional[Dict[str, Any]] = None
    status: Optional[str] = "active"
    skill_ids: Optional[List[str]] = []
    tool_ids: Optional[List[str]] = []


class SubAgentUpdate(BaseModel):
    """更新 SubAgent 的请求模型"""
    name: Optional[str] = None
    description: Optional[str] = None
    agent_type: Optional[str] = None
    system_prompt: Optional[Dict[str, Any]] = None  # 系统提示词配置
    config: Optional[Dict[str, Any]] = None
    status: Optional[str] = None
    skill_ids: Optional[List[str]] = None
    tool_ids: Optional[List[str]] = None


class SubAgentResponse(BaseModel):
    """SubAgent 响应模型"""
    id: str
    name: str
    description: str
    agent_type: str
    system_prompt: Optional[Dict[str, Any]] = None  # 系统提示词
    config: Optional[Dict[str, Any]] = None
    status: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    skills: List[str] = []
    tools: List[str] = []


# ============== 辅助函数 ==============

def get_agent_repository(db: Session = Depends(get_db_session)) -> AgentRepository:
    """获取 Agent Repository"""
    return AgentRepository(db)


def get_skill_repository(db: Session = Depends(get_db_session)) -> SkillRepository:
    """获取 Skill Repository"""
    return SkillRepository(db)


def get_tool_repository(db: Session = Depends(get_db_session)) -> ToolRepository:
    """获取 Tool Repository"""
    return ToolRepository(db)


# ============== API 接口 ==============

@router.post("/agents", response_model=SubAgentResponse, summary="创建 SubAgent")
async def create_subagent(
    agent_data: SubAgentCreate,
    agent_repo: AgentRepository = Depends(get_agent_repository)
):
    """
    创建一个新的 SubAgent
    
    - **name**: SubAgent 名称（必需）
    - **description**: SubAgent 描述（必需）
    - **agent_type**: SubAgent 类型，默认为 "subagent"
    - **config**: SubAgent 配置（JSON 对象）
    - **status**: SubAgent 状态，默认为 "active"
    - **skill_ids**: 关联的技能 ID 列表
    - **tool_ids**: 关联的工具 ID 列表
    """
    try:
        # 生成 Agent ID
        agent_id = f"subagent_{agent_data.name.lower().replace(' ', '_')}_{datetime.utcnow().timestamp()}"
        
        # 准备数据库模型数据
        db_agent_data = {
            "name": agent_data.name,
            "description": agent_data.description,
            "agent_type": agent_data.agent_type,
            "system_prompt": agent_data.system_prompt,
            "config": agent_data.config,
            "status": agent_data.status
        }
        
        # 创建 Agent
        db_agent = agent_repo.create(agent_id=agent_id, agent_data=db_agent_data)
        
        # 添加技能关联
        if agent_data.skill_ids:
            for skill_id in agent_data.skill_ids:
                # 直接检查是否存在
                try:
                    agent_repo.add_skill(agent_id, skill_id)
                except Exception as e:
                    logger.warning(f"Skill {skill_id} 不存在或无法添加：{str(e)}")
        
        # 添加工具关联
        if agent_data.tool_ids:
            for tool_id in agent_data.tool_ids:
                # 直接检查是否存在
                try:
                    agent_repo.add_tool(agent_id, tool_id)
                except Exception as e:
                    logger.warning(f"Tool {tool_id} 不存在或无法添加：{str(e)}")
        
        logger.info(f"创建 SubAgent 成功 | id: {agent_id}, name: {agent_data.name}")
        
        return db_agent
        
    except Exception as e:
        logger.error(f"创建 SubAgent 失败：{str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"创建失败：{str(e)}")


@router.get("/agents", response_model=List[SubAgentResponse], summary="获取所有 SubAgent")
async def list_subagents(
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    agent_type: Optional[str] = None,
    agent_repo: AgentRepository = Depends(get_agent_repository)
):
    """
    获取所有 SubAgent 列表
    
    - **skip**: 跳过数量，用于分页
    - **limit**: 返回数量限制，默认 100
    - **status**: 按状态筛选
    - **agent_type**: 按类型筛选
    """
    try:
        agents = agent_repo.list_all(skip=skip, limit=limit, status=status, agent_type=agent_type)
        return agents
        
    except Exception as e:
        logger.error(f"获取 SubAgent 列表失败：{str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取失败：{str(e)}")


@router.get("/agents/{agent_id}", response_model=SubAgentResponse, summary="获取单个 SubAgent")
async def get_subagent(
    agent_id: str,
    agent_repo: AgentRepository = Depends(get_agent_repository)
):
    """
    根据 ID 获取 SubAgent 详细信息
    """
    try:
        agent = agent_repo.get(agent_id)
        
        if not agent:
            raise HTTPException(status_code=404, detail=f"SubAgent {agent_id} 不存在")
        
        return agent
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取 SubAgent 失败：{str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取失败：{str(e)}")


@router.put("/agents/{agent_id}", response_model=SubAgentResponse, summary="更新 SubAgent")
async def update_subagent(
    agent_id: str,
    agent_data: SubAgentUpdate,
    agent_repo: AgentRepository = Depends(get_agent_repository),
    db: Session = Depends(get_db_session)
):
    """
    更新 SubAgent 信息
    
    - **name**: 新名称（可选）
    - **description**: 新描述（可选）
    - **agent_type**: 新类型（可选）
    - **config**: 新配置（可选）
    - **status**: 新状态（可选）
    - **skill_ids**: 新的技能 ID 列表（会替换原有关系）
    - **tool_ids**: 新的工具 ID 列表（会替换原有关系）
    """
    try:
        # 检查 Agent 是否存在
        existing_agent = agent_repo.get(agent_id)
        if not existing_agent:
            raise HTTPException(status_code=404, detail=f"SubAgent {agent_id} 不存在")
        
        # 准备更新数据
        update_data = {}
        if agent_data.name is not None:
            update_data["name"] = agent_data.name
        if agent_data.description is not None:
            update_data["description"] = agent_data.description
        if agent_data.agent_type is not None:
            update_data["agent_type"] = agent_data.agent_type
        if agent_data.config is not None:
            update_data["config"] = agent_data.config
        if agent_data.status is not None:
            update_data["status"] = agent_data.status
        
        # 更新 Agent
        db_agent = agent_repo.update(agent_id, update_data)
        
        # 更新技能关联（如果提供）
        if agent_data.skill_ids is not None:
            # 移除所有现有技能关联
            existing_skills = agent_repo.get(agent_id).skills if agent_repo.get(agent_id) else []
            for skill_link in existing_skills:
                agent_repo.remove_skill(agent_id, skill_link.skill_id)
            
            # 添加新的技能关联
            skill_repo = get_skill_repository(db)
            for skill_id in agent_data.skill_ids:
                if skill_repo.exists(skill_id):
                    agent_repo.add_skill(agent_id, skill_id)
        
        # 更新工具关联（如果提供）
        if agent_data.tool_ids is not None:
            # 移除所有现有工具关联
            existing_tools = agent_repo.get(agent_id).tools if agent_repo.get(agent_id) else []
            for tool_link in existing_tools:
                agent_repo.remove_tool(agent_id, tool_link.tool_id)
            
            # 添加新的工具关联
            tool_repo = get_tool_repository(db)
            for tool_id in agent_data.tool_ids:
                if tool_repo.exists(tool_id):
                    agent_repo.add_tool(agent_id, tool_id)
        
        logger.info(f"更新 SubAgent 成功 | id: {agent_id}")
        
        # 重新获取最新的 Agent 信息
        updated_agent = agent_repo.get(agent_id)
        return updated_agent
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新 SubAgent 失败：{str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"更新失败：{str(e)}")


@router.delete("/agents/{agent_id}", summary="删除 SubAgent")
async def delete_subagent(
    agent_id: str,
    db: Session = Depends(get_db_session),
    agent_repo: AgentRepository = Depends(get_agent_repository)
):
    """
    删除 SubAgent（包括关联关系）
    """
    try:
        # 检查 Agent 是否存在
        existing_agent = agent_repo.get(agent_id)
        if not existing_agent:
            raise HTTPException(status_code=404, detail=f"SubAgent {agent_id} 不存在")
        
        # 删除 Agent（会自动删除关联关系）
        agent_repo.delete(agent_id)
        
        logger.info(f"删除 SubAgent 成功 | id: {agent_id}")
        
        return {"message": f"SubAgent {agent_id} 已删除"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除 SubAgent 失败：{str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"删除失败：{str(e)}")


@router.post("/agents/{agent_id}/skills/{skill_id}", summary="添加技能到 SubAgent")
async def add_skill_to_subagent(
    agent_id: str,
    skill_id: str,
    db: Session = Depends(get_db_session),
    agent_repo: AgentRepository = Depends(get_agent_repository)
):
    """
    添加一个技能到 SubAgent
    """
    try:
        # 检查 Agent 是否存在
        if not agent_repo.get(agent_id):
            raise HTTPException(status_code=404, detail=f"SubAgent {agent_id} 不存在")
        
        # 检查 Skill 是否存在
        skill_repo = get_skill_repository(db)
        if not skill_repo.exists(skill_id):
            raise HTTPException(status_code=404, detail=f"Skill {skill_id} 不存在")
        
        # 添加关联
        agent_repo.add_skill(agent_id, skill_id)
        
        logger.info(f"添加技能到 SubAgent | agent_id: {agent_id}, skill_id: {skill_id}")
        
        return {"message": f"技能 {skill_id} 已添加到 SubAgent {agent_id}"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"添加技能失败：{str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"添加失败：{str(e)}")


@router.delete("/agents/{agent_id}/skills/{skill_id}", summary="从 SubAgent 移除技能")
async def remove_skill_from_subagent(
    agent_id: str,
    skill_id: str,
    db: Session = Depends(get_db_session),
    agent_repo: AgentRepository = Depends(get_agent_repository)
):
    """
    从 SubAgent 移除一个技能
    """
    try:
        # 检查 Agent 是否存在
        if not agent_repo.get(agent_id):
            raise HTTPException(status_code=404, detail=f"SubAgent {agent_id} 不存在")
        
        # 移除关联
        agent_repo.remove_skill(agent_id, skill_id)
        
        logger.info(f"从 SubAgent 移除技能 | agent_id: {agent_id}, skill_id: {skill_id}")
        
        return {"message": f"技能 {skill_id} 已从 SubAgent {agent_id} 移除"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"移除技能失败：{str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"移除失败：{str(e)}")


@router.post("/agents/{agent_id}/tools/{tool_id}", summary="添加工具到 SubAgent")
async def add_tool_to_subagent(
    agent_id: str,
    tool_id: str,
    db: Session = Depends(get_db_session),
    agent_repo: AgentRepository = Depends(get_agent_repository)
):
    """
    添加一个工具到 SubAgent
    """
    try:
        # 检查 Agent 是否存在
        if not agent_repo.get(agent_id):
            raise HTTPException(status_code=404, detail=f"SubAgent {agent_id} 不存在")
        
        # 检查 Tool 是否存在
        tool_repo = get_tool_repository(db)
        if not tool_repo.exists(tool_id):
            raise HTTPException(status_code=404, detail=f"Tool {tool_id} 不存在")
        
        # 添加关联
        agent_repo.add_tool(agent_id, tool_id)
        
        logger.info(f"添加工具到 SubAgent | agent_id: {agent_id}, tool_id: {tool_id}")
        
        return {"message": f"工具 {tool_id} 已添加到 SubAgent {agent_id}"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"添加工具失败：{str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"添加失败：{str(e)}")


@router.delete("/agents/{agent_id}/tools/{tool_id}", summary="从 SubAgent 移除工具")
async def remove_tool_from_subagent(
    agent_id: str,
    tool_id: str,
    db: Session = Depends(get_db_session),
    agent_repo: AgentRepository = Depends(get_agent_repository)
):
    """
    从 SubAgent 移除一个工具
    """
    try:
        # 检查 Agent 是否存在
        if not agent_repo.get(agent_id):
            raise HTTPException(status_code=404, detail=f"SubAgent {agent_id} 不存在")
        
        # 移除关联
        agent_repo.remove_tool(agent_id, tool_id)
        
        logger.info(f"从 SubAgent 移除工具 | agent_id: {agent_id}, tool_id: {tool_id}")
        
        return {"message": f"工具 {tool_id} 已从 SubAgent {agent_id} 移除"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"移除工具失败：{str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"移除失败：{str(e)}")
