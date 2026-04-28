"""
规划器 - 分析用户需求并拆解为可执行的子任务
"""
from typing import Dict, Any, List, Optional
import logging
import re

from .models import Plan, SubTask, TaskStatus

logger = logging.getLogger(__name__)


class Planner:
    """任务规划器"""
    
    def __init__(self):
        """初始化规划器"""
        # 定义 Agent 类型映射
        self.agent_type_map = {
            "research": "researcher",
            "search": "researcher",
            "analyze": "analyst",
            "code": "engineer",
            "program": "engineer",
            "debug": "engineer",
            "write": "writer",
            "report": "writer",
            "document": "writer",
            "create": "creator",
            "design": "creator",
        }
        
        # 定义任务复杂度评估规则
        self.complexity_keywords = {
            "high": ["调研", "研究", "分析", "报告", "系统", "架构", "复杂", "完整"],
            "medium": ["编写", "创建", "实现", "功能", "模块"],
            "low": ["查询", "获取", "简单", "快速", "一句话"]
        }
        
        # 定义简单问题模式（直接回复，不创建计划）
        self.simple_patterns = [
            r"^你好$",
            r"^您好$",
            r"^hello$",
            r"^hi$",
            r"^谢谢$",
            r"^thank you$",
            r"^再见$",
            r"^bye$",
            r"^你是谁$",
            r"^你能做什么$",
            r"^介绍一下.*自己$",
            r"^今天.*日期$",
            r"^现在.*时间$",
            r"^天气.*怎么样$",
        ]
    
    def create_plan(self, request: str, context: Optional[Dict[str, Any]] = None) -> Plan:
        """
        根据用户请求创建执行计划
        
        Args:
            request: 用户原始请求
            context: 上下文信息
            
        Returns:
            Plan: 任务计划（如果是简单问题，返回快速回复计划）
        """
        logger.info(f"开始分析请求：{request[:100]}...")
        
        # 【新增】检查是否是简单问题
        if self._is_simple_query(request):
            logger.info(f"识别为简单问题，使用快速回复")
            return self._create_quick_response_plan(request, context or {})
        
        # 1. 分析请求，确定任务类型和复杂度
        analysis = self._analyze_request(request)
        logger.info(f"分析结果：{analysis}")
        
        # 2. 创建计划框架
        plan = Plan(
            goal=analysis["goal"],
            original_request=request,
            context=context or {},
            metadata={
                "complexity": analysis["complexity"],
                "domain": analysis["domain"],
                "intent": analysis["intent"]
            }
        )
        
        # 3. 拆解为子任务
        subtasks = self._decompose_task(request, analysis)
        logger.info(f"拆解为 {len(subtasks)} 个子任务")
        
        # 4. 添加子任务到计划
        for subtask in subtasks:
            plan.add_subtask(subtask)
        
        # 5. 建立任务依赖关系
        self._build_dependencies(plan, analysis)
        
        logger.info(f"计划创建完成 | ID: {plan.id}, 子任务数：{len(plan.subtasks)}")
        return plan
    
    def _analyze_request(self, request: str) -> Dict[str, Any]:
        """
        分析用户请求
        
        Returns:
            dict: 分析结果，包含 goal, complexity, domain, intent 等
        """
        request_lower = request.lower()
        
        # 确定意图
        intent = self._detect_intent(request)
        
        # 确定领域
        domain = self._detect_domain(request)
        
        # 评估复杂度
        complexity = self._evaluate_complexity(request)
        
        # 提取目标
        goal = self._extract_goal(request)
        
        return {
            "goal": goal,
            "intent": intent,
            "domain": domain,
            "complexity": complexity
        }
    
    def _detect_intent(self, request: str) -> str:
        """检测用户意图"""
        request_lower = request.lower()
        
        if any(kw in request_lower for kw in ["调研", "研究", "调查", "了解", "学习"]):
            return "research"
        elif any(kw in request_lower for kw in ["写", "代码", "实现", "开发", "编程"]):
            return "development"
        elif any(kw in request_lower for kw in ["报告", "文档", "说明", "总结"]):
            return "documentation"
        elif any(kw in request_lower for kw in ["分析", "解析", "评估"]):
            return "analysis"
        else:
            return "general"
    
    def _detect_domain(self, request: str) -> str:
        """检测任务领域"""
        request_lower = request.lower()
        
        if any(kw in request_lower for kw in ["hr", "人力资源", "招聘", "员工"]):
            return "hr"
        elif any(kw in request_lower for kw in ["it", "技术", "系统", "软件", "代码"]):
            return "it"
        elif any(kw in request_lower for kw in ["ai", "人工智能", "机器学习", "模型"]):
            return "ai"
        elif any(kw in request_lower for kw in ["金融", "财务", "投资"]):
            return "finance"
        else:
            return "general"
    
    def _evaluate_complexity(self, request: str) -> str:
        """评估任务复杂度"""
        request_lower = request.lower()
        
        # 检查高复杂度关键词
        high_score = sum(1 for kw in self.complexity_keywords["high"] if kw in request_lower)
        medium_score = sum(1 for kw in self.complexity_keywords["medium"] if kw in request_lower)
        low_score = sum(1 for kw in self.complexity_keywords["low"] if kw in request_lower)
        
        if high_score >= 2 or (high_score >= 1 and len(request) > 50):
            return "high"
        elif medium_score >= 1 or len(request) > 30:
            return "medium"
        else:
            return "low"
    
    def _extract_goal(self, request: str) -> str:
        """提取任务目标"""
        # 简单的提取逻辑：取前 100 个字符作为目标
        # 实际可以使用更复杂的 NLP 技术
        return request[:100] if len(request) > 100 else request
    
    def _is_simple_query(self, request: str) -> bool:
        """
        检查是否是简单问题（可以直接回复）
        
        Args:
            request: 用户请求
            
        Returns:
            bool: 是否为简单问题
        """
        request_lower = request.lower().strip()
        
        # 1. 检查长度（非常短的问题可能是简单的）
        if len(request) < 10:
            return True
        
        # 2. 检查是否匹配简单模式
        for pattern in self.simple_patterns:
            if re.match(pattern, request_lower):
                return True
        
        # 3. 检查是否是常见的问候语或感谢语
        simple_greetings = ["你好", "您好", "hello", "hi", "早上好", "下午好", "晚上好"]
        simple_thanks = ["谢谢", "感谢", "thank you", "thanks"]
        
        if any(greeting in request_lower for greeting in simple_greetings):
            return True
        if any(thanks in request_lower for thanks in simple_thanks):
            return True
        
        # 4. 检查是否是简单的事实性问题
        simple_questions = ["是什么", "是谁", "在哪里", "什么时候", "怎么做", "为什么"]
        if any(q in request_lower for q in simple_questions) and len(request) < 30:
            return True
        
        return False
    
    def _create_quick_response_plan(self, request: str, context: Dict[str, Any]) -> Plan:
        """
        为简单问题创建快速回复计划
        
        Args:
            request: 用户请求
            context: 上下文信息
            
        Returns:
            Plan: 快速回复计划
        """
        # 创建一个特殊的快速回复子任务
        quick_task = SubTask(
            name="快速回复",
            description=f"直接回答：{request}",
            agent_type="general",
            estimated_time=5,  # 非常快
            parameters={"quick_response": True}
        )
        
        plan = Plan(
            goal=request,
            original_request=request,
            subtasks=[quick_task],
            context=context,
            metadata={
                "complexity": "quick",
                "domain": "general",
                "intent": "quick_query",
                "is_quick": True
            }
        )
        
        logger.debug(f"创建快速回复计划 | ID: {plan.id}")
        return plan
    
    def _decompose_task(self, request: str, analysis: Dict[str, Any]) -> List[SubTask]:
        """
        将任务拆解为子任务
        
        基于任务类型和复杂度决定如何拆解
        """
        subtasks = []
        intent = analysis["intent"]
        complexity = analysis["complexity"]
        
        # 根据意图和复杂度选择拆解策略
        if intent == "research":
            subtasks = self._decompose_research_task(request, complexity)
        elif intent == "development":
            subtasks = self._decompose_development_task(request, complexity)
        elif intent == "documentation":
            subtasks = self._decompose_documentation_task(request, complexity)
        elif intent == "analysis":
            subtasks = self._decompose_analysis_task(request, complexity)
        else:
            subtasks = self._decompose_general_task(request, complexity)
        
        return subtasks
    
    def _decompose_research_task(self, request: str, complexity: str) -> List[SubTask]:
        """拆解研究任务"""
        subtasks = []
        
        # 低复杂度：直接搜索
        if complexity == "low":
            subtasks.append(SubTask(
                name="信息搜索",
                description=f"搜索与'{request}'相关的信息",
                agent_type="researcher",
                estimated_time=60
            ))
        
        # 中等复杂度：搜索 + 整理
        elif complexity == "medium":
            search_task = SubTask(
                name="信息收集",
                description="收集和整理相关信息",
                agent_type="researcher",
                estimated_time=120
            )
            subtasks.append(search_task)
            
            subtasks.append(SubTask(
                name="信息整理",
                description="整理搜索结果，提取关键点",
                agent_type="analyst",
                dependencies=[search_task.id],
                estimated_time=60
            ))
        
        # 高复杂度：多阶段研究
        else:
            # 阶段 1：背景调研
            background_task = SubTask(
                name="背景调研",
                description="收集基础信息和背景资料",
                agent_type="researcher",
                estimated_time=180
            )
            subtasks.append(background_task)
            
            # 阶段 2：深度分析
            analysis_task = SubTask(
                name="深度分析",
                description="对收集的信息进行深度分析",
                agent_type="analyst",
                dependencies=[background_task.id],
                estimated_time=180
            )
            subtasks.append(analysis_task)
            
            # 阶段 3：总结报告
            report_task = SubTask(
                name="撰写报告",
                description="整合分析结果，生成研究报告",
                agent_type="writer",
                dependencies=[analysis_task.id],
                estimated_time=120
            )
            subtasks.append(report_task)
        
        return subtasks
    
    def _decompose_development_task(self, request: str, complexity: str) -> List[SubTask]:
        """拆解开发任务"""
        subtasks = []
        
        if complexity == "low":
            subtasks.append(SubTask(
                name="代码实现",
                description=f"实现功能：{request}",
                agent_type="engineer",
                estimated_time=120
            ))
        
        elif complexity == "medium":
            design_task = SubTask(
                name="设计思路",
                description="分析需求，设计实现方案",
                agent_type="engineer",
                estimated_time=60
            )
            subtasks.append(design_task)
            
            subtasks.append(SubTask(
                name="编码实现",
                description="根据设计方案编写代码",
                agent_type="engineer",
                dependencies=[design_task.id],
                estimated_time=180
            ))
        
        else:
            # 高复杂度：需求分析 -> 设计 -> 实现 -> 测试
            requirements_task = SubTask(
                name="需求分析",
                description="详细分析功能需求",
                agent_type="analyst",
                estimated_time=120
            )
            subtasks.append(requirements_task)
            
            design_task = SubTask(
                name="架构设计",
                description="设计系统架构和接口",
                agent_type="engineer",
                dependencies=[requirements_task.id],
                estimated_time=180
            )
            subtasks.append(design_task)
            
            implement_task = SubTask(
                name="编码实现",
                description="实现各个模块功能",
                agent_type="engineer",
                dependencies=[design_task.id],
                estimated_time=300
            )
            subtasks.append(implement_task)
            
            test_task = SubTask(
                name="测试验证",
                description="测试功能是否正常工作",
                agent_type="engineer",
                dependencies=[implement_task.id],
                estimated_time=120
            )
            subtasks.append(test_task)
        
        return subtasks
    
    def _decompose_documentation_task(self, request: str, complexity: str) -> List[SubTask]:
        """拆解文档任务"""
        subtasks = []
        
        if complexity == "low":
            subtasks.append(SubTask(
                name="文档编写",
                description=request,
                agent_type="writer",
                estimated_time=60
            ))
        
        elif complexity == "medium":
            collect_task = SubTask(
                name="收集素材",
                description="收集文档所需的素材和信息",
                agent_type="researcher",
                estimated_time=90
            )
            subtasks.append(collect_task)
            
            subtasks.append(SubTask(
                name="撰写文档",
                description="根据素材编写文档",
                agent_type="writer",
                dependencies=[collect_task.id],
                estimated_time=120
            ))
        
        else:
            research_task = SubTask(
                name="资料研究",
                description="研究相关主题，收集资料",
                agent_type="researcher",
                estimated_time=180
            )
            subtasks.append(research_task)
            
            outline_task = SubTask(
                name="拟定大纲",
                description="设计文档结构和大纲",
                agent_type="writer",
                dependencies=[research_task.id],
                estimated_time=60
            )
            subtasks.append(outline_task)
            
            write_task = SubTask(
                name="编写内容",
                description="根据大纲编写详细内容",
                agent_type="writer",
                dependencies=[outline_task.id],
                estimated_time=240
            )
            subtasks.append(write_task)
            
            review_task = SubTask(
                name="审阅完善",
                description="审阅文档，完善细节",
                agent_type="writer",
                dependencies=[write_task.id],
                estimated_time=60
            )
            subtasks.append(review_task)
        
        return subtasks
    
    def _decompose_analysis_task(self, request: str, complexity: str) -> List[SubTask]:
        """拆解分析任务"""
        subtasks = []
        
        if complexity == "low":
            subtasks.append(SubTask(
                name="简单分析",
                description=request,
                agent_type="analyst",
                estimated_time=60
            ))
        
        elif complexity == "medium":
            data_task = SubTask(
                name="数据收集",
                description="收集分析所需的数据",
                agent_type="researcher",
                estimated_time=90
            )
            subtasks.append(data_task)
            
            subtasks.append(SubTask(
                name="数据分析",
                description="对数据进行分析",
                agent_type="analyst",
                dependencies=[data_task.id],
                estimated_time=120
            ))
        
        else:
            collect_task = SubTask(
                name="信息收集",
                description="全面收集相关信息",
                agent_type="researcher",
                estimated_time=180
            )
            subtasks.append(collect_task)
            
            process_task = SubTask(
                name="数据处理",
                description="清洗和处理数据",
                agent_type="engineer",
                dependencies=[collect_task.id],
                estimated_time=120
            )
            subtasks.append(process_task)
            
            analyze_task = SubTask(
                name="深度分析",
                description="运用分析方法进行深度分析",
                agent_type="analyst",
                dependencies=[process_task.id],
                estimated_time=180
            )
            subtasks.append(analyze_task)
            
            visualize_task = SubTask(
                name="可视化呈现",
                description="将分析结果可视化展示",
                agent_type="analyst",
                dependencies=[analyze_task.id],
                estimated_time=90
            )
            subtasks.append(visualize_task)
        
        return subtasks
    
    def _decompose_general_task(self, request: str, complexity: str) -> List[SubTask]:
        """拆解通用任务"""
        # 默认拆解策略：单个任务
        return [SubTask(
            name="任务执行",
            description=request,
            agent_type="general",
            estimated_time=120 if complexity == "low" else 240 if complexity == "medium" else 360
        )]
    
    def _build_dependencies(self, plan: Plan, analysis: Dict[str, Any]):
        """
        建立任务依赖关系
        
        基于任务类型和执行顺序自动建立依赖
        """
        # 这个函数已经在 add_subtask 中处理了 parent_id 的依赖
        # 这里可以添加更复杂的依赖逻辑
        
        # 例如：确保 writer 类型的任务在 researcher 之后
        research_tasks = [t for t in plan.subtasks if t.agent_type == "researcher"]
        writing_tasks = [t for t in plan.subtasks if t.agent_type == "writer"]
        
        for write_task in writing_tasks:
            # 如果没有明确的依赖，添加对最后一个研究任务的依赖
            if not write_task.dependencies and research_tasks:
                last_research = research_tasks[-1]
                write_task.dependencies.append(last_research.id)
                logger.debug(f"添加依赖：{write_task.name} 依赖于 {last_research.name}")
