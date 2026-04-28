from typing import Dict, Any, List, Optional
from app.core.orchestrator import orchestrator
from app.core.coordinator import coordinator
from app.execution.engine import execution_engine
from app.models import model_factory
from app.skills.audit_logs import audit_logger
from app.tools.executor import tool_executor
from app.planning import Planner
import time
import re
import logging
import asyncio
from pathlib import Path

# 配置日志
logger = logging.getLogger(__name__)

# 确保 logs 目录存在
log_dir = Path(__file__).parent.parent / "logs"
log_dir.mkdir(exist_ok=True)

# 配置文件处理器
file_handler = logging.FileHandler(log_dir / "app.log", encoding='utf-8')
file_handler.setLevel(logging.DEBUG)

# 创建格式化器
formatter = logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
file_handler.setFormatter(formatter)

# 添加处理器到 logger
logger.addHandler(file_handler)
logger.setLevel(logging.DEBUG)


class ChatProcessor:
    """对话处理器，用于处理用户的自然语言输入并触发智能体执行任务"""

    def __init__(self):
        """初始化对话处理器"""
        self.tool_executor = tool_executor
        self.planner = Planner()  # 添加规划器

    def process_message(self, message: str, user_id: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """处理用户消息（同步版本，为了兼容性保留）
            
        Args:
            message: 用户输入的自然语言消息
            user_id: 用户 ID
            context: 对话上下文
                
        Returns:
            处理结果，包含智能体执行结果
        """
        # 使用异步方式执行
        return asyncio.run(self.aprocess_message(message, user_id, context))

    async def process_message_async(self, message: str, user_id: str, context: Optional[Dict[str, Any]] = None) -> Dict[
        str, Any]:
        """处理用户消息（异步版本，供 FastAPI 使用）
            
        Args:
            message: 用户输入的自然语言消息
            user_id: 用户 ID
            context: 对话上下文
                
        Returns:
            处理结果，包含智能体执行结果
        """
        start_time = time.time()
        logger.info(f"=" * 60)
        logger.info(f"开始处理用户消息 | user_id: {user_id}")
        logger.info(f"消息内容：{message}")
        logger.info(f"上下文：{context}")

        try:
            # 记录对话开始
            logger.info(f"[步骤 1] 记录对话开始...")
            audit_logger.log_chat_message(
                user_id=user_id,
                message=message,
                direction="incoming"
            )
            logger.info(f"✓ 对话记录完成")

            # 【新增】创建执行计划
            logger.info(f"[步骤 2] 创建执行计划...")
            plan = self.planner.create_plan(message, context or {})
            logger.info(f"✓ 计划创建完成 | plan_id: {plan.id}, 子任务数：{len(plan.subtasks)}")
            for i, subtask in enumerate(plan.subtasks, 1):
                logger.info(f"  - 子任务{i}: {subtask.name} (Agent: {subtask.agent_type})")

            # 【新增】使用 Coordinator 执行计划
            logger.info(f"[步骤 3] 协调执行计划...")
            execution_result = await coordinator.execute_plan(plan, user_id)
            logger.info(f"✓ 计划执行完成 | status: {execution_result.get('status')}")
            
            # 生成回复
            logger.info(f"[步骤 4] 生成回复...")
            if execution_result.get("status") == "success":
                response = execution_result.get("final_response", "Task completed")
            else:
                response = f"任务执行失败：{execution_result.get('error', 'Unknown error')}"
            logger.info(f"✓ 回复生成完成 | response_length: {len(response)}")

            # 计算处理时间
            processing_time = time.time() - start_time
            logger.info(f"✓ 总处理时间：{processing_time:.3f}秒")

            # 记录对话结束
            logger.info(f"[步骤 7] 记录对话结束...")
            audit_logger.log_chat_message(
                user_id=user_id,
                message=response,
                direction="outgoing"
            )
            logger.info(f"✓ 对话记录完成")

            logger.info(f"=" * 60)
            logger.info(f"用户消息处理成功 | user_id: {user_id}")

            return {
                "status": "success",
                "response": response,
                "execution_result": execution_result,
                "processing_time": processing_time
            }

        except Exception as e:
            # 记录错误
            logger.error(f"✗ 处理用户消息时发生错误 | user_id: {user_id}, error: {str(e)}", exc_info=True)
            audit_logger.log_error(
                error_type="chat_processing_error",
                message=str(e),
                context={"user_id": user_id, "message": message}
            )

            return {
                "status": "error",
                "error": str(e)
            }

    def _analyze_message(self, message: str) -> Dict[str, Any]:
        """分析用户消息，提取意图和参数"""
        logger.debug(f"开始分析消息：{message[:100]}...")

        analysis = {
            "intent": "general_query",
            "parameters": {},
            "confidence": 0.8
        }

        # 简单的意图识别
        message_lower = message.lower()

        if "hr" in message_lower or "human resource" in message_lower or "招聘" in message_lower:
            analysis["intent"] = "hr_query"
            logger.debug(f"识别为 HR 相关查询")
        elif "it" in message_lower or "技术" in message_lower or "系统" in message_lower:
            analysis["intent"] = "it_query"
            logger.debug(f"识别为 IT 相关查询")
        elif "ai" in message_lower or "人工智能" in message_lower or "机器学习" in message_lower:
            analysis["intent"] = "ai_query"
            logger.debug(f"识别为 AI 相关查询")
        elif "workflow" in message_lower or "工作流" in message_lower:
            analysis["intent"] = "workflow_query"
            logger.debug(f"识别为工作流相关查询")
        else:
            logger.debug(f"识别为通用查询")

        # 提取参数
        # 这里可以使用更复杂的 NLP 技术，如命名实体识别
        logger.debug(f"分析完成 | intent: {analysis['intent']}, confidence: {analysis['confidence']}")

        return analysis

    def _select_or_create_agent(self, analysis: Dict[str, Any], message: str = "") -> Any:
        """基于分析结果选择或创建智能体（同步版本）"""
        # 使用异步方式执行
        return asyncio.run(self._aselect_or_create_agent(analysis, message))

    async def _aselect_or_create_agent(self, analysis: Dict[str, Any], message: str = "") -> Any:
        """基于分析结果选择或创建智能体（异步版本）"""
        intent = analysis.get("intent", "general_query")
        logger.debug(f"根据意图 {intent} 选择/创建智能体...")

        # 根据意图选择智能体
        agent_id = f"agent_{intent}"

        # 检查智能体是否存在
        from app.core.orchestrator import orchestrator
        if agent_id in orchestrator.agents:
            logger.info(f"✓ 找到已存在的智能体 | agent_id: {agent_id}")
            return orchestrator.agents[agent_id]

        # 创建新智能体 - 使用自动装配
        logger.info(f"➕ 创建新智能体 | agent_id: {agent_id}")
        from app.core.architect import architect
        from src.archer.skills.skill_registry import global_skill_registry
        from app.tools.registry import tool_registry

        # 注册所有可用技能到架构师
        logger.debug(f"正在注册 {len(global_skill_registry.skills)} 个技能到架构师...")
        for skill_id, skill in global_skill_registry.skills.items():
            if skill_id not in architect.skills_registry:
                architect.register_skill(skill_id, skill)
                logger.debug(f"  - 注册技能：{skill_id}")

        # 注册所有可用工具到架构师
        logger.debug(f"正在注册 {len(tool_registry.tool_functions)} 个工具到架构师...")
        for tool_id, tool_func in tool_registry.tool_functions.items():
            if tool_id not in architect.tools_registry:
                metadata = tool_registry.tools.get(tool_id, {})
                architect.register_tool(tool_id, tool_func, metadata)
                logger.debug(f"  - 注册工具：{tool_id}")

        # 使用架构师的自动分析功能规划智能体
        task_requirements = {
            "description": message or f"Handle {intent} queries",
            "type": intent.replace("_query", ""),
            "complexity": "medium"
        }
        logger.debug(f"任务需求：{task_requirements}")

        plan = architect.plan_agent_creation(task_requirements)
        logger.info(
            f"✓ 智能体规划完成 | selected_skills: {plan['selected_skills']}, selected_tools: {plan['selected_tools']}")

        # 创建智能体，自动装配 skills 和 tools
        agent = architect.create_agent(
            agent_id=agent_id,
            name=f"{intent.capitalize()} Agent",
            description=f"Handles {intent} queries. Auto-equipped with skills: {plan['selected_skills']} and tools: {plan['selected_tools']}",
            skills=plan["selected_skills"],
            config=plan["agent_config"],
            tools=plan["selected_tools"],
            model=model_factory.get_default_model()
        )
        logger.info(f"✓ 智能体创建成功 | name: {agent.name}")

        # 保存规划信息到 agent
        agent._creation_plan = plan

        orchestrator.register_agent(agent_id, agent)
        logger.info(f"✓ 智能体已注册到编排服务")

        return agent

    def _get_skills_for_intent(self, intent: str) -> List[str]:
        """根据意图获取技能列表"""
        skills_map = {
            "hr_query": ["hr"],
            "it_query": ["it"],
            "ai_query": ["ai"],
            "workflow_query": ["ai"],
            "general_query": ["ai"]
        }

        return skills_map.get(intent, ["ai"])

    def _plan_task(self, analysis: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """规划任务"""
        intent = analysis.get("intent", "general_query")
        parameters = analysis.get("parameters", {})
        logger.debug(f"为意图 {intent} 规划任务...")

        task = {
            "skill_id": self._get_skill_id_for_intent(intent),
            "action": "execute",
            "parameters": parameters,
            "context": context
        }

        logger.debug(f"任务规划完成 | skill_id: {task['skill_id']}, action: {task['action']}")
        return task

    def _get_skill_id_for_intent(self, intent: str) -> str:
        """根据意图获取技能ID"""
        skill_map = {
            "hr_query": "hr",
            "it_query": "it",
            "ai_query": "ai",
            "workflow_query": "ai",
            "general_query": "ai"
        }

        return skill_map.get(intent, "ai")

    def _generate_response(self, execution_result: Dict[str, Any], analysis: Dict[str, Any]) -> str:
        """生成回复（保留以兼容旧代码）"""
        logger.debug(f"根据执行结果生成回复...")
            
        if execution_result.get("status") == "success":
            result = execution_result.get("result", {})
            # 处理 result 可能是字符串或字典的情况
            if isinstance(result, dict):
                response = str(result.get("output", "Task executed successfully"))
                logger.debug(f"从字典结果中提取回复 | output_length: {len(response)}")
            elif isinstance(result, str):
                response = result
                logger.debug(f"直接使用字符串结果作为回复 | response_length: {len(response)}")
            else:
                response = str(result)
                logger.debug(f"将结果转换为字符串 | response_length: {len(response)}")
        else:
            error = execution_result.get("error", "Unknown error")
            response = f"I'm sorry, I encountered an error: {error}"
            logger.warning(f"执行失败，生成错误回复 | error: {error}")
            
        return response


# 创建全局对话处理器实例
chat_processor = ChatProcessor()
