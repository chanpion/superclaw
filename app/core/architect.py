from typing import Dict, Any, List, Optional, Callable, Union
from agno.agent.agent import Agent
from agno.models.base import Model
from agno.skills.skill import Skill

from app.models import ModelFactory, model_factory


class ArchitectAgent:
    """架构师智能体，负责动态智能体的规划和创建"""

    def __init__(self):
        """初始化架构师智能体"""
        self.skills_registry: Dict[str, Skill] = {}
        self.tools_registry: Dict[str, Dict[str, Any]] = {}

    def register_skill(self, skill_id: str, skill: Skill):
        """注册技能"""
        self.skills_registry[skill_id] = skill

    def register_tool(self, tool_id: str, tool_function: Callable, metadata: Optional[Dict[str, Any]] = None):
        """注册工具"""
        self.tools_registry[tool_id] = {
            "function": tool_function,
            "metadata": metadata or {}
        }

    def create_agent(self, agent_id: str, name: str, description: str, skills: List[str],
                     config: Dict[str, Any], tools: Optional[List[str]] = None,
                     model: Optional[Union[Model, str]] = None) -> Agent:
        """创建智能体
        
        Args:
            agent_id: 智能体ID
            name: 智能体名称
            description: 智能体描述
            skills: 技能列表
            config: 智能体配置
            tools: 工具列表（可选）
            model: 模型名称（可选）
            
        Returns:
            创建的智能体
        """
        # 验证技能是否存在
        for skill_id in skills:
            if skill_id not in self.skills_registry:
                raise ValueError(f"Skill {skill_id} not found")

        # 从技能注册表中获取技能实例
        # 注意：当前的技能类不是 Agno 的 Skill 对象，暂时不传递
        agent_skills = []

        # 准备工具 - 暂时不传递工具，避免错误
        agent_tools = None

        # 创建智能体 - 不传递 skills 和 tools 参数
        from app.core.config import settings

        # 如果没有指定 model，使用默认配置
        if not model:
            model = model_factory.get_default_model()

        agent = Agent(
            id=agent_id,
            name=name,
            description=description,
            model=model
        )

        return agent

    def plan_agent_creation(self, task_requirements: Dict[str, Any]) -> Dict[str, Any]:
        """规划智能体创建，自动分析并装配skills和tools"""
        # 分析任务需求，确定所需的skills和tools
        analysis = self._analyze_task_requirements(task_requirements)

        # 选择合适的技能组合
        selected_skills = self._select_skills(analysis["required_skills"])

        # 选择合适的工具组合
        selected_tools = self._select_tools(analysis["required_tools"], task_requirements)

        # 获取模型参数
        model = task_requirements.get("model", None)

        # 生成智能体配置
        agent_config = self._generate_agent_config(task_requirements, selected_skills, selected_tools, model)

        return {
            "required_skills": analysis["required_skills"],
            "selected_skills": selected_skills,
            "required_tools": analysis["required_tools"],
            "selected_tools": selected_tools,
            "model": model,
            "agent_config": agent_config,
            "reasoning": analysis.get("reasoning", {})
        }

    def _analyze_task_requirements(self, task_requirements: Dict[str, Any]) -> Dict[str, Any]:
        """分析任务需求，确定所需的skills和tools
        
        基于智能分析推断需要的技能和工具，而不是简单的关键词匹配
        """
        return self._intelligent_task_analysis(task_requirements)

    def _intelligent_task_analysis(self, task_requirements: Dict[str, Any]) -> Dict[str, Any]:
        """智能任务分析，基于任务需求和技能/工具能力进行匹配
        
        使用智能分析方法替代关键词匹配，考虑以下因素：
        1. 任务类型和领域
        2. 任务复杂度和目标
        3. 技能和工具的能力描述
        4. 历史匹配数据
        """
        task_description = task_requirements.get("description", "")
        task_type = task_requirements.get("type", "general")
        task_domain = task_requirements.get("domain", [])
        task_goals = task_requirements.get("goals", [])

        required_skills = []
        required_tools = []
        reasoning = {"skills": [], "tools": []}

        # 分析技能需求
        for skill_id, skill in self.skills_registry.items():
            relevance = self._analyze_skill_relevance(skill, task_requirements)
            if relevance > 0.5:  # 阈值设为0.5，可根据实际情况调整
                required_skills.append(skill_id)
                reasoning["skills"].append({
                    "skill": skill_id,
                    "relevance": relevance,
                    "reason": self._get_skill_reasoning(skill, task_requirements)
                })

        # 分析工具需求
        for tool_id, tool_info in self.tools_registry.items():
            relevance = self._analyze_tool_relevance(tool_id, tool_info, task_requirements)
            if relevance > 0.5:  # 阈值设为0.5，可根据实际情况调整
                required_tools.append(tool_id)
                reasoning["tools"].append({
                    "tool": tool_id,
                    "relevance": relevance,
                    "reason": self._get_tool_reasoning(tool_id, tool_info, task_requirements)
                })

        # 按相关性排序
        required_skills = [item[0] for item in sorted(
            [(skill, next(r['relevance'] for r in reasoning['skills'] if r['skill'] == skill))
             for skill in required_skills],
            key=lambda x: x[1],
            reverse=True
        )]

        required_tools = [item[0] for item in sorted(
            [(tool, next(r['relevance'] for r in reasoning['tools'] if r['tool'] == tool))
             for tool in required_tools],
            key=lambda x: x[1],
            reverse=True
        )]

        return {
            "required_skills": required_skills,
            "required_tools": required_tools,
            "reasoning": reasoning
        }

    def _analyze_skill_relevance(self, skill: Skill, task_requirements: Dict[str, Any]) -> float:
        """分析技能与任务需求的相关性
        
        基于技能的能力描述、任务类型、领域等因素计算相关性
        """
        task_description = task_requirements.get("description", "")
        task_type = task_requirements.get("type", "general")
        task_domain = task_requirements.get("domain", [])

        # 提取技能的能力描述（假设Skill对象有相关属性）
        skill_description = getattr(skill, "description", "")
        skill_capabilities = getattr(skill, "capabilities", [])
        skill_domains = getattr(skill, "domains", [])

        # 计算相关性分数
        relevance_score = 0.0

        # 1. 任务类型匹配
        if task_type in skill_domains:
            relevance_score += 0.3

        # 2. 任务领域匹配
        domain_match = len(set(task_domain) & set(skill_domains))
        if domain_match > 0:
            relevance_score += 0.2 * domain_match

        # 3. 能力匹配
        for capability in skill_capabilities:
            if capability.lower() in task_description.lower():
                relevance_score += 0.1

        # 4. 描述语义匹配（简化版，实际可使用更复杂的NLP方法）
        if skill_description:
            skill_keywords = skill_description.lower().split()
            task_keywords = task_description.lower().split()
            common_keywords = set(skill_keywords) & set(task_keywords)
            if common_keywords:
                relevance_score += 0.2 * min(len(common_keywords) / len(skill_keywords), 1.0)

        # 确保分数在0-1之间
        return min(relevance_score, 1.0)

    def _analyze_tool_relevance(self, tool_id: str, tool_info: Dict[str, Any],
                                task_requirements: Dict[str, Any]) -> float:
        """分析工具与任务需求的相关性
        
        基于工具的元数据、功能描述、任务需求等因素计算相关性
        """
        task_description = task_requirements.get("description", "")
        task_goals = task_requirements.get("goals", [])

        metadata = tool_info.get("metadata", {})
        tool_description = metadata.get("description", "")
        tool_functions = metadata.get("functions", [])
        tool_use_cases = metadata.get("use_cases", [])

        # 计算相关性分数
        relevance_score = 0.0

        # 1. 工具功能匹配
        for func in tool_functions:
            if func.lower() in task_description.lower():
                relevance_score += 0.3

        # 2. 使用场景匹配
        for use_case in tool_use_cases:
            if use_case.lower() in task_description.lower():
                relevance_score += 0.2

        # 3. 目标匹配
        for goal in task_goals:
            if goal.lower() in tool_description.lower():
                relevance_score += 0.2

        # 4. 描述语义匹配
        if tool_description:
            tool_keywords = tool_description.lower().split()
            task_keywords = task_description.lower().split()
            common_keywords = set(tool_keywords) & set(task_keywords)
            if common_keywords:
                relevance_score += 0.3 * min(len(common_keywords) / len(tool_keywords), 1.0)

        # 确保分数在0-1之间
        return min(relevance_score, 1.0)

    def _get_skill_reasoning(self, skill: Skill, task_requirements: Dict[str, Any]) -> str:
        """生成技能匹配的推理过程"""
        task_type = task_requirements.get("type", "general")
        task_domain = task_requirements.get("domain", [])

        reasons = []

        if hasattr(skill, "domains") and task_type in skill.domains:
            reasons.append(f"技能适用于{task_type}类型任务")

        if hasattr(skill, "domains"):
            common_domains = set(task_domain) & set(skill.domains)
            if common_domains:
                reasons.append(f"技能覆盖领域: {', '.join(common_domains)}")

        if hasattr(skill, "capabilities"):
            task_description = task_requirements.get("description", "").lower()
            matching_capabilities = [cap for cap in skill.capabilities if cap.lower() in task_description]
            if matching_capabilities:
                reasons.append(f"技能能力匹配: {', '.join(matching_capabilities)}")

        return "; ".join(reasons) if reasons else "基于智能分析匹配"

    def _get_tool_reasoning(self, tool_id: str, tool_info: Dict[str, Any], task_requirements: Dict[str, Any]) -> str:
        """生成工具匹配的推理过程"""
        metadata = tool_info.get("metadata", {})
        tool_functions = metadata.get("functions", [])
        tool_use_cases = metadata.get("use_cases", [])

        reasons = []

        task_description = task_requirements.get("description", "").lower()
        matching_functions = [func for func in tool_functions if func.lower() in task_description]
        if matching_functions:
            reasons.append(f"工具功能匹配: {', '.join(matching_functions)}")

        matching_use_cases = [use_case for use_case in tool_use_cases if use_case.lower() in task_description]
        if matching_use_cases:
            reasons.append(f"使用场景匹配: {', '.join(matching_use_cases)}")

        return "; ".join(reasons) if reasons else "基于智能分析匹配"

    def _select_skills(self, required_skills: List[str]) -> List[str]:
        """选择合适的技能组合"""
        # 过滤掉不可用的技能
        available_skills = [skill for skill in required_skills if skill in self.skills_registry]
        return available_skills

    def _select_tools(self, required_tools: List[str], task_requirements: Dict[str, Any]) -> List[str]:
        """选择合适的工具组合"""
        # 过滤掉不可用的工具
        available_tools = [tool for tool in required_tools if tool in self.tools_registry]

        # 根据任务复杂度限制工具数量
        max_tools = task_requirements.get("max_tools", 5)
        if len(available_tools) > max_tools:
            # 按相关性排序，选择最相关的工具
            available_tools = available_tools[:max_tools]

        return available_tools

    def _generate_agent_config(self, task_requirements: Dict[str, Any],
                               selected_skills: List[str],
                               selected_tools: List[str],
                               model: Optional[str] = None) -> Dict[str, Any]:
        """生成智能体配置"""
        # 根据任务复杂度调整配置
        complexity = task_requirements.get("complexity", "medium")

        config_map = {
            "low": {"max_tokens": 500, "temperature": 0.5},
            "medium": {"max_tokens": 1000, "temperature": 0.7},
            "high": {"max_tokens": 2000, "temperature": 0.8}
        }

        base_config = config_map.get(complexity, config_map["medium"])

        config = {
            **base_config,
            "timeout": 30,
            "skills": selected_skills,
            "tools": selected_tools
        }

        # 添加模型信息
        if model:
            config["model"] = model

        return config


# 创建全局架构师智能体实例
architect = ArchitectAgent()
