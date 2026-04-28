"""工具执行器，用于Agent调用工具"""
from typing import Dict, Any, List, Optional
from app.tools.registry import tool_registry
from app.skills.audit_logs import audit_logger
import time


class ToolExecutor:
    """工具执行器，管理Agent的工具调用"""
    
    def __init__(self):
        """初始化工具执行器"""
        self.execution_history: List[Dict[str, Any]] = []
    
    def execute_tool(self, tool_id: str, parameters: Dict[str, Any], 
                    agent_id: Optional[str] = None) -> Dict[str, Any]:
        """执行工具
        
        Args:
            tool_id: 工具ID
            parameters: 工具参数
            agent_id: 调用工具的Agent ID
            
        Returns:
            工具执行结果
        """
        start_time = time.time()
        
        try:
            # 验证工具调用
            validation = tool_registry.validate_tool_call(tool_id, parameters)
            if not validation["valid"]:
                return {
                    "status": "error",
                    "error": validation["error"]
                }
            
            # 执行工具
            result = tool_registry.execute_tool(tool_id, **parameters)
            
            # 计算执行时间
            execution_time = time.time() - start_time
            
            # 记录执行历史
            execution_record = {
                "tool_id": tool_id,
                "agent_id": agent_id,
                "parameters": parameters,
                "result": result,
                "execution_time": execution_time,
                "timestamp": time.time()
            }
            self.execution_history.append(execution_record)
            
            # 记录审计日志
            audit_logger.log_operation(
                operation="tool_execution",
                user=agent_id or "system",
                resource=tool_id,
                details={
                    "parameters": parameters,
                    "execution_time": execution_time
                }
            )
            
            return {
                "status": "success",
                "tool_id": tool_id,
                "result": result,
                "execution_time": execution_time
            }
            
        except Exception as e:
            # 记录错误
            audit_logger.log_error(
                error_type="tool_execution_error",
                message=str(e),
                context={
                    "tool_id": tool_id,
                    "agent_id": agent_id,
                    "parameters": parameters
                }
            )
            
            return {
                "status": "error",
                "tool_id": tool_id,
                "error": str(e)
            }
    
    def execute_multiple_tools(self, tool_calls: List[Dict[str, Any]], 
                              agent_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """批量执行多个工具
        
        Args:
            tool_calls: 工具调用列表，每个包含 tool_id 和 parameters
            agent_id: 调用工具的Agent ID
            
        Returns:
            工具执行结果列表
        """
        results = []
        
        for call in tool_calls:
            tool_id = call.get("tool_id")
            parameters = call.get("parameters", {})
            
            result = self.execute_tool(tool_id, parameters, agent_id)
            results.append(result)
        
        return results
    
    def get_available_tools(self) -> List[Dict[str, Any]]:
        """获取所有可用工具"""
        return tool_registry.list_tools_with_metadata()
    
    def get_tool_info(self, tool_id: str) -> Dict[str, Any]:
        """获取工具详细信息"""
        return tool_registry.get_tool(tool_id)
    
    def get_execution_history(self, agent_id: Optional[str] = None, 
                             limit: int = 100) -> List[Dict[str, Any]]:
        """获取执行历史
        
        Args:
            agent_id: 可选，过滤特定Agent的执行记录
            limit: 返回记录数量限制
            
        Returns:
            执行历史记录
        """
        history = self.execution_history
        
        if agent_id:
            history = [h for h in history if h.get("agent_id") == agent_id]
        
        # 按时间倒序排序并限制数量
        history = sorted(history, key=lambda x: x.get("timestamp", 0), reverse=True)
        return history[:limit]


# 创建全局工具执行器实例
tool_executor = ToolExecutor()
