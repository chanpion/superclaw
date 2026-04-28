from typing import Dict, Any, List, Optional
from app.execution.dynamic_factory import dynamic_agent_factory
from app.execution.engine import execution_engine


class SubAgentManager:
    """子智能体管理器，用于管理子智能体的执行"""
    
    def __init__(self):
        """初始化子智能体管理器"""
        pass
    
    def create_subagent(self, task_requirements: Dict[str, Any]) -> Dict[str, Any]:
        """创建子智能体"""
        # 使用动态智能体工厂创建子智能体
        result = dynamic_agent_factory.create_agent_from_task(task_requirements)
        return result
    
    def execute_subagent(self, agent_id: str, task: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """执行子智能体任务"""
        # 获取子智能体
        agent = dynamic_agent_factory.get_agent(agent_id)
        
        # 执行任务
        return execution_engine.execute_task(agent, task, context)
    
    def list_subagents(self) -> List[str]:
        """列出所有子智能体ID"""
        return dynamic_agent_factory.list_agents()
    
    def remove_subagent(self, agent_id: str) -> Dict[str, Any]:
        """移除子智能体"""
        dynamic_agent_factory.remove_agent(agent_id)
        return {
            "status": "success",
            "agent_id": agent_id
        }


# 创建全局子智能体管理器实例
subagent_manager = SubAgentManager()
