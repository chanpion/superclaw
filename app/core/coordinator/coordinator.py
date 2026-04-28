"""
协调员 - 负责协调多个 Agent 并行执行任务计划
"""
from typing import Dict, Any, List, Optional
import logging
import asyncio
import time

from app.planning import Plan, SubTask, TaskStatus
from app.execution.engine import execution_engine
from app.core.orchestrator import orchestrator

logger = logging.getLogger(__name__)


class Coordinator:
    """任务协调员"""
    
    def __init__(self):
        """初始化协调员"""
        self.executing_plans: Dict[str, Plan] = {}  # 正在执行的计划
        self.max_concurrent_tasks = 3  # 最大并发任务数
    
    async def execute_plan(self, plan: Plan, user_id: str) -> Dict[str, Any]:
        """
        执行任务计划
        
        Args:
            plan: 任务计划
            user_id: 用户 ID
            
        Returns:
            执行结果
        """
        logger.info(f"开始执行计划 | plan_id: {plan.id}, user_id: {user_id}")
        
        # 【新增】检查是否是快速回复计划
        if plan.metadata.get("is_quick"):
            logger.info(f"快速回复计划，直接处理")
            return await self._execute_quick_plan(plan, user_id)
        
        # 记录计划
        self.executing_plans[plan.id] = plan
        plan.start()
        
        try:
            # 循环执行任务，直到所有任务完成或失败
            while not plan.is_complete() and not plan.is_failed():
                # 获取可以执行的任务
                ready_tasks = plan.get_ready_tasks()
                
                if not ready_tasks:
                    # 没有可执行的任务，等待一下
                    await asyncio.sleep(0.5)
                    continue
                
                # 限制并发数量
                tasks_to_execute = ready_tasks[:self.max_concurrent_tasks]
                
                logger.info(f"准备执行 {len(tasks_to_execute)} 个任务")
                
                # 并发执行任务
                execution_tasks = []
                for task in tasks_to_execute:
                    task.start()
                    execution_tasks.append(self._execute_subtask(task, user_id))
                
                # 等待所有任务完成
                results = await asyncio.gather(*execution_tasks, return_exceptions=True)
                
                # 处理执行结果
                for task, result in zip(tasks_to_execute, results):
                    if isinstance(result, Exception):
                        task.fail(str(result))
                        logger.error(f"任务执行失败 | task_id: {task.id}, error: {str(result)}")
                    else:
                        task.complete(result)
                        logger.info(f"任务执行完成 | task_id: {task.id}, status: {task.status}")
            
            # 计划完成
            if plan.is_complete():
                plan.complete()
                logger.info(f"✅ 计划执行完成 | plan_id: {plan.id}")
                
                # 汇总所有子任务的结果
                return self._summarize_results(plan)
            else:
                logger.error(f"❌ 计划执行失败 | plan_id: {plan.id}")
                return {
                    "status": "failed",
                    "error": "One or more subtasks failed"
                }
        
        except Exception as e:
            logger.error(f"计划执行异常 | plan_id: {plan.id}, error: {str(e)}", exc_info=True)
            return {
                "status": "error",
                "error": str(e)
            }
        
        finally:
            # 清理执行记录
            if plan.id in self.executing_plans:
                del self.executing_plans[plan.id]
    
    async def _execute_subtask(self, subtask: SubTask, user_id: str) -> Any:
        """
        执行单个子任务
        
        Args:
            subtask: 子任务
            user_id: 用户 ID
            
        Returns:
            执行结果
        """
        logger.info(f"执行子任务 | task_id: {subtask.id}, name: {subtask.name}, agent_type: {subtask.agent_type}")
        
        try:
            # 根据 agent_type 创建或选择合适的 Agent
            agent = await self._get_agent_for_task(subtask, user_id)
            
            # 构建任务消息
            task_message = self._build_task_message(subtask)
            
            # 执行任务
            logger.info(f"Agent 执行任务 | agent_id: {agent.id}")
            execution_result = await execution_engine.aexecute_task(
                agent=agent,
                task={
                    "message": task_message,
                    "action": "execute",
                    "skill_id": subtask.agent_type,
                    "parameters": subtask.parameters
                },
                context={"user_id": user_id}
            )
            
            if execution_result.get("status") == "success":
                logger.info(f"✓ 子任务完成 | task_id: {subtask.id}")
                return execution_result.get("result")
            else:
                error_msg = execution_result.get("error", "Unknown error")
                raise Exception(error_msg)
        
        except Exception as e:
            logger.error(f"✗ 子任务执行失败 | task_id: {subtask.id}, error: {str(e)}", exc_info=True)
            raise
    
    async def _get_agent_for_task(self, subtask: SubTask, user_id: str):
        """
        为子任务获取合适的 Agent
        
        Args:
            subtask: 子任务
            user_id: 用户 ID
            
        Returns:
            Agent 实例
        """
        # 根据 agent_type 映射到具体的 Agent ID
        agent_type_map = {
            "researcher": "agent_researcher",
            "engineer": "agent_engineer",
            "writer": "agent_writer",
            "analyst": "agent_analyst",
            "creator": "agent_creator",
            "general": "agent_general"
        }
        
        agent_id = agent_type_map.get(subtask.agent_type, "agent_general")
        
        # 检查 Agent 是否存在，不存在则创建
        if agent_id in orchestrator.agents:
            logger.debug(f"使用已存在的 Agent | agent_id: {agent_id}")
            return orchestrator.agents[agent_id]
        
        # 创建新的 Agent
        logger.info(f"创建新 Agent | agent_id: {agent_id}, type: {subtask.agent_type}")
        from app.core.architect import architect
        
        agent = architect.create_agent(
            agent_id=agent_id,
            name=f"{subtask.agent_type.capitalize()} Agent",
            description=f"Specialized in {subtask.agent_type} tasks",
            skills=[],  # TODO: 根据任务类型选择合适的技能
            config={},
            tools=[]  # TODO: 根据任务类型选择合适的工具
        )
        
        orchestrator.register_agent(agent_id, agent)
        return agent
    
    def _build_task_message(self, subtask: SubTask) -> str:
        """
        构建任务执行消息
        
        Args:
            subtask: 子任务
            
        Returns:
            任务消息字符串
        """
        message = f"{subtask.description}"
        
        # 如果有参数，添加到消息中
        if subtask.parameters:
            params_str = ", ".join(f"{k}={v}" for k, v in subtask.parameters.items())
            message += f" (参数：{params_str})"
        
        return message
    
    def _summarize_results(self, plan: Plan) -> Dict[str, Any]:
        """
        汇总所有子任务的执行结果
        
        Args:
            plan: 任务计划
            
        Returns:
            汇总结果
        """
        logger.info(f"汇总计划执行结果 | plan_id: {plan.id}")
        
        results = []
        for subtask in plan.subtasks:
            if subtask.status == TaskStatus.COMPLETED:
                results.append({
                    "task_id": subtask.id,
                    "name": subtask.name,
                    "status": "completed",
                    "result": subtask.result
                })
            elif subtask.status == TaskStatus.FAILED:
                results.append({
                    "task_id": subtask.id,
                    "name": subtask.name,
                    "status": "failed",
                    "error": subtask.error
                })
        
        # 生成最终回复
        final_response = self._generate_final_response(results, plan)
        
        return {
            "status": "success",
            "plan_id": plan.id,
            "results": results,
            "final_response": final_response,
            "total_time": plan.completed_at - plan.started_at if plan.completed_at and plan.started_at else None
        }
    
    def _generate_final_response(self, results: List[Dict[str, Any]], plan: Plan) -> str:
        """
        生成最终的回复文本
        
        Args:
            results: 子任务结果列表
            plan: 任务计划
            
        Returns:
            最终回复文本
        """
        completed_count = sum(1 for r in results if r["status"] == "completed")
        failed_count = sum(1 for r in results if r["status"] == "failed")
        
        response_parts = []
        
        # 开头
        if completed_count == len(results):
            response_parts.append(f"✅ 任务已完成！共执行了 {len(results)} 个子任务。")
        elif failed_count > 0:
            response_parts.append(f"⚠️ 任务部分完成：{completed_count} 个成功，{failed_count} 个失败。")
        
        # 各子任务结果
        response_parts.append("\n📋 执行详情:")
        for i, result in enumerate(results, 1):
            status_icon = "✓" if result["status"] == "completed" else "✗"
            response_parts.append(f"{i}. {status_icon} {result['name']}")
            
            # 如果有具体结果，简要展示
            if result["status"] == "completed" and result.get("result"):
                result_text = str(result["result"])[:200]  # 限制长度
                if len(str(result["result"])) > 200:
                    result_text += "..."
                response_parts.append(f"   结果：{result_text}")
        
        return "\n".join(response_parts)

    async def _execute_quick_plan(self, plan: Plan, user_id: str) -> Dict[str, Any]:
        """
        执行快速回复计划（简单问题直接回复）
        
        Args:
            plan: 快速回复计划
            user_id: 用户 ID
            
        Returns:
            执行结果
        """
        logger.info(f"执行快速回复计划 | plan_id: {plan.id}")
        
        start_time = time.time()
        
        try:
            # 获取原始请求
            request = plan.original_request
            
            # 创建一个通用的 Agent 来回答
            agent = await self._get_general_agent(user_id)
            
            # 直接让 Agent 回答
            execution_result = await execution_engine.aexecute_task(
                agent=agent,
                task={
                    "message": request,
                    "action": "quick_answer",
                    "skill_id": "general",
                    "parameters": {"quick_mode": True}
                },
                context={"user_id": user_id}
            )
            
            if execution_result.get("status") == "success":
                result = execution_result.get("result", "")
                final_response = f"{result}"
            else:
                # 如果 Agent 执行失败，使用预设回复
                final_response = self._get_fallback_response(request)
            
            # 计算时间
            processing_time = time.time() - start_time
            
            logger.info(f"✓ 快速回复完成 | plan_id: {plan.id}, 耗时：{processing_time:.3f}秒")
            
            return {
                "status": "success",
                "plan_id": plan.id,
                "results": [{
                    "task_id": "quick",
                    "name": "快速回复",
                    "status": "completed",
                    "result": final_response
                }],
                "final_response": final_response,
                "total_time": processing_time,
                "is_quick": True
            }
        
        except Exception as e:
            logger.error(f"快速回复异常 | plan_id: {plan.id}, error: {str(e)}", exc_info=True)
            return {
                "status": "error",
                "error": str(e)
            }
    
    async def _get_general_agent(self, user_id: str):
        """获取通用 Agent"""
        agent_id = "agent_general"
        
        if agent_id in orchestrator.agents:
            return orchestrator.agents[agent_id]
        
        # 创建通用 Agent
        from app.core.architect import architect
        
        agent = architect.create_agent(
            agent_id=agent_id,
            name="General Assistant",
            description="Handles general queries and quick responses",
            skills=[],
            config={},
            tools=[]
        )
        
        orchestrator.register_agent(agent_id, agent)
        return agent
    
    def _get_fallback_response(self, request: str) -> str:
        """获取预设的 fallback 回复"""
        request_lower = request.lower()
        
        # 问候语
        if any(kw in request_lower for kw in ["你好", "hello", "hi"]):
            return "您好！我是 Hiclaw 智能助手，有什么可以帮助您的吗？"
        
        # 感谢语
        if any(kw in request_lower for kw in ["谢谢", "thank"]):
            return "不客气！如果还有其他问题，随时问我。"
        
        # 再见
        if any(kw in request_lower for kw in ["再见", "bye"]):
            return "再见！祝您有美好的一天！"
        
        # 默认回复
        return "收到您的问题，我正在思考..."


# 创建全局协调员实例
coordinator = Coordinator()
