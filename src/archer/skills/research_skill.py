"""
Research Skill - 信息搜集与研究技能
符合 Claude Code Skills 标准
"""
from typing import Dict, Any, List, Optional
import logging

from archer.skills.skill_manager import SkillBase, SkillDefinition

logger = logging.getLogger(__name__)


class ResearchSkill(SkillBase):
    """
    研究技能 - 专业的信息搜集和分析能力
    
    符合 Claude Code Skills 标准，提供：
    - 明确的输入/输出 Schema
    - 详细的使用说明
    - 丰富的使用示例
    - 完整的元数据
    """
    
    _name = "research_skill"
    _description = "专业的信息搜集、整理和分析技能"
    _version = "1.0.0"
    _author = "Hiclaw Team"
    _instructions = """
这个技能用于执行深入的研究任务，包括：

1. **信息搜集**
   - 从多个来源搜集相关信息
   - 验证信息的可靠性和准确性
   - 记录信息来源和引用

2. **信息分析**
   - 对搜集的信息进行分类整理
   - 识别关键模式和趋势
   - 评估信息的相关性和重要性

3. **报告生成**
   - 生成结构化的研究报告
   - 提供清晰的结论和建议
   - 附上所有引用的来源

4. **使用场景**
   - 市场调研
   - 竞品分析
   - 技术研究
   - 文献综述
   - 数据分析
    """
    _tags = ["research", "analysis", "information", "study"]
    
    def __init__(self):
        super().__init__()
        self._input_schema = {
            "type": "object",
            "properties": {
                "topic": {
                    "type": "string",
                    "description": "研究主题或问题"
                },
                "scope": {
                    "type": "string",
                    "description": "研究范围",
                    "enum": ["narrow", "broad", "comprehensive"]
                },
                "time_range": {
                    "type": "string",
                    "description": "时间范围，如 'last_year', 'last_5_years'"
                },
                "sources": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "信息来源列表"
                },
                "depth": {
                    "type": "string",
                    "description": "研究深度",
                    "enum": ["basic", "intermediate", "advanced"]
                }
            },
            "required": ["topic"]
        }
        
        self._output_schema = {
            "type": "object",
            "properties": {
                "summary": {
                    "type": "string",
                    "description": "研究摘要"
                },
                "findings": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string"},
                            "content": {"type": "string"},
                            "source": {"type": "string"},
                            "relevance": {"type": "string"}
                        }
                    },
                    "description": "研究发现列表"
                },
                "conclusions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "结论列表"
                },
                "recommendations": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "建议列表"
                },
                "sources": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "引用的来源列表"
                }
            }
        }
        
        self._examples = [
            {
                "input": {
                    "topic": "人工智能在医疗领域的应用",
                    "scope": "broad",
                    "time_range": "last_5_years",
                    "depth": "intermediate"
                },
                "description": "研究 AI 在医疗领域的最新应用"
            },
            {
                "input": {
                    "topic": "电动汽车市场趋势",
                    "scope": "narrow",
                    "sources": ["industry_reports", "market_analysis"],
                    "depth": "advanced"
                },
                "description": "深入分析电动汽车市场趋势"
            }
        ]
    
    def _get_metadata(self) -> SkillDefinition:
        """获取完整的技能元数据"""
        metadata = super()._get_metadata()
        metadata.input_schema = self._input_schema
        metadata.output_schema = self._output_schema
        metadata.examples = self._examples
        return metadata
    
    async def execute(self, **kwargs) -> Dict[str, Any]:
        """
        执行研究任务
        
        Args:
            topic: 研究主题（必需）
            scope: 研究范围（可选）
            time_range: 时间范围（可选）
            sources: 信息来源（可选）
            depth: 研究深度（可选）
            
        Returns:
            包含研究结果的字典
        """
        if not self.is_enabled:
            raise RuntimeError(f"Skill '{self._name}' is disabled")
        
        # 验证输入
        if not self.validate_input(**kwargs):
            raise ValueError("Invalid input parameters")
        
        topic = kwargs.get("topic", "")
        scope = kwargs.get("scope", "intermediate")
        depth = kwargs.get("depth", "intermediate")
        
        logger.info(f"执行研究任务：{topic} (范围：{scope}, 深度：{depth})")
        
        try:
            # TODO: 实现实际的研究逻辑
            # 这里是示例返回
            result = {
                "summary": f"关于'{topic}'的研究摘要...",
                "findings": [
                    {
                        "title": "发现 1",
                        "content": "详细内容 1",
                        "source": "来源 1",
                        "relevance": "高"
                    }
                ],
                "conclusions": ["结论 1", "结论 2"],
                "recommendations": ["建议 1", "建议 2"],
                "sources": ["来源 A", "来源 B"]
            }
            
            logger.info(f"研究任务完成：{topic}")
            return result
            
        except Exception as e:
            logger.error(f"研究任务失败：{str(e)}")
            raise
    
    def validate_input(self, **kwargs) -> bool:
        """验证输入参数"""
        # 检查必需参数
        if "topic" not in kwargs:
            logger.error("缺少必需参数：topic")
            return False
        
        # 验证 scope
        scope = kwargs.get("scope")
        if scope and scope not in ["narrow", "broad", "comprehensive"]:
            logger.error(f"无效的 scope: {scope}")
            return False
        
        # 验证 depth
        depth = kwargs.get("depth")
        if depth and depth not in ["basic", "intermediate", "advanced"]:
            logger.error(f"无效的 depth: {depth}")
            return False
        
        return True
    
    def get_usage(self) -> str:
        """获取使用说明"""
        usage = super().get_usage()
        usage += "\n\nInput Schema:\n"
        usage += f"  {self._input_schema}\n"
        usage += "\nOutput Schema:\n"
        usage += f"  {self._output_schema}\n"
        usage += "\nExamples:\n"
        for example in self._examples:
            usage += f"  - {example['description']}\n"
        return usage


# 创建全局实例
skill_instance = ResearchSkill()
