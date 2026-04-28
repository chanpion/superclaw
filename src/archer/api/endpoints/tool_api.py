"""
Tools 管理 API - 实现工具的 CRUD 操作和数据库存储
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from datetime import datetime
import logging

from src.archer.models.database import get_db_session
from sqlalchemy.orm import Session
from src.archer.models.db_models import Tool
from src.archer.tools import ToolRepository

# 配置日志
logger = logging.getLogger(__name__)

router = APIRouter()


# ============== Schema 定义 ==============

class ToolCreate(BaseModel):
    """创建 Tool 的请求模型"""
    tool_id: str
    name: str
    description: str
    module_path: str
    function_name: str
    parameters: Optional[Dict[str, Any]] = None
    return_type: Optional[str] = None
    metadata_json: Optional[Dict[str, Any]] = None
    status: Optional[str] = "active"


class ToolUpdate(BaseModel):
    """更新 Tool 的请求模型"""
    name: Optional[str] = None
    description: Optional[str] = None
    module_path: Optional[str] = None
    function_name: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None
    return_type: Optional[str] = None
    metadata_json: Optional[Dict[str, Any]] = None
    status: Optional[str] = None


class ToolResponse(BaseModel):
    """Tool 响应模型"""
    id: int
    tool_id: str
    name: str
    description: str
    module_path: str
    function_name: str
    parameters: Optional[Dict[str, Any]] = None
    return_type: Optional[str] = None
    metadata_json: Optional[Dict[str, Any]] = None
    status: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


# ============== 辅助函数 ==============

def get_tool_repository(db: Session = Depends(get_db_session)) -> ToolRepository:
    """获取 Tool Repository"""
    return ToolRepository(db)


# ============== API 接口 ==============

@router.post("/tools", response_model=ToolResponse, summary="创建 Tool")
async def create_tool(
        tool_data: ToolCreate,
        tool_repo: ToolRepository = Depends(get_tool_repository)
):
    """
    创建一个新的 Tool
    
    - **tool_id**: Tool 唯一标识（必需）
    - **name**: Tool 名称（必需）
    - **description**: Tool 描述（必需）
    - **module_path**: 模块路径（必需）
    - **function_name**: 函数名（必需）
    - **parameters**: 参数定义（JSON Schema 格式，可选）
    - **return_type**: 返回类型（可选）
    - **metadata_json**: 元数据（JSON 对象，可选）
    - **status**: Tool 状态，默认 "active"
    """
    try:
        # 检查 Tool 是否已存在
        existing = tool_repo.get(tool_data.tool_id)
        if existing:
            raise HTTPException(status_code=400, detail=f"Tool {tool_data.tool_id} 已存在")

        # 准备数据库模型数据
        db_tool_data = {
            "tool_id": tool_data.tool_id,
            "name": tool_data.name,
            "description": tool_data.description,
            "module_path": tool_data.module_path,
            "function_name": tool_data.function_name,
            "parameters": tool_data.parameters,
            "return_type": tool_data.return_type,
            "metadata_json": tool_data.metadata_json,
            "status": tool_data.status
        }

        # 创建 Tool
        db_tool = tool_repo.create(db_tool_data)

        logger.info(f"创建 Tool 成功 | id: {tool_data.tool_id}, name: {tool_data.name}")

        return db_tool

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"创建 Tool 失败：{str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"创建失败：{str(e)}")


@router.get("/tools", response_model=List[ToolResponse], summary="获取所有 Tools")
async def list_tools(
        skip: int = 0,
        limit: int = 100,
        status: Optional[str] = None,
        tool_repo: ToolRepository = Depends(get_tool_repository)
):
    """
    获取所有 Tools 列表
    
    - **skip**: 跳过数量，用于分页
    - **limit**: 返回数量限制，默认 100
    - **status**: 按状态筛选
    """
    try:
        tools = tool_repo.list_all(skip=skip, limit=limit)

        # 状态筛选
        if status:
            tools = [t for t in tools if t.status == status]

        return tools

    except Exception as e:
        logger.error(f"获取 Tools 列表失败：{str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取失败：{str(e)}")


@router.get("/tools/{tool_id}", response_model=ToolResponse, summary="获取单个 Tool")
async def get_tool(
        tool_id: str,
        tool_repo: ToolRepository = Depends(get_tool_repository)
):
    """
    根据 ID 获取 Tool 详细信息
    """
    try:
        tool = tool_repo.get(tool_id)

        if not tool:
            raise HTTPException(status_code=404, detail=f"Tool {tool_id} 不存在")

        return tool

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取 Tool 失败：{str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取失败：{str(e)}")


@router.put("/tools/{tool_id}", response_model=ToolResponse, summary="更新 Tool")
async def update_tool(
        tool_id: str,
        tool_data: ToolUpdate,
        tool_repo: ToolRepository = Depends(get_tool_repository)
):
    """
    更新 Tool 信息
    
    - **name**: 新名称（可选）
    - **description**: 新描述（可选）
    - **module_path**: 新模块路径（可选）
    - **function_name**: 新函数名（可选）
    - **parameters**: 新参数定义（可选）
    - **return_type**: 新返回类型（可选）
    - **metadata_json**: 新元数据（可选）
    - **status**: 新状态（可选）
    """
    try:
        # 检查 Tool 是否存在
        existing_tool = tool_repo.get(tool_id)
        if not existing_tool:
            raise HTTPException(status_code=404, detail=f"Tool {tool_id} 不存在")

        # 准备更新数据
        update_data = {}
        if tool_data.name is not None:
            update_data["name"] = tool_data.name
        if tool_data.description is not None:
            update_data["description"] = tool_data.description
        if tool_data.module_path is not None:
            update_data["module_path"] = tool_data.module_path
        if tool_data.function_name is not None:
            update_data["function_name"] = tool_data.function_name
        if tool_data.parameters is not None:
            update_data["parameters"] = tool_data.parameters
        if tool_data.return_type is not None:
            update_data["return_type"] = tool_data.return_type
        if tool_data.metadata_json is not None:
            update_data["metadata_json"] = tool_data.metadata_json
        if tool_data.status is not None:
            update_data["status"] = tool_data.status

        # 更新 Tool
        db_tool = tool_repo.update(tool_id, update_data)

        logger.info(f"更新 Tool 成功 | id: {tool_id}")

        return db_tool

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新 Tool 失败：{str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"更新失败：{str(e)}")


@router.delete("/tools/{tool_id}", summary="删除 Tool")
async def delete_tool(
        tool_id: str,
        tool_repo: ToolRepository = Depends(get_tool_repository)
):
    """
    删除 Tool
    """
    try:
        # 检查 Tool 是否存在
        existing_tool = tool_repo.get(tool_id)
        if not existing_tool:
            raise HTTPException(status_code=404, detail=f"Tool {tool_id} 不存在")

        # 删除 Tool
        tool_repo.delete(tool_id)

        logger.info(f"删除 Tool 成功 | id: {tool_id}")

        return {"message": f"Tool {tool_id} 已删除"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除 Tool 失败：{str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"删除失败：{str(e)}")


@router.post("/tools/{tool_id}/enable", summary="启用 Tool")
async def enable_tool(
        tool_id: str,
        tool_repo: ToolRepository = Depends(get_tool_repository)
):
    """
    启用 Tool
    """
    try:
        tool = tool_repo.get(tool_id)
        if not tool:
            raise HTTPException(status_code=404, detail=f"Tool {tool_id} 不存在")

        update_data = {"status": "active"}
        db_tool = tool_repo.update(tool_id, update_data)

        logger.info(f"启用 Tool | id: {tool_id}")

        return {"message": f"Tool {tool_id} 已启用"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"启用 Tool 失败：{str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"启用失败：{str(e)}")


@router.post("/tools/{tool_id}/disable", summary="禁用 Tool")
async def disable_tool(
        tool_id: str,
        tool_repo: ToolRepository = Depends(get_tool_repository)
):
    """
    禁用 Tool
    """
    try:
        tool = tool_repo.get(tool_id)
        if not tool:
            raise HTTPException(status_code=404, detail=f"Tool {tool_id} 不存在")

        update_data = {"status": "inactive"}
        db_tool = tool_repo.update(tool_id, update_data)

        logger.info(f"禁用 Tool | id: {tool_id}")

        return {"message": f"Tool {tool_id} 已禁用"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"禁用 Tool 失败：{str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"禁用失败：{str(e)}")
