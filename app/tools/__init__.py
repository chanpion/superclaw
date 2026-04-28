"""Tools package initialization and registration"""
import logging
from app.tools.registry import tool_registry
from app.tools.builtin_tools import (
    calculator,
    text_processor,
    data_formatter,
    datetime_tool,
    http_request_simulator
)

# 配置日志
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def register_builtin_tools():
    """注册所有内置工具"""
    tools = [
        ("calculator", calculator),
        ("text_processor", text_processor),
        ("data_formatter", data_formatter),
        ("datetime_tool", datetime_tool),
        ("http_request_simulator", http_request_simulator),
    ]
    
    for tool_id, tool_func in tools:
        metadata = getattr(tool_func, "TOOL_METADATA", None)
        tool_registry.register_tool(tool_id, tool_func, metadata)
        logger.info(f"Registered tool: {tool_id}")


# 自动注册内置工具
register_builtin_tools()
