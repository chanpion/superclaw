from fastapi import APIRouter

from .endpoints import chat_api
from .endpoints import agent_api
from .endpoints import skill_api
from .endpoints import tool_api

# 创建主路由器
api_router = APIRouter()

# 包含各个端点的路由器
api_router.include_router(chat_api.router, tags=["chat"])
api_router.include_router(agent_api.router, prefix="/agents", tags=["agents"])
api_router.include_router(skill_api.router, prefix="/skills", tags=["skills"])
api_router.include_router(tool_api.router, prefix="/tools", tags=["tools"])
