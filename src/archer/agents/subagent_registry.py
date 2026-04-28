"""
SubAgent Registry - 子智能体注册表和管理功能
"""
import logging
from typing import Optional
from agno.agent import Agent

# 延迟导入 model_factory，避免循环依赖
# from archer.models import model_factory
from .subagent import SubagentConfig, SubagentResult, SubagentStatus

logger = logging.getLogger(__name__)


class SubagentRegistry:
    """子智能体注册表
    
    负责管理所有可用的子智能体配置，并提供创建和执行子智能体的功能
    """
    
    _registry: dict[str, SubagentConfig] = {}
    
    @classmethod
    def register(cls, config: SubagentConfig):
        """注册一个子智能体配置
        
        Args:
            config: 子智能体配置对象
            
        Raises:
            ValueError: 如果名称已存在
        """
        if config.name in cls._registry:
            raise ValueError(f"Subagent '{config.name}' already registered")
        
        cls._registry[config.name] = config
        logger.info(f"Subagent 注册成功 | name: {config.name}, description: {config.description[:100]}")
    
    @classmethod
    def unregister(cls, name: str):
        """注销一个子智能体
        
        Args:
            name: 子智能体名称
            
        Returns:
            bool: 是否成功注销
        """
        if name in cls._registry:
            del cls._registry[name]
            logger.info(f"Subagent 注销成功 | name: {name}")
            return True
        return False
    
    @classmethod
    def get_config(cls, name: str) -> Optional[SubagentConfig]:
        """获取子智能体配置
        
        Args:
            name: 子智能体名称
            
        Returns:
            SubagentConfig 或 None
        """
        return cls._registry.get(name)
    
    @classmethod
    def list_configs(cls) -> list[SubagentConfig]:
        """列出所有子智能体配置
        
        Returns:
            SubagentConfig 列表
        """
        return list(cls._registry.values())
    
    @classmethod
    def get_names(cls) -> list[str]:
        """获取所有子智能体名称
        
        Returns:
            名称列表
        """
        return list(cls._registry.keys())
    
    @classmethod
    def get_available_names(cls) -> list[str]:
        """获取所有可用的子智能体名称（与 get_names 相同）
        
        Returns:
            名称列表
        """
        return cls.get_names()
    
    @classmethod
    def create_agent(cls, config: SubagentConfig, parent_model: Optional[str] = None) -> Agent:
        """根据配置创建子智能体实例
        
        Args:
            config: 子智能体配置
            parent_model: 父级模型名称（用于继承）
            
        Returns:
            Agent 实例
        """
        # 延迟导入 model_factory
        from archer.models import model_factory
        
        # 确定使用的模型
        model_name = config.model
        if model_name == "inherit":
            if parent_model:
                model_name = parent_model
            else:
                model_name = model_factory.get_default_model()
        
        # 创建 Agent
        agent = Agent(
            name=config.name,
            model=model_name,
            instructions=[config.system_prompt],
            markdown=True,
        )
        
        logger.info(f"Subagent 创建成功 | name: {config.name}, model: {model_name}")
        return agent
    
    @classmethod
    def has(cls, name: str) -> bool:
        """检查子智能体是否存在
        
        Args:
            name: 子智能体名称
            
        Returns:
            bool: 是否存在
        """
        return name in cls._registry
    
    @classmethod
    def count(cls) -> int:
        """获取注册的子智能体数量
        
        Returns:
            int: 数量
        """
        return len(cls._registry)
    
    @classmethod
    def clear(cls):
        """清空所有注册信息"""
        cls._registry.clear()
        logger.info("Subagent 注册表已清空")


# 便捷函数
def get_subagent_config(name: str) -> Optional[SubagentConfig]:
    """获取子智能体配置
    
    Args:
        name: 子智能体名称
        
    Returns:
        SubagentConfig 或 None
    """
    return SubagentRegistry.get_config(name)


def list_subagents() -> list[SubagentConfig]:
    """列出所有子智能体配置
    
    Returns:
        SubagentConfig 列表
    """
    return SubagentRegistry.list_configs()


def get_subagent_names() -> list[str]:
    """获取所有子智能体名称
    
    Returns:
        名称列表
    """
    return SubagentRegistry.get_names()


def get_available_subagent_names() -> list[str]:
    """获取所有可用的子智能体名称
    
    Returns:
        名称列表
    """
    return SubagentRegistry.get_available_names()


def register_subagent(config: SubagentConfig):
    """注册子智能体
    
    Args:
        config: 子智能体配置
    """
    SubagentRegistry.register(config)


def unregister_subagent(name: str) -> bool:
    """注销子智能体
    
    Args:
        name: 子智能体名称
        
    Returns:
        bool: 是否成功注销
    """
    return SubagentRegistry.unregister(name)
