from typing import Dict, Any, List, Optional
from agno.agent.agent import Agent
from app.skills.audit_logs import audit_logger
import time
import asyncio
from pathlib import Path
import logging

# 配置日志
logger = logging.getLogger(__name__)

# 确保 logs 目录存在
log_dir = Path(__file__).parent.parent / "logs"
log_dir.mkdir(exist_ok=True)

# 配置文件处理器（如果还没有添加）
if not logger.handlers:
    file_handler = logging.FileHandler(log_dir / "app.log", encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    logger.setLevel(logging.DEBUG)


class AgnoExecutionEngine:
    """Agno 执行引擎，用于执行智能体和技能"""
    
    def __init__(self):
        """初始化执行引擎"""
        pass
    
    def execute_task(self, agent: Agent, task: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """执行任务（同步版本）"""
        # 使用异步方式执行
        return asyncio.run(self.aexecute_task(agent, task, context))
    
    async def aexecute_task(self, agent: Agent, task: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """执行任务（异步版本）"""
        start_time = time.time()
        
        try:
            # 执行任务 - 使用 Agno Agent 的 arun 异步方法
            # 将任务转换为消息格式
            message = task.get("message", task.get("action", str(task)))
            result = await agent.arun(message)
            
            # 处理 RunOutput 对象，提取实际内容
            if hasattr(result, 'content'):
                extracted_result = result.content
            elif hasattr(result, '__dict__'):
                extracted_result = vars(result)
            else:
                extracted_result = result
            
            # 计算执行时间
            execution_time = time.time() - start_time
            
            # 记录执行日志
            audit_logger.log_skill_execution(
                skill_id=task.get("skill_id", "unknown"),
                agent_id=agent.id,
                input_data=task,
                output_data=extracted_result,
                execution_time=execution_time
            )
            
            return {
                "status": "success",
                "result": extracted_result,
                "execution_time": execution_time
            }
        except Exception as e:
            # 记录错误日志
            audit_logger.log_error(
                error_type="execution_error",
                message=str(e),
                context={"agent_id": agent.id, "task": task}
            )
            
            return {
                "status": "error",
                "error": str(e)
            }
    
    def execute_workflow(self, workflow: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """执行工作流"""
        workflow_id = workflow.get("id", f"workflow_{int(time.time())}")
        tasks = workflow.get("tasks", [])
        
        results = {}
        
        for task in tasks:
            agent_id = task.get("agent_id")
            task_data = task.get("task")
            
            if not agent_id or not task_data:
                results[task.get("id", "unknown")] = {
                    "status": "error",
                    "error": "Missing agent_id or task data"
                }
                continue
            
            # 这里应该从智能体注册表中获取智能体
            # 暂时使用一个模拟的智能体
            from app.core.orchestrator import orchestrator
            try:
                agent = orchestrator.agents.get(agent_id)
                if not agent:
                    results[task.get("id", "unknown")] = {
                        "status": "error",
                        "error": f"Agent {agent_id} not found"
                    }
                    continue
                
                # 执行任务
                execution_result = self.execute_task(agent, task_data, context)
                results[task.get("id", "unknown")] = execution_result
                
                # 将当前任务的结果添加到上下文
                if execution_result.get("status") == "success":
                    context[f"task_{task.get('id', 'unknown')}_result"] = execution_result.get("result")
            except Exception as e:
                results[task.get("id", "unknown")] = {
                    "status": "error",
                    "error": str(e)
                }
        
        return {
            "workflow_id": workflow_id,
            "results": results
        }
    
    def execute_team(self, team: Dict[str, Any], task: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """执行团队任务"""
        team_id = team.get("id", f"team_{int(time.time())}")
        agents = team.get("agents", [])
        
        results = {}
        
        for agent_info in agents:
            agent_id = agent_info.get("id")
            role = agent_info.get("role")
            
            if not agent_id:
                results[agent_id] = {
                    "status": "error",
                    "error": "Missing agent_id"
                }
                continue
            
            # 这里应该从智能体注册表中获取智能体
            # 暂时使用一个模拟的智能体
            from app.core.orchestrator import orchestrator
            try:
                agent = orchestrator.agents.get(agent_id)
                if not agent:
                    results[agent_id] = {
                        "status": "error",
                        "error": f"Agent {agent_id} not found"
                    }
                    continue
                
                # 为每个智能体准备任务
                agent_task = {
                    **task,
                    "role": role
                }
                
                # 执行任务
                execution_result = self.execute_task(agent, agent_task, context)
                results[agent_id] = execution_result
            except Exception as e:
                results[agent_id] = {
                    "status": "error",
                    "error": str(e)
                }
        
        return {
            "team_id": team_id,
            "results": results
        }


# 创建全局执行引擎实例
execution_engine = AgnoExecutionEngine()
