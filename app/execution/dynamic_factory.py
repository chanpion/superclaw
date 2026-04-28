import time
from typing import Dict, Any, List

from agno.agent.agent import Agent

from app.core.architect import architect


class DynamicAgentFactory:
    """动态智能体工厂，用于创建智能体实例"""
    
    def __init__(self):
        """初始化动态智能体工厂"""
        self.agents: Dict[str, Agent] = {}
    
    def create_agent(self, agent_id: str, agent_config: Dict[str, Any]) -> Agent:
        """创建智能体"""
        # 从配置中提取智能体信息
        name = agent_config.get("name", f"Agent_{agent_id}")
        description = agent_config.get("description", "Dynamic agent")
        skills = agent_config.get("skills", [])
        config = agent_config.get("config", {})
        tools = agent_config.get("tools", [])  # 支持tools配置
        model = agent_config.get("model", None)  # 支持model配置
        
        # 使用架构师智能体创建智能体
        agent = architect.create_agent(agent_id, name, description, skills, config, tools, model)
        
        # 存储智能体实例
        self.agents[agent_id] = agent
        
        return agent
    
    def get_agent(self, agent_id: str) -> Agent:
        """获取智能体"""
        if agent_id not in self.agents:
            raise ValueError(f"Agent {agent_id} not found")
        return self.agents[agent_id]
    
    def list_agents(self) -> List[str]:
        """列出所有智能体ID"""
        return list(self.agents.keys())
    
    def remove_agent(self, agent_id: str):
        """移除智能体"""
        if agent_id in self.agents:
            del self.agents[agent_id]
    
    def create_agent_from_task(self, task_requirements: Dict[str, Any]) -> Dict[str, Any]:
        """根据任务需求创建智能体"""
        # 使用架构师智能体规划智能体创建
        plan = architect.plan_agent_creation(task_requirements)
        
        # 生成智能体ID
        agent_id = f"agent_{int(time.time())}"
        
        # 创建智能体配置
        agent_config = {
            "name": f"Task Agent {agent_id}",
            "description": f"Agent created for task: {task_requirements.get('task_name', 'Unknown')}",
            "skills": plan.get("selected_skills", []),
            "tools": plan.get("selected_tools", []),
            "model": plan.get("model", None),
            "config": plan.get("agent_config", {})
        }
        
        # 创建智能体
        agent = self.create_agent(agent_id, agent_config)
        
        return {
            "agent_id": agent_id,
            "agent": agent,
            "creation_plan": plan
        }


# 创建全局动态智能体工厂实例
dynamic_agent_factory = DynamicAgentFactory()
