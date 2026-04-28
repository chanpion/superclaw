"""内置工具集，提供常用的工具函数"""
from typing import Dict, Any, List, Optional
import json
import re
from datetime import datetime


def calculator(expression: str) -> Dict[str, Any]:
    """计算器工具，执行数学表达式
    
    Args:
        expression: 数学表达式，如 "2 + 3 * 4"
        
    Returns:
        计算结果
    """
    try:
        # 安全地计算表达式
        # 只允许数字和基本运算符
        allowed_chars = set('0123456789+-*/.() ')
        if not all(c in allowed_chars for c in expression):
            return {
                "status": "error",
                "error": "Invalid characters in expression"
            }
        
        result = eval(expression)
        return {
            "status": "success",
            "expression": expression,
            "result": result
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }


calculator.TOOL_METADATA = {
    "name": "Calculator",
    "description": "执行数学表达式计算",
    "category": "math",
    "functions": ["计算", "数学", "表达式", "求和", "平均值", "加减乘除"],
    "use_cases": ["数学计算", "数据分析", "财务计算", "科学计算"]
}


def text_processor(text: str, operation: str, **kwargs) -> Dict[str, Any]:
    """文本处理工具
    
    Args:
        text: 输入文本
        operation: 操作类型，支持 'count', 'split', 'replace', 'extract'
        **kwargs: 其他参数
        
    Returns:
        处理结果
    """
    try:
        if operation == "count":
            return {
                "status": "success",
                "char_count": len(text),
                "word_count": len(text.split()),
                "line_count": len(text.split('\n'))
            }
        
        elif operation == "split":
            separator = kwargs.get("separator", " ")
            return {
                "status": "success",
                "parts": text.split(separator)
            }
        
        elif operation == "replace":
            old = kwargs.get("old", "")
            new = kwargs.get("new", "")
            return {
                "status": "success",
                "result": text.replace(old, new)
            }
        
        elif operation == "extract":
            pattern = kwargs.get("pattern", "")
            matches = re.findall(pattern, text)
            return {
                "status": "success",
                "matches": matches
            }
        
        else:
            return {
                "status": "error",
                "error": f"Unknown operation: {operation}",
                "available_operations": ["count", "split", "replace", "extract"]
            }
            
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }


text_processor.TOOL_METADATA = {
    "name": "Text Processor",
    "description": "文本处理工具，支持计数、分割、替换、提取等操作",
    "category": "text",
    "functions": ["文本处理", "计数", "分割", "替换", "提取", "字符串操作"],
    "use_cases": ["文本分析", "数据提取", "内容处理", "文本转换"]
}


def data_formatter(data: Any, format_type: str = "json") -> Dict[str, Any]:
    """数据格式化工具
    
    Args:
        data: 输入数据
        format_type: 输出格式，支持 'json', 'yaml', 'csv'
        
    Returns:
        格式化后的数据
    """
    try:
        if format_type == "json":
            formatted = json.dumps(data, indent=2, ensure_ascii=False)
            return {
                "status": "success",
                "format": "json",
                "data": formatted
            }
        
        elif format_type == "yaml":
            # 简化实现，实际项目中可以使用 PyYAML
            formatted = str(data)
            return {
                "status": "success",
                "format": "yaml",
                "data": formatted
            }
        
        elif format_type == "csv":
            # 简化实现
            if isinstance(data, list) and len(data) > 0:
                if isinstance(data[0], dict):
                    headers = list(data[0].keys())
                    rows = [",".join(headers)]
                    for item in data:
                        row = ",".join(str(item.get(h, "")) for h in headers)
                        rows.append(row)
                    formatted = "\n".join(rows)
                else:
                    formatted = "\n".join(str(item) for item in data)
            else:
                formatted = str(data)
            
            return {
                "status": "success",
                "format": "csv",
                "data": formatted
            }
        
        else:
            return {
                "status": "error",
                "error": f"Unknown format type: {format_type}",
                "available_formats": ["json", "yaml", "csv"]
            }
            
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }


data_formatter.TOOL_METADATA = {
    "name": "Data Formatter",
    "description": "数据格式化工具，支持JSON、YAML、CSV格式转换",
    "category": "data",
    "functions": ["数据格式化", "JSON转换", "YAML转换", "CSV转换", "数据处理"],
    "use_cases": ["数据转换", "数据导出", "API响应格式化", "数据交换"]
}


def datetime_tool(operation: str = "now", **kwargs) -> Dict[str, Any]:
    """日期时间工具
    
    Args:
        operation: 操作类型，支持 'now', 'format', 'parse'
        **kwargs: 其他参数
        
    Returns:
        日期时间处理结果
    """
    try:
        if operation == "now":
            now = datetime.now()
            return {
                "status": "success",
                "datetime": now.isoformat(),
                "timestamp": now.timestamp(),
                "date": now.strftime("%Y-%m-%d"),
                "time": now.strftime("%H:%M:%S")
            }
        
        elif operation == "format":
            timestamp = kwargs.get("timestamp")
            format_str = kwargs.get("format", "%Y-%m-%d %H:%M:%S")
            
            if timestamp:
                dt = datetime.fromtimestamp(timestamp)
            else:
                dt = datetime.now()
            
            return {
                "status": "success",
                "formatted": dt.strftime(format_str)
            }
        
        else:
            return {
                "status": "error",
                "error": f"Unknown operation: {operation}",
                "available_operations": ["now", "format"]
            }
            
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }


datetime_tool.TOOL_METADATA = {
    "name": "DateTime Tool",
    "description": "日期时间工具，支持获取当前时间、格式化等操作",
    "category": "datetime",
    "functions": ["日期时间处理", "获取当前时间", "时间格式化", "时间戳转换"],
    "use_cases": ["时间查询", "时间格式化", "日程安排", "时间戳处理"]
}


def http_request_simulator(method: str, url: str, headers: Optional[Dict[str, str]] = None, 
                          body: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """HTTP请求模拟器
    
    Args:
        method: HTTP方法，如 GET, POST, PUT, DELETE
        url: 请求URL
        headers: 请求头
        body: 请求体
        
    Returns:
        模拟的HTTP响应
    """
    # 这是一个模拟器，实际项目中应该使用 requests 或 httpx
    return {
        "status": "success",
        "status_code": 200,
        "method": method,
        "url": url,
        "headers": headers or {},
        "body": body,
        "response": {
            "message": f"Simulated {method} request to {url}",
            "timestamp": datetime.now().isoformat()
        }
    }


http_request_simulator.TOOL_METADATA = {
    "name": "HTTP Request Simulator",
    "description": "HTTP请求模拟器，用于测试和演示",
    "category": "network",
    "functions": ["HTTP请求", "网络请求", "API调用", "请求模拟"],
    "use_cases": ["API测试", "网络请求模拟", "接口调试", "数据获取"]
}
