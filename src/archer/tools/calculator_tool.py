"""
Calculator Tool - 计算器工具
提供基本的数学计算功能
"""
from typing import Dict, Any, Union
import logging
import math

from archer.tools.tool_manager import ToolBase, ToolDefinition, tool

logger = logging.getLogger(__name__)


class CalculatorTool(ToolBase):
    """
    计算器工具 - 提供基本和高级数学计算
    
    功能包括：
    - 基础运算（加减乘除）
    - 科学计算（幂、根、对数）
    - 统计计算（平均、总和）
    """
    
    _name = "calculator_tool"
    _description = "多功能计算器，支持基础运算和科学计算"
    _version = "1.0.0"
    _author = "Hiclaw Team"
    _tags = ["calculator", "math", "computation"]
    
    def __init__(self):
        super().__init__()
        
        self._parameters = {
            "type": "object",
            "properties": {
                "operation": {
                    "type": "string",
                    "description": "运算类型",
                    "enum": ["add", "subtract", "multiply", "divide", 
                             "power", "sqrt", "log", "average", "sum"]
                },
                "numbers": {
                    "type": "array",
                    "items": {"type": "number"},
                    "description": "数字列表"
                },
                "precision": {
                    "type": "integer",
                    "description": "结果精度（小数位数）",
                    "default": 2
                }
            },
            "required": ["operation", "numbers"]
        }
    
    def _get_metadata(self) -> ToolDefinition:
        """获取完整的工具元数据"""
        metadata = super()._get_metadata()
        metadata.parameters = self._parameters
        metadata.examples = [
            {
                "input": {
                    "operation": "add",
                    "numbers": [5, 3],
                    "precision": 2
                },
                "output": 8.0,
                "description": "加法运算"
            },
            {
                "input": {
                    "operation": "sqrt",
                    "numbers": [16],
                    "precision": 4
                },
                "output": 4.0,
                "description": "平方根运算"
            }
        ]
        return metadata
    
    async def execute(self, **kwargs) -> Union[float, Dict[str, Any]]:
        """
        执行计算
        
        Args:
            operation: 运算类型
            numbers: 数字列表
            precision: 结果精度（可选，默认 2）
            
        Returns:
            计算结果
        """
        if not self.is_enabled:
            raise RuntimeError(f"Tool '{self._name}' is disabled")
        
        # 验证输入
        if not self.validate_input(**kwargs):
            raise ValueError("Invalid input parameters")
        
        operation = kwargs.get("operation")
        numbers = kwargs.get("numbers", [])
        precision = kwargs.get("precision", 2)
        
        logger.info(f"执行计算：{operation}({numbers})")
        
        try:
            result = None
            
            if operation == "add":
                result = sum(numbers)
            elif operation == "subtract":
                result = numbers[0] - sum(numbers[1:]) if len(numbers) > 1 else numbers[0]
            elif operation == "multiply":
                result = 1
                for num in numbers:
                    result *= num
            elif operation == "divide":
                if len(numbers) < 2:
                    raise ValueError("除法需要至少两个数字")
                if 0 in numbers[1:]:
                    raise ValueError("除数不能为零")
                result = numbers[0]
                for num in numbers[1:]:
                    result /= num
            elif operation == "power":
                if len(numbers) != 2:
                    raise ValueError("幂运算需要两个数字")
                result = math.pow(numbers[0], numbers[1])
            elif operation == "sqrt":
                if len(numbers) != 1 or numbers[0] < 0:
                    raise ValueError("平方根需要一个非负数字")
                result = math.sqrt(numbers[0])
            elif operation == "log":
                if len(numbers) != 1 or numbers[0] <= 0:
                    raise ValueError("对数需要一个正数")
                result = math.log(numbers[0])
            elif operation == "average":
                result = sum(numbers) / len(numbers)
            elif operation == "sum":
                result = sum(numbers)
            else:
                raise ValueError(f"不支持的运算类型：{operation}")
            
            # 四舍五入到指定精度
            result = round(result, precision)
            
            logger.info(f"计算完成：{result}")
            return result
            
        except Exception as e:
            logger.error(f"计算失败：{str(e)}")
            raise
    
    def validate_input(self, **kwargs) -> bool:
        """验证输入参数"""
        # 检查必需参数
        if "operation" not in kwargs:
            logger.error("缺少必需参数：operation")
            return False
        
        if "numbers" not in kwargs:
            logger.error("缺少必需参数：numbers")
            return False
        
        # 验证 numbers 是数字列表
        numbers = kwargs.get("numbers", [])
        if not isinstance(numbers, list) or len(numbers) == 0:
            logger.error("numbers 必须是非空列表")
            return False
        
        for num in numbers:
            if not isinstance(num, (int, float)):
                logger.error("numbers 中的所有元素必须是数字")
                return False
        
        # 验证 operation
        valid_operations = ["add", "subtract", "multiply", "divide", 
                          "power", "sqrt", "log", "average", "sum"]
        if kwargs.get("operation") not in valid_operations:
            logger.error(f"不支持的运算类型：{kwargs.get('operation')}")
            return False
        
        return True
    
    def get_usage(self) -> str:
        """获取使用说明"""
        usage = super().get_usage()
        usage += "\n\nSupported Operations:\n"
        usage += "  - add: 加法\n"
        usage += "  - subtract: 减法\n"
        usage += "  - multiply: 乘法\n"
        usage += "  - divide: 除法\n"
        usage += "  - power: 幂运算\n"
        usage += "  - sqrt: 平方根\n"
        usage += "  - log: 自然对数\n"
        usage += "  - average: 平均值\n"
        usage += "  - sum: 求和\n"
        return usage


# 使用装饰器创建函数工具示例
@tool(name="quick_calculator", description="快速计算器")
async def quick_calculator(a: float, b: float, operation: str = "add") -> float:
    """
    简单的双数计算器
    
    Args:
        a: 第一个数字
        b: 第二个数字
        operation: 运算类型 (add, subtract, multiply, divide)
        
    Returns:
        计算结果
    """
    if operation == "add":
        return a + b
    elif operation == "subtract":
        return a - b
    elif operation == "multiply":
        return a * b
    elif operation == "divide":
        if b == 0:
            raise ValueError("除数不能为零")
        return a / b
    else:
        raise ValueError(f"不支持的运算：{operation}")


# 创建全局实例
tool_instance = CalculatorTool()
