"""
Skills 管理模块 - 实现技能的注册、加载和管理
符合 Claude Code Skills 标准
"""
from typing import Dict, Any, Optional, List, Callable, Type
from pydantic import BaseModel, Field
import logging
import importlib
import inspect

logger = logging.getLogger(__name__)


class SkillDefinition(BaseModel):
    """
    Skill 定义 - 符合 Claude Code Skills 标准
    
    Attributes:
        name: Skill 名称
        description: Skill 描述
        version: Skill 版本
        author: 作者信息
        instructions: 技能使用说明
        input_schema: 输入参数 Schema
        output_schema: 输出参数 Schema（可选）
        examples: 使用示例
        tags: 标签列表
        enabled: 是否启用
    """
    name: str = Field(..., description="Skill 名称")
    description: str = Field(..., description="Skill 描述")
    version: str = Field(default="1.0.0", description="Skill 版本")
    author: Optional[str] = Field(None, description="作者信息")
    instructions: Optional[str] = Field(None, description="技能使用说明")
    input_schema: Optional[Dict[str, Any]] = Field(None, description="输入参数 Schema")
    output_schema: Optional[Dict[str, Any]] = Field(None, description="输出参数 Schema")
    examples: Optional[List[Dict[str, Any]]] = Field(None, description="使用示例")
    tags: Optional[List[str]] = Field(default_factory=list, description="标签列表")
    enabled: bool = Field(default=True, description="是否启用")


class SkillBase:
    """
    Skill 基类 - 所有 Skill 的父类
    
    符合 Claude Code Skills 标准，提供统一的接口
    """
    
    # 类变量，子类必须覆盖
    _name: str = "base_skill"
    _description: str = "Base skill"
    _version: str = "1.0.0"
    _author: Optional[str] = None
    _instructions: Optional[str] = None
    _tags: List[str] = []
    
    def __init__(self):
        """初始化 Skill"""
        self._enabled = True
        self._metadata = self._get_metadata()
    
    def _get_metadata(self) -> SkillDefinition:
        """获取技能元数据"""
        return SkillDefinition(
            name=self._name,
            description=self._description,
            version=self._version,
            author=self._author or "",
            instructions=self._instructions,
            tags=self._tags,
            enabled=self._enabled
        )
    
    @property
    def name(self) -> str:
        """获取技能名称"""
        return self._name
    
    @property
    def description(self) -> str:
        """获取技能描述"""
        return self._description
    
    @property
    def version(self) -> str:
        """获取技能版本"""
        return self._version
    
    @property
    def metadata(self) -> SkillDefinition:
        """获取完整元数据"""
        return self._metadata
    
    def enable(self):
        """启用技能"""
        self._enabled = True
    
    def disable(self):
        """禁用技能"""
        self._enabled = False
    
    @property
    def is_enabled(self) -> bool:
        """检查技能是否启用"""
        return self._enabled
    
    async def execute(self, **kwargs) -> Any:
        """
        执行技能
        
        Args:
            **kwargs: 输入参数
            
        Returns:
            执行结果
        """
        raise NotImplementedError("子类必须实现 execute 方法")
    
    def validate_input(self, **kwargs) -> bool:
        """
        验证输入参数
        
        Args:
            **kwargs: 输入参数
            
        Returns:
            是否有效
        """
        return True
    
    def get_usage(self) -> str:
        """
        获取使用说明
        
        Returns:
            使用说明文本
        """
        if self._instructions:
            return self._instructions
        
        usage = f"Skill: {self._name}\n"
        usage += f"Description: {self._description}\n"
        usage += f"Version: {self._version}\n"
        
        if hasattr(self, 'execute') and callable(self.execute):
            sig = inspect.signature(self.execute)
            usage += f"\nParameters:\n{sig}"
        
        return usage


