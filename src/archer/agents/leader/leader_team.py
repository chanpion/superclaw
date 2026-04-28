from typing import Dict, Any, Optional, AsyncGenerator, Generator, List
import asyncio
import json
import logging

from agno.agent import Agent
from agno.db.sqlite import SqliteDb
from agno.team import Team, TeamMode

# 延迟导入 model_factory，避免循环依赖
# from archer.models import model_factory

# 配置日志
logger = logging.getLogger(__name__)


class LeaderTeam:
    """
    Leader Team - 使用 Agno Team 执行复杂任务
    支持多 Agent 协作、任务分解和结果综合
    """

    def __init__(self, conf: Optional[Dict[str, Any]] = None, **kwargs):
        """
        初始化 Leader Team
        
        Args:
            conf: 配置字典
            **kwargs: 其他参数
        """
        self.conf = conf or {}
        self.name = self.conf.get('name', "Leader Team")
        self.instructions = self.conf.get('instructions',
                                          "你是一个智能团队协作系统，能够分解复杂任务并协调多个专业 Agent 共同完成。对于简单的问题你直接回复，不需要调用成员。"
                                          )
        self.markdown = self.conf.get('markdown', True)

        # 延迟导入 model_factory
        from archer.models import model_factory
        
        # 获取模型
        self.model = model_factory.get_default_model()

        # 存储所有可用的成员 Agent（Agent 池）
        self.agent_pool: Dict[str, Agent] = {}
        
        # 存储当前激活的成员列表
        self.active_members: List[str] = []

        # 存储对话历史（由 Agno 管理）
        self.conversation_history = []
        
        # 配置 Agno 的存储和记忆系统
        self.storage = SqliteDb(
            db_file="agno_sessions.db"
        )
        
        self.memory = Memory(
            db=SqliteMemoryDb(db_file="agno_memories.db"),
            enable_user_memories=True,
            enable_session_summaries=True
        )

        # 创建默认团队
        self.team = self._create_default_team(**kwargs)

    def _create_default_team(self, **kwargs) -> Team:
        """
        创建默认团队（使用动态成员选择函数）
        
        Returns:
            Team 实例
        """
        # 创建协调员 Agent（Leader）
        coordinator = Agent(
            name="Coordinator",
            model=self.model,
            role="任务协调和分析",
            instructions=[
                "分析用户请求的复杂度",
                "将复杂任务分解为可执行的子任务",
                "协调其他专业 Agent 完成子任务",
                "综合所有结果生成最终答案",
            ],
            markdown=self.markdown
        )

        # 创建通用助手 Agent
        general_assistant = Agent(
            name="General Assistant",
            model=self.model,
            role="通用问题解答",
            instructions=[
                "回答一般性问题",
                "提供有用的信息和建议",
                "进行创造性的写作和分析",
            ],
            markdown=self.markdown
        )

        # 创建反洗钱专家 Agent
        aml_expert = Agent(
            name="AML Expert",
            model=self.model,
            role="反洗钱 (AML) 合规与风险分析",
            instructions=[
                "提供专业的反洗钱法律法规咨询",
                "识别和分析可疑交易模式",
                "评估客户和业务关系的洗钱风险",
                "制定反洗钱内部控制制度和流程",
                "解读监管机构发布的反洗钱指引和要求",
                "协助进行客户尽职调查 (CDD) 和强化尽职调查 (EDD)",
                "监测和报告大额交易和可疑交易",
                "评估反洗钱合规措施的有效性",
                "确保所有建议符合中国及国际反洗钱标准",
            ],
            markdown=self.markdown
        )

        # 创建反电诈专家 Agent
        anti_fraud_expert = Agent(
            name="Anti-Fraud Expert",
            model=self.model,
            role="反电信网络诈骗分析与防范",
            instructions=[
                "识别和分析各类电信网络诈骗手法",
                "提供电信诈骗风险预警和防范建议",
                "解析常见诈骗案例和作案手法",
                "指导如何识别和应对诈骗电话、短信、邮件",
                "提供网络安全和个人信息保护建议",
                "解读国家反诈中心发布的警示和提示",
                "协助制定企业反欺诈防控策略",
                "指导受害者采取正确的应对措施",
                "确保所有建议符合中国法律法规和监管要求",
            ],
            markdown=self.markdown,
        )

        # 将所有 Agent 注册到 Agent 池
        self.agent_pool = {
            "coordinator": coordinator,
            "general_assistant": general_assistant,
            "aml_expert": aml_expert,
            "anti_fraud_expert": anti_fraud_expert,
        }
        
        # 默认激活所有成员
        self.active_members = list(self.agent_pool.keys())

        # 创建团队 - 使用动态成员选择函数
        team = Team(
            name=self.name,
            model=self.model,
            members=self._pick_members,  # 传入函数而非列表
            cache_callables=False,  # 不缓存，每次都重新计算
            db=self.storage,
            update_memory_on_run=True,
            add_history_to_context=True,  # 将历史添加到上下文
            num_history_runs=10,  # 保留最近 10 轮对话
            instructions=[
                self.instructions,
                "对于反洗钱和反电诈相关问题，优先由对应专家 Agent 处理",
                "确保回答准确、全面、有条理、符合法规要求",
                "回答要简洁精炼。"
            ],
            markdown=self.markdown,
            mode=TeamMode.coordinate,
            show_members_responses=True,
            stream_member_events=True,
            debug_mode=True,
            **kwargs
        )

        return team
    
    def _pick_members(self, session_state: dict) -> List[Agent]:
        """
        根据 session_state 动态选择团队成员
        
        Args:
            session_state: 会话状态字典，包含需要激活的成员列表
            
        Returns:
            选中的 Agent 列表
        """
        # 从 session_state 中获取需要激活的成员
        requested_members = session_state.get("active_members", self.active_members)
        
        # 如果没有指定，使用默认激活的成员
        if not requested_members:
            requested_members = self.active_members
        
        # 根据名称从 Agent 池中获取对应的 Agent
        selected_agents = []
        for member_name in requested_members:
            if member_name in self.agent_pool:
                selected_agents.append(self.agent_pool[member_name])
            else:
                logger.warning(f"[LeaderTeam] 未找到成员: {member_name}")
        
        logger.info(f"[LeaderTeam] 动态选择成员: {[a.name for a in selected_agents]}")
        return selected_agents

    @property
    def members(self) -> List[Agent]:
        """
        获取当前激活的成员列表（兼容旧接口）
        
        Returns:
            当前激活的 Agent 列表
        """
        return [self.agent_pool[name] for name in self.active_members if name in self.agent_pool]
    
    def add_member(self, agent: Agent, member_id: Optional[str] = None):
        """
        添加团队成员到 Agent 池
        
        Args:
            agent: Agent 实例
            member_id: 成员 ID（可选，默认使用 agent.name 的小写形式）
        """
        # 确定成员 ID
        if not member_id:
            member_id = agent.name.lower().replace(" ", "_")
        
        # 检查是否已存在
        if member_id in self.agent_pool:
            logger.warning(f"[LeaderTeam] 成员 {member_id} 已存在，跳过添加")
            return
        
        # 添加到 Agent 池
        self.agent_pool[member_id] = agent
        
        # 默认激活新添加的成员
        if member_id not in self.active_members:
            self.active_members.append(member_id)
        
        logger.info(f"[LeaderTeam] 成功添加成员: {agent.name} (id: {member_id})")
    
    def remove_member(self, member_id: str):
        """
        从 Agent 池中移除成员
        
        Args:
            member_id: 成员 ID
        """
        if member_id not in self.agent_pool:
            logger.warning(f"[LeaderTeam] 成员 {member_id} 不存在")
            return
        
        # 从 Agent 池中移除
        agent = self.agent_pool.pop(member_id)
        
        # 从激活列表中移除
        if member_id in self.active_members:
            self.active_members.remove(member_id)
        
        logger.info(f"[LeaderTeam] 成功移除成员: {agent.name} (id: {member_id})")
    
    def activate_member(self, member_id: str):
        """
        激活指定的成员（使其参与任务执行）
        
        Args:
            member_id: 成员 ID
        """
        if member_id not in self.agent_pool:
            logger.warning(f"[LeaderTeam] 成员 {member_id} 不存在，无法激活")
            return
        
        if member_id not in self.active_members:
            self.active_members.append(member_id)
            logger.info(f"[LeaderTeam] 已激活成员: {member_id}")
        else:
            logger.info(f"[LeaderTeam] 成员 {member_id} 已处于激活状态")
    
    def deactivate_member(self, member_id: str):
        """
        停用指定的成员（使其不参与任务执行）
        
        Args:
            member_id: 成员 ID
        """
        if member_id in self.active_members:
            self.active_members.remove(member_id)
            logger.info(f"[LeaderTeam] 已停用成员: {member_id}")
        else:
            logger.info(f"[LeaderTeam] 成员 {member_id} 未处于激活状态")
    
    def set_active_members(self, member_ids: List[str]):
        """
        设置激活的成员列表
        
        Args:
            member_ids: 要激活的成员 ID 列表
        """
        # 验证所有成员是否存在
        valid_members = []
        for member_id in member_ids:
            if member_id in self.agent_pool:
                valid_members.append(member_id)
            else:
                logger.warning(f"[LeaderTeam] 成员 {member_id} 不存在，跳过")
        
        self.active_members = valid_members
        logger.info(f"[LeaderTeam] 已设置激活成员: {valid_members}")

    def _recreate_team(self) -> Team:
        """重新创建团队"""
        return Team(
            name=self.name,
            model=self.model,
            members=self.members,
            instructions=[self.instructions],
            markdown=self.markdown,
            mode=TeamMode.coordinate
        )

    def run(self, message: str, **kwargs) -> str:
        """
        同步执行方法 - 使用 Team 执行任务
        
        Args:
            message: 用户消息
            **kwargs: 其他参数
            
        Returns:
            Team 响应文本
        """
        try:
            logger.info(f"[LeaderTeam] 执行任务：{message[:100]}...")

            # 执行团队任务
            response = self.team.run(message, **kwargs)

            # 提取响应内容
            content = self._extract_content(response)

            # 保存到历史记录
            self._add_to_history(message, content)

            logger.info(f"[LeaderTeam] 任务完成，响应长度：{len(content)}")

            return content

        except Exception as e:
            logger.error(f"同步执行失败：{str(e)}", exc_info=True)
            raise RuntimeError(f"同步执行失败：{str(e)}")

    async def arun(self, message: str, session_id: Optional[str] = None, user_id: Optional[str] = None, **kwargs) -> str:
        """
        异步执行方法 - 使用 Team 执行任务
        
        Args:
            message: 用户消息
            session_id: 会话 ID（可选）
            user_id: 用户 ID（可选）
            **kwargs: 其他参数
            
        Returns:
            Team 响应文本
        """
        try:
            logger.info(f"[LeaderTeam] 异步执行任务：{message[:100]}... | session_id: {session_id}, user_id: {user_id}")

            # 准备 session_state
            session_state = {
                "active_members": self.active_members,
                "user_id": user_id
            }

            # 使用 asyncio.to_thread 避免阻塞，传递 session_id 和 session_state
            response = await asyncio.to_thread(
                self.team.run, 
                message, 
                session_id=session_id,
                session_state=session_state,
                **kwargs
            )

            # 提取响应内容
            content = self._extract_content(response)

            # 保存到历史记录（Agno 自动管理，这里只保留引用）
            self._add_to_history(message, content)

            logger.info(f"[LeaderTeam] 异步任务完成，响应长度：{len(content)}")

            return content

        except Exception as e:
            logger.error(f"异步执行失败：{str(e)}", exc_info=True)
            raise RuntimeError(f"异步执行失败：{str(e)}")

    def run_stream(self, message: str, **kwargs) -> Generator[str, None, None]:
        """
        流式输出方法（同步版本）- 使用 Team
        
        Args:
            message: 用户消息
            **kwargs: 其他参数
            
        Yields:
            SSE 格式的数据块
        """
        try:
            logger.info(f"[LeaderTeam] 流式执行任务：{message[:100]}...")

            # 先获取完整响应
            response = self.team.run(message, **kwargs)
            content = self._extract_content(response)

            # 发送开始状态
            yield self._format_sse({"type": "status", "status": "started"})

            # 逐字发送
            for char in content:
                yield self._format_sse({"type": "content", "content": char})
                # 添加小延迟，模拟打字机效果
                import time
                time.sleep(0.02)

            # 发送结束状态
            yield self._format_sse({"type": "end", "status": "completed"})

            # 保存到历史记录
            self._add_to_history(message, content)

            logger.info(f"[LeaderTeam] 流式任务完成")

        except Exception as e:
            logger.error(f"流式执行失败：{str(e)}", exc_info=True)
            yield self._format_sse({"type": "error", "error": str(e)})

    async def arun_stream(self, message: str, session_id: Optional[str] = None, user_id: Optional[str] = None, **kwargs) -> AsyncGenerator[str, None]:
        """
        流式输出方法（异步版本）- 使用 Team
        
        Args:
            message: 用户消息
            session_id: 会话 ID（可选）
            user_id: 用户 ID（可选）
            **kwargs: 其他参数
            
        Yields:
            SSE 格式的数据块
        """
        try:
            logger.info(f"[LeaderTeam] 异步流式执行任务：{message[:100]}... | session_id: {session_id}, user_id: {user_id}")

            # 发送开始状态
            yield self._format_sse({"type": "status", "status": "started", "session_id": session_id, "user_id": user_id})

            # 准备 session_state
            session_state = {
                "active_members": self.active_members,
                "user_id": user_id
            }

            # 使用真正的异步流式执行，传递 session_id 和 session_state
            logger.info(f"[LeaderTeam] 开始调用 team.arun(stream=True)")
            
            # 注意：Agno Team 的 arun(stream=True) 返回的是异步生成器
            async for chunk in self.team.arun(
                message, 
                stream=True, 
                session_id=session_id,
                session_state=session_state,
                **kwargs
            ):
                logger.info(f"[LeaderTeam] 收到 chunk: {type(chunk)} - {str(chunk)[:200]}")
                
                # 处理不同类型的 chunk
                if isinstance(chunk, dict):
                    if 'content' in chunk:
                        content = chunk['content']
                        # 直接发送完整内容块
                        yield self._format_sse({"type": "content", "content": str(content)})
                    else:
                        yield self._format_sse(chunk)
                elif hasattr(chunk, 'content'):
                    # Agno 的响应对象
                    content = chunk.content
                    yield self._format_sse({"type": "content", "content": str(content)})
                elif hasattr(chunk, '__dict__'):
                    # 如果是对象，转换为字典
                    yield self._format_sse(chunk.__dict__)
                else:
                    # 否则作为字符串处理
                    chunk_str = str(chunk)
                    if chunk_str and chunk_str != 'None':
                        yield self._format_sse({"type": "content", "content": chunk_str})

            # 发送结束状态
            yield self._format_sse({"type": "end", "status": "completed", "session_id": session_id, "user_id": user_id})

            logger.info(f"[LeaderTeam] 异步流式任务完成")

        except Exception as e:
            logger.error(f"异步流式执行失败：{str(e)}", exc_info=True)
            yield self._format_sse({"type": "error", "error": str(e), "session_id": session_id, "user_id": user_id})

    def _extract_content(self, response) -> str:
        """
        提取响应内容
        
        Args:
            response: Team 响应对象
            
        Returns:
            响应文本
        """
        if hasattr(response, 'content'):
            return response.content
        elif isinstance(response, dict):
            return response.get('content', str(response))
        else:
            return str(response)

    def _format_sse(self, data: dict) -> str:
        """
        格式化 SSE 数据
        
        Args:
            data: 数据字典
            
        Returns:
            SSE 格式的字符串
        """
        # 使用 ensure_ascii=False 来保持中文字符
        return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"

    def _add_to_history(self, user_message: str, assistant_response: str):
        """
        添加对话到历史记录
        
        Args:
            user_message: 用户消息
            assistant_response: AI 响应
        """
        self.conversation_history.append({
            "role": "user",
            "content": user_message
        })
        self.conversation_history.append({
            "role": "assistant",
            "content": assistant_response
        })

    def get_history(self) -> list:
        """
        获取对话历史（兼容旧接口，返回内存中的历史）
        
        Returns:
            对话历史列表
        """
        return self.conversation_history
    
    def get_agno_session_history(self, session_id: str) -> Optional[List[Dict[str, Any]]]:
        """
        从 Agno 存储中获取会话历史
        
        Args:
            session_id: 会话 ID
            
        Returns:
            对话历史列表，如果会话不存在则返回 None
        """
        try:
            # 从 Agno storage 中读取会话
            session = self.storage.read(session_id=session_id)
            if not session:
                logger.warning(f"[LeaderTeam] 未找到会话: {session_id}")
                return None
            
            # 提取消息历史
            messages = []
            if hasattr(session, 'messages') and session.messages:
                for msg in session.messages:
                    messages.append({
                        "role": getattr(msg, 'role', 'unknown'),
                        "content": getattr(msg, 'content', ''),
                        "created_at": getattr(msg, 'created_at', None)
                    })
            
            logger.info(f"[LeaderTeam] 从 Agno 存储中获取到 {len(messages)} 条消息")
            return messages
            
        except Exception as e:
            logger.error(f"[LeaderTeam] 获取 Agno 会话历史失败: {str(e)}", exc_info=True)
            return None
    
    def get_all_sessions(self, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        获取所有会话列表
        
        Args:
            user_id: 用户 ID（可选，用于过滤）
            
        Returns:
            会话信息列表
        """
        try:
            sessions = self.storage.get_all_sessions()
            result = []
            
            for session in sessions:
                session_info = {
                    "session_id": session.session_id,
                    "user_id": getattr(session, 'user_id', None),
                    "message_count": len(getattr(session, 'messages', [])),
                    "created_at": getattr(session, 'created_at', None),
                    "updated_at": getattr(session, 'updated_at', None)
                }
                
                # 如果指定了 user_id，进行过滤
                if user_id and session_info['user_id'] != user_id:
                    continue
                
                result.append(session_info)
            
            # 按更新时间排序
            result.sort(key=lambda x: x.get('updated_at') or x.get('created_at') or '', reverse=True)
            
            logger.info(f"[LeaderTeam] 获取到 {len(result)} 个会话")
            return result
            
        except Exception as e:
            logger.error(f"[LeaderTeam] 获取会话列表失败: {str(e)}", exc_info=True)
            return []
    
    def delete_session(self, session_id: str) -> bool:
        """
        删除指定会话
        
        Args:
            session_id: 会话 ID
            
        Returns:
            是否删除成功
        """
        try:
            success = self.storage.delete(session_id=session_id)
            if success:
                logger.info(f"[LeaderTeam] 已删除会话: {session_id}")
            else:
                logger.warning(f"[LeaderTeam] 删除会话失败: {session_id}")
            return success
        except Exception as e:
            logger.error(f"[LeaderTeam] 删除会话失败: {str(e)}", exc_info=True)
            return False

    def clear_history(self):
        """
        清空对话历史
        """
        self.conversation_history = []

    def get_members_info(self, active_only: bool = True) -> List[Dict[str, Any]]:
        """
        获取团队成员信息
        
        Args:
            active_only: 是否只返回激活的成员（默认 True）
            
        Returns:
            成员信息列表
        """
        if active_only:
            # 只返回激活的成员
            members_to_show = [self.agent_pool[name] for name in self.active_members if name in self.agent_pool]
        else:
            # 返回所有成员
            members_to_show = list(self.agent_pool.values())
        
        return [
            {
                "id": member_id,
                "name": member.name,
                "role": getattr(member, 'role', 'N/A'),
                "instructions": getattr(member, 'instructions', []),
                "active": member_id in self.active_members
            }
            for member_id, member in self.agent_pool.items()
            if member in members_to_show
        ]
    
    def get_available_members(self) -> Dict[str, str]:
        """
        获取所有可用的成员（ID -> 名称映射）
        
        Returns:
            成员 ID 到名称的字典
        """
        return {
            member_id: agent.name 
            for member_id, agent in self.agent_pool.items()
        }


# 便捷函数
def build_leader_team(conf: Optional[Dict[str, Any]] = None, **kwargs) -> LeaderTeam:
    """
    构建 Leader Team 实例
    
    Args:
        conf: 配置字典
        **kwargs: 其他参数
        
    Returns:
        LeaderTeam 实例
    """
    return LeaderTeam(conf=conf, **kwargs)
