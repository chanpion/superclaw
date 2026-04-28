"""
Tools 管理模块 - 实现工具的注册、加载和管理
"""
from typing import Dict, Any, Optional, List, Callable, Type, Union
from pydantic import BaseModel, Field
import logging
import importlib
import inspect
from functools import wraps

logger = logging.getLogger(__name__)


class ToolDefinition(BaseModel):
    """
    Tool 定义
    
    Attributes:
        name: Tool 名称
        description: Tool 描述
        version: Tool 版本
        author: 作者信息
        function_name: 函数名
        parameters: 参数定义（JSON Schema 格式）
        returns: 返回类型描述
        examples: 使用示例
        tags: 标签列表
        enabled: 是否启用
    """
    name: str = Field(..., description="Tool 名称")
    description: str = Field(..., description="Tool 描述")
    version: str = Field(default="1.0.0", description="Tool 版本")
    author: Optional[str] = Field(None, description="作者信息")
    function_name: str = Field(..., description="函数名")
    parameters: Optional[Dict[str, Any]] = Field(None, description="参数定义 (JSON Schema)")
    returns: Optional[str] = Field(None, description="返回类型描述")
    examples: Optional[List[Dict[str, Any]]] = Field(None, description="使用示例")
    tags: Optional[List[str]] = Field(default_factory=list, description="标签列表")
    enabled: bool = Field(default=True, description="是否启用")