class SkillRegistry:
    """
    Skill 注册表 - 管理所有注册的 Skills
    
    符合 Claude Code Skills 标准的注册机制
    """
    
    _instance: Optional['SkillRegistry'] = None
    
    def __new__(cls):
        """单例模式"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        """初始化注册表"""
        if self._initialized:
            return
        
        self._skills: Dict[str, SkillBase] = {}
        self._definitions: Dict[str, SkillDefinition] = {}
        self._modules: Dict[str, str] = {}  # skill_name -> module_path
        self._initialized = True
        
        logger.info("SkillRegistry 初始化完成")
    
    def register(self, skill: SkillBase, module_path: Optional[str] = None) -> None:
        """
        注册一个 Skill
        
        Args:
            skill: Skill 实例
            module_path: 模块路径（可选）
        """
        skill_name = skill.name
        
        if skill_name in self._skills:
            logger.warning(f"Skill '{skill_name}' 已存在，将被覆盖")
        
        self._skills[skill_name] = skill
        self._definitions[skill_name] = skill.metadata
        
        if module_path:
            self._modules[skill_name] = module_path
        
        logger.info(f"注册 Skill: {skill_name} (v{skill.version})")
    
    def unregister(self, skill_name: str) -> bool:
        """
        注销一个 Skill
        
        Args:
            skill_name: Skill 名称
            
        Returns:
            是否成功
        """
        if skill_name in self._skills:
            del self._skills[skill_name]
            del self._definitions[skill_name]
            
            if skill_name in self._modules:
                del self._modules[skill_name]
            
            logger.info(f"注销 Skill: {skill_name}")
            return True
        
        logger.warning(f"Skill '{skill_name}' 不存在")
        return False
    
    def get(self, skill_name: str) -> Optional[SkillBase]:
        """
        获取 Skill 实例
        
        Args:
            skill_name: Skill 名称
            
        Returns:
            Skill 实例或 None
        """
        return self._skills.get(skill_name)
    
    def get_definition(self, skill_name: str) -> Optional[SkillDefinition]:
        """
        获取 Skill 定义
        
        Args:
            skill_name: Skill 名称
            
        Returns:
            Skill 定义或 None
        """
        return self._definitions.get(skill_name)
    
    def list_skills(self) -> List[str]:
        """
        列出所有注册的 Skills
        
        Returns:
            Skill 名称列表
        """
        return list(self._skills.keys())
    
    def list_definitions(self) -> List[SkillDefinition]:
        """
        列出所有 Skill 定义
        
        Returns:
            Skill 定义列表
        """
        return list(self._definitions.values())
    
    def get_enabled_skills(self) -> List[str]:
        """
        获取所有启用的 Skills
        
        Returns:
            启用的 Skill 名称列表
        """
        return [
            name for name, skill in self._skills.items()
            if skill.is_enabled
        ]
    
    def enable_skill(self, skill_name: str) -> bool:
        """启用 Skill"""
        skill = self.get(skill_name)
        if skill:
            skill.enable()
            logger.info(f"启用 Skill: {skill_name}")
            return True
        return False
    
    def disable_skill(self, skill_name: str) -> bool:
        """禁用 Skill"""
        skill = self.get(skill_name)
        if skill:
            skill.disable()
            logger.info(f"禁用 Skill: {skill_name}")
            return True
        return False
    
    def has_skill(self, skill_name: str) -> bool:
        """检查 Skill 是否存在"""
        return skill_name in self._skills
    
    def count(self) -> int:
        """获取注册的 Skill 数量"""
        return len(self._skills)
    
    def clear(self) -> None:
        """清空所有注册"""
        self._skills.clear()
        self._definitions.clear()
        self._modules.clear()
        logger.info("清空所有 Skills")
    
    def load_from_module(self, module_path: str, class_name: str) -> Optional[SkillBase]:
        """
        从模块动态加载 Skill
        
        Args:
            module_path: 模块路径 (e.g., "app.skills.hr_skill")
            class_name: 类名
            
        Returns:
            Skill 实例或 None
        """
        try:
            module = importlib.import_module(module_path)
            skill_class = getattr(module, class_name)
            
            if not issubclass(skill_class, SkillBase):
                logger.error(f"{class_name} 不是 SkillBase 的子类")
                return None
            
            skill = skill_class()
            self.register(skill, module_path)
            
            logger.info(f"从模块加载 Skill: {class_name} ({module_path})")
            return skill
            
        except Exception as e:
            logger.error(f"加载 Skill 失败：{module_path}.{class_name} - {str(e)}")
            return None
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典格式
        
        Returns:
            包含所有 Skill 信息的字典
        """
        return {
            "count": self.count(),
            "skills": [
                {
                    "name": def_.name,
                    "description": def_.description,
                    "version": def_.version,
                    "author": def_.author,
                    "tags": def_.tags,
                    "enabled": self._skills[name].is_enabled
                }
                for name, def_ in self._definitions.items()
            ]
        }


# 创建全局注册表实例
global_skill_registry = SkillRegistry()


def register_skill(name: Optional[str] = None):
    """
    Skill 注册装饰器
    
    Usage:
        @register_skill
        class MySkill(SkillBase):
            pass
    """
    def decorator(cls: Type[SkillBase]) -> Type[SkillBase]:
        skill = cls()
        global_skill_registry.register(skill)
        return cls
    return decorator
