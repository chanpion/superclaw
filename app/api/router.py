from fastapi import APIRouter
from app.api.endpoints import planner
from app.core.config import settings
from app.core.gateway import router as gateway_router

# 创建主路由器
api_router = APIRouter()

# 包含各个端点的路由器
api_router.include_router(gateway_router, tags=["authentication"])
api_router.include_router(planner.router, prefix="/planner", tags=["planner"])