class ToolBase:
    """
    Tool 基类 - 所有 Tool 的父类
    """
    
    # 类变量，子类必须覆盖
    _name: str = "base_tool"
    _description: str = "Base tool"
    _version: str = "1.0.0"
    _author: Optional[str] = None
    _tags: List[str] = []
    
    def __init__(self):
        """初始化 Tool"""
        self._enabled = True
        self._metadata = self._get_metadata()
    
    def _get_metadata(self) -> ToolDefinition:
        """获取工具元数据"""
        return ToolDefinition(
            name=self._name,
            description=self._description,
            version=self._version,
            author=self._author or "",
            function_name=self.__class__.__name__,
            tags=self._tags,
            enabled=self._enabled
        )
    
    @property
    def name(self) -> str:
        """获取工具名称"""
        return self._name
    
    @property
    def description(self) -> str:
        """获取工具描述"""
        return self._description
    
    @property
    def version(self) -> str:
        """获取工具版本"""
        return self._version
    
    @property
    def metadata(self) -> ToolDefinition:
        """获取完整元数据"""
        return self._metadata
    
    def enable(self):
        """启用工具"""
        self._enabled = True
    
    def disable(self):
        """禁用工具"""
        self._enabled = False
    
    @property
    def is_enabled(self) -> bool:
        """检查工具是否启用"""
        return self._enabled
    
    async def execute(self, **kwargs) -> Any:
        """
        执行工具
        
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
        usage = f"Tool: {self._name}\n"
        usage += f"Description: {self._description}\n"
        usage += f"Version: {self._version}\n"
        
        if hasattr(self, 'execute') and callable(self.execute):
            sig = inspect.signature(self.execute)
            usage += f"\nParameters:\n{sig}"
        
        return usage


class FunctionTool(ToolBase):
    """
    函数式 Tool - 将普通函数包装成 Tool
    
    Usage:
        @tool(name="calculator", description="计算器")
        def add(a: int, b: int) -> int:
            return a + b
    """
    
    def __init__(self, func: Callable, name: Optional[str] = None, 
                 description: Optional[str] = None, **kwargs):
        """
        初始化函数工具
        
        Args:
            func: 要包装的函数
            name: 工具名称（可选，默认使用函数名）
            description: 工具描述（可选）
            **kwargs: 其他参数
        """
        self._func = func
        self._name = name or func.__name__
        self._description = description or (func.__doc__ or "").split('\n')[0]
        self._version = kwargs.get('version', '1.0.0')
        self._author = kwargs.get('author')
        self._tags = kwargs.get('tags', [])
        
        # 提取参数信息
        sig = inspect.signature(func)
        self._parameters = self._extract_parameters(sig)
        self._returns = str(sig.return_annotation) if sig.return_annotation != inspect.Signature.empty else "Any"
        
        super().__init__()
    
    def _extract_parameters(self, sig: inspect.Signature) -> Dict[str, Any]:
        """从函数签名提取参数信息"""
        parameters = {
            "type": "object",
            "properties": {},
            "required": []
        }
        
        for param_name, param in sig.parameters.items():
            if param_name == 'self':
                continue
            
            prop = {}
            
            # 类型信息
            if param.annotation != inspect.Parameter.empty:
                prop["type"] = self._annotation_to_type(param.annotation)
            
            # 默认值
            if param.default != inspect.Parameter.empty:
                prop["default"] = param.default
            else:
                parameters["required"].append(param_name)
            
            parameters["properties"][param_name] = prop
        
        return parameters
    
    def _annotation_to_type(self, annotation) -> str:
        """将 Python 类型注解转换为 JSON Schema 类型"""
        type_map = {
            int: "integer",
            float: "number",
            str: "string",
            bool: "boolean",
            list: "array",
            dict: "object",
            type(None): "null"
        }
        return type_map.get(annotation, "string")
    
    async def execute(self, **kwargs) -> Any:
        """执行工具"""
        if not self.is_enabled:
            raise RuntimeError(f"Tool '{self._name}' is disabled")
        
        try:
            # 如果是协程函数
            if inspect.iscoroutinefunction(self._func):
                return await self._func(**kwargs)
            else:
                return self._func(**kwargs)
        except Exception as e:
            logger.error(f"Tool execution failed: {self._name} - {str(e)}")
            raise
    
    def validate_input(self, **kwargs) -> bool:
        """验证输入参数"""
        # TODO: 实现更严格的参数验证
        return True


class ToolRegistry:
    """
    Tool 注册表 - 管理所有注册的 Tools
    """
    
    _instance: Optional['ToolRegistry'] = None
    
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
        
        self._tools: Dict[str, ToolBase] = {}
        self._definitions: Dict[str, ToolDefinition] = {}
        self._modules: Dict[str, str] = {}  # tool_name -> module_path
        self._functions: Dict[str, Callable] = {}  # 函数工具
        self._initialized = True
        
        logger.info("ToolRegistry 初始化完成")
    
    def register(self, tool: ToolBase, module_path: Optional[str] = None) -> None:
        """
        注册一个 Tool
        
        Args:
            tool: Tool 实例
            module_path: 模块路径（可选）
        """
        tool_name = tool.name
        
        if tool_name in self._tools:
            logger.warning(f"Tool '{tool_name}' 已存在，将被覆盖")
        
        self._tools[tool_name] = tool
        self._definitions[tool_name] = tool.metadata
        
        if module_path:
            self._modules[tool_name] = module_path
        
        logger.info(f"注册 Tool: {tool_name} (v{tool.version})")
    
    def register_function(self, func: Callable, name: Optional[str] = None,
                         description: Optional[str] = None, **kwargs) -> None:
        """
        注册一个函数作为 Tool
        
        Args:
            func: 函数
            name: 工具名称
            description: 工具描述
            **kwargs: 其他参数
        """
        tool = FunctionTool(func, name=name, description=description, **kwargs)
        self.register(tool)
        self._functions[tool.name] = func
    
    def unregister(self, tool_name: str) -> bool:
        """
        注销一个 Tool
        
        Args:
            tool_name: Tool 名称
            
        Returns:
            是否成功
        """
        if tool_name in self._tools:
            del self._tools[tool_name]
            del self._definitions[tool_name]
            
            if tool_name in self._modules:
                del self._modules[tool_name]
            
            if tool_name in self._functions:
                del self._functions[tool_name]
            
            logger.info(f"注销 Tool: {tool_name}")
            return True
        
        logger.warning(f"Tool '{tool_name}' 不存在")
        return False
    
    def get(self, tool_name: str) -> Optional[ToolBase]:
        """获取 Tool 实例"""
        return self._tools.get(tool_name)
    
    def get_definition(self, tool_name: str) -> Optional[ToolDefinition]:
        """获取 Tool 定义"""
        return self._definitions.get(tool_name)
    
    def list_tools(self) -> List[str]:
        """列出所有注册的 Tools"""
        return list(self._tools.keys())
    
    def list_definitions(self) -> List[ToolDefinition]:
        """列出所有 Tool 定义"""
        return list(self._definitions.values())
    
    def get_enabled_tools(self) -> List[str]:
        """获取所有启用的 Tools"""
        return [
            name for name, tool in self._tools.items()
            if tool.is_enabled
        ]
    
    def enable_tool(self, tool_name: str) -> bool:
        """启用 Tool"""
        tool = self.get(tool_name)
        if tool:
            tool.enable()
            logger.info(f"启用 Tool: {tool_name}")
            return True
        return False
    
    def disable_tool(self, tool_name: str) -> bool:
        """禁用 Tool"""
        tool = self.get(tool_name)
        if tool:
            tool.disable()
            logger.info(f"禁用 Tool: {tool_name}")
            return True
        return False
    
    def has_tool(self, tool_name: str) -> bool:
        """检查 Tool 是否存在"""
        return tool_name in self._tools
    
    def count(self) -> int:
        """获取注册的 Tool 数量"""
        return len(self._tools)
    
    def clear(self) -> None:
        """清空所有注册"""
        self._tools.clear()
        self._definitions.clear()
        self._modules.clear()
        self._functions.clear()
        logger.info("清空所有 Tools")
    
    def load_from_module(self, module_path: str, class_name: str) -> Optional[ToolBase]:
        """
        从模块动态加载 Tool
        
        Args:
            module_path: 模块路径
            class_name: 类名
            
        Returns:
            Tool 实例或 None
        """
        try:
            module = importlib.import_module(module_path)
            tool_class = getattr(module, class_name)
            
            if not issubclass(tool_class, ToolBase):
                logger.error(f"{class_name} 不是 ToolBase 的子类")
                return None
            
            tool = tool_class()
            self.register(tool, module_path)
            
            logger.info(f"从模块加载 Tool: {class_name} ({module_path})")
            return tool
            
        except Exception as e:
            logger.error(f"加载 Tool 失败：{module_path}.{class_name} - {str(e)}")
            return None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "count": self.count(),
            "tools": [
                {
                    "name": def_.name,
                    "description": def_.description,
                    "version": def_.version,
                    "author": def_.author,
                    "tags": def_.tags,
                    "enabled": self._tools[name].is_enabled
                }
                for name, def_ in self._definitions.items()
            ]
        }


# 创建全局注册表实例
global_tool_registry = ToolRegistry()


def tool(name: Optional[str] = None, description: Optional[str] = None, **kwargs):
    """
    Tool 注册装饰器
    
    Usage:
        @tool(name="calculator", description="计算器")
        def add(a: int, b: int) -> int:
            return a + b
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs_inner):
            result = func(*args, **kwargs_inner)
            if inspect.iscoroutine(result):
                return await result
            return result
        
        global_tool_registry.register_function(
            wrapper,
            name=name or func.__name__,
            description=description,
            **kwargs
        )
        
        return wrapper
    
    return decorator
