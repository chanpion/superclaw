from typing import List, Dict, Any, Optional
from agno.agent.agent import Agent


class OrchestratorService:
    """编排服务，协调智能体和技能的执行"""
    
    def __init__(self):
        """初始化编排服务"""
        self.agents: Dict[str, Agent] = {}
        self.tasks: Dict[str, Dict[str, Any]] = {}
    
    def register_agent(self, agent_id: str, agent: Agent):
        """注册智能体"""
        self.agents[agent_id] = agent
    
    def create_task(self, task_id: str, task: Dict[str, Any]):
        """创建任务"""
        self.tasks[task_id] = task
    
    def execute_task(self, task_id: str, agent_id: str, context: Dict[str, Any]) -> Any:
        """执行任务"""
        if agent_id not in self.agents:
            raise ValueError(f"Agent {agent_id} not found")
        
        if task_id not in self.tasks:
            raise ValueError(f"Task {task_id} not found")
        
        agent = self.agents[agent_id]
        task = self.tasks[task_id]
        
        # 执行任务 - 使用 Agno Agent 的 run 方法
        # 将任务转换为消息格式
        message = task.get("message", str(task))
        result = agent.run(message)
        
        # 处理 RunOutput 对象，提取实际内容
        if hasattr(result, 'content'):
            return result.content
        elif hasattr(result, '__dict__'):
            return vars(result)
        else:
            return result
    
    def orchestrate_workflow(self, workflow_id: str, tasks: List[Dict[str, Any]], context: Dict[str, Any]) -> Dict[str, Any]:
        """编排工作流"""
        results = {}
        
        for task_info in tasks:
            task_id = task_info.get("task_id")
            agent_id = task_info.get("agent_id")
            
            if not task_id or not agent_id:
                raise ValueError("Task ID and Agent ID are required")
            
            try:
                result = self.execute_task(task_id, agent_id, context)
                results[task_id] = result
                
                # 将当前任务的结果添加到上下文，供后续任务使用
                context[f"{task_id}_result"] = result
            except Exception as e:
                results[task_id] = {"error": str(e)}
        
        return results
    
    def get_agent_status(self, agent_id: str) -> Dict[str, Any]:
        """获取智能体状态"""
        if agent_id not in self.agents:
            raise ValueError(f"Agent {agent_id} not found")
        
        agent = self.agents[agent_id]
        return {
            "agent_id": agent_id,
            "status": "active",
            "tasks_executed": 0  # 这里可以添加实际的任务执行计数
        }


# 创建全局编排服务实例
orchestrator = OrchestratorService()
