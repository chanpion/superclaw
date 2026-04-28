from typing import Dict, Any, List, Optional, Callable
import os
import importlib
import inspect
import logging

# 配置日志
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


class ToolRegistry:
    """工具注册表，管理所有可用的工具"""
    
    def __init__(self):
        """初始化工具注册表"""
        self.tools: Dict[str, Dict[str, Any]] = {}
        self.tool_functions: Dict[str, Callable] = {}
    
    def register_tool(self, tool_id: str, tool_function: Callable, metadata: Optional[Dict[str, Any]] = None):
        """注册工具
        
        Args:
            tool_id: 工具唯一标识
            tool_function: 工具函数
            metadata: 工具元数据，包含名称、描述、参数定义等
        """
        self.tool_functions[tool_id] = tool_function
        
        # 提取函数签名信息
        sig = inspect.signature(tool_function)
        parameters = []
        for param_name, param in sig.parameters.items():
            param_info = {
                "name": param_name,
                "type": str(param.annotation) if param.annotation != inspect.Parameter.empty else "Any",
                "required": param.default == inspect.Parameter.empty,
                "default": param.default if param.default != inspect.Parameter.empty else None
            }
            parameters.append(param_info)
        
        # 构建工具元数据
        self.tools[tool_id] = {
            "id": tool_id,
            "name": metadata.get("name", tool_id) if metadata else tool_id,
            "description": metadata.get("description", tool_function.__doc__ or "No description") if metadata else (tool_function.__doc__ or "No description"),
            "parameters": parameters,
            "return_type": str(sig.return_annotation) if sig.return_annotation != inspect.Signature.empty else "Any",
            **(metadata or {})
        }
    
    def get_tool(self, tool_id: str) -> Dict[str, Any]:
        """获取工具信息"""
        if tool_id not in self.tools:
            raise ValueError(f"Tool {tool_id} not found")
        return self.tools[tool_id]
    
    def get_tool_function(self, tool_id: str) -> Callable:
        """获取工具函数"""
        if tool_id not in self.tool_functions:
            raise ValueError(f"Tool function {tool_id} not found")
        return self.tool_functions[tool_id]
    
    def list_tools(self) -> List[str]:
        """列出所有工具ID"""
        return list(self.tools.keys())
    
    def list_tools_with_metadata(self) -> List[Dict[str, Any]]:
        """列出所有工具及其元数据"""
        return list(self.tools.values())
    
    def unregister_tool(self, tool_id: str):
        """注销工具"""
        if tool_id in self.tools:
            del self.tools[tool_id]
        if tool_id in self.tool_functions:
            del self.tool_functions[tool_id]
    
    def execute_tool(self, tool_id: str, **kwargs) -> Any:
        """执行工具
        
        Args:
            tool_id: 工具ID
            **kwargs: 工具参数
            
        Returns:
            工具执行结果
        """
        if tool_id not in self.tool_functions:
            raise ValueError(f"Tool {tool_id} not found")
        
        tool_function = self.tool_functions[tool_id]
        return tool_function(**kwargs)
    
    def load_tools_from_directory(self, directory: str):
        """从目录加载工具"""
        if not os.path.exists(directory):
            return
        
        for filename in os.listdir(directory):
            if filename.endswith(".py") and not filename.startswith("_"):
                tool_name = filename[:-3]
                try:
                    # 动态导入工具模块
                    module = importlib.import_module(f"app.tools.{tool_name}")
                    
                    # 查找并注册工具函数
                    for name in dir(module):
                        obj = getattr(module, name)
                        if callable(obj) and not name.startswith("_"):
                            # 检查是否有TOOL_METADATA属性
                            metadata = getattr(obj, "TOOL_METADATA", None)
                            tool_id = f"{tool_name}_{name}"
                            self.register_tool(tool_id, obj, metadata)
                            
                except Exception as e:
                    logger.error(f"Error loading tool {tool_name}: {e}")
    
    def validate_tool_call(self, tool_id: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """验证工具调用参数
        
        Args:
            tool_id: 工具ID
            parameters: 调用参数
            
        Returns:
            验证结果
        """
        if tool_id not in self.tools:
            return {
                "valid": False,
                "error": f"Tool {tool_id} not found"
            }
        
        tool_info = self.tools[tool_id]
        # 跳过**kwargs参数（参数名为空或包含kwargs）
        required_params = [
            p["name"] for p in tool_info["parameters"] 
            if p["required"] and not p["name"].startswith("kwargs") and p["name"] != ""
        ]
        
        # 检查必需参数
        missing_params = [p for p in required_params if p not in parameters]
        if missing_params:
            return {
                "valid": False,
                "error": f"Missing required parameters: {', '.join(missing_params)}"
            }
        
        return {
            "valid": True,
            "tool_id": tool_id,
            "parameters": parameters
        }


# 创建全局工具注册表实例
tool_registry = ToolRegistry()
