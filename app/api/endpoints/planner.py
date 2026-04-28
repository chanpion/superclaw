"""智能体规划API端点，展示自动装配skills和tools的过程"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
from app.core.architect import architect
from app.core.gateway import verify_token
from src.archer.skills.skill_registry import global_skill_registry
from app.tools.registry import tool_registry

router = APIRouter()


class AgentPlanRequest(BaseModel):
    """智能体规划请求"""
    description: str
    task_type: str = "general"
    complexity: str = "medium"
    domain: Optional[List[str]] = None
    max_tools: int = 5


class AgentPlanResponse(BaseModel):
    """智能体规划响应"""
    status: str
    required_skills: List[str]
    selected_skills: List[str]
    required_tools: List[str]
    selected_tools: List[str]
    agent_config: Dict[str, Any]
    reasoning: Dict[str, Any]


@router.post("/plan", response_model=AgentPlanResponse)
def plan_agent_creation(request: AgentPlanRequest, current_user: str = Depends(verify_token)):
    """规划智能体创建，自动分析并装配skills和tools
    
    根据任务描述自动分析所需的技能和工具
    """
    try:
        # 注册所有可用技能到架构师
        for skill_id, skill in global_skill_registry.skills.items():
            if skill_id not in architect.skills_registry:
                architect.register_skill(skill_id, skill)
        
        # 注册所有可用工具到架构师
        for tool_id, tool_func in tool_registry.tool_functions.items():
            if tool_id not in architect.tools_registry:
                metadata = tool_registry.tools.get(tool_id, {})
                architect.register_tool(tool_id, tool_func, metadata)
        
        # 构建任务需求
        task_requirements = {
            "description": request.description,
            "type": request.task_type,
            "complexity": request.complexity,
            "domain": request.domain or [],
            "max_tools": request.max_tools
        }
        
        # 执行规划
        plan = architect.plan_agent_creation(task_requirements)
        
        return AgentPlanResponse(
            status="success",
            required_skills=plan["required_skills"],
            selected_skills=plan["selected_skills"],
            required_tools=plan["required_tools"],
            selected_tools=plan["selected_tools"],
            agent_config=plan["agent_config"],
            reasoning=plan["reasoning"]
        )
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/available-resources")
def get_available_resources(current_user: str = Depends(verify_token)):
    """获取所有可用的skills和tools"""
    try:
        # 获取所有技能
        skills = global_skill_registry.list_skills_with_metadata()
        
        # 获取所有工具
        tools = tool_registry.list_tools_with_metadata()
        
        return {
            "status": "success",
            "skills": skills,
            "tools": tools,
            "total_skills": len(skills),
            "total_tools": len(tools)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/create-with-plan")
def create_agent_with_plan(request: AgentPlanRequest, current_user: str = Depends(verify_token)):
    """根据规划自动创建智能体，自动装配skills和tools"""
    try:
        import time
        from app.core.orchestrator import orchestrator
        
        # 注册所有可用技能到架构师
        for skill_id, skill in global_skill_registry.skills.items():
            if skill_id not in architect.skills_registry:
                architect.register_skill(skill_id, skill)
        
        # 注册所有可用工具到架构师
        for tool_id, tool_func in tool_registry.tool_functions.items():
            if tool_id not in architect.tools_registry:
                metadata = tool_registry.tools.get(tool_id, {})
                architect.register_tool(tool_id, tool_func, metadata)
        
        # 构建任务需求
        task_requirements = {
            "description": request.description,
            "type": request.task_type,
            "complexity": request.complexity,
            "domain": request.domain or [],
            "max_tools": request.max_tools
        }
        
        # 执行规划
        plan = architect.plan_agent_creation(task_requirements)
        
        # 生成智能体ID
        agent_id = f"auto_agent_{int(time.time())}"
        
        # 创建智能体
        agent = architect.create_agent(
            agent_id=agent_id,
            name=f"Auto {request.task_type.capitalize()} Agent",
            description=f"Auto-created agent for: {request.description[:50]}...",
            skills=plan["selected_skills"],
            config=plan["agent_config"],
            tools=plan["selected_tools"]
        )
        
        # 保存规划信息
        agent._creation_plan = plan
        
        # 注册到编排器
        orchestrator.register_agent(agent_id, agent)
        
        return {
            "status": "success",
            "agent_id": agent_id,
            "plan": plan,
            "message": f"Agent created with {len(plan['selected_skills'])} skills and {len(plan['selected_tools'])} tools"
        }
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
