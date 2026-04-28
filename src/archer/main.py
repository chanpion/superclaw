from fastapi import FastAPI
from contextlib import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware
import logging
import sys
from pathlib import Path
import warnings

# 添加 src 目录到 Python 路径
project_root = Path(__file__).resolve().parents[2]  # 获取 src 目录
sys.path.insert(0, str(project_root))

# 抑制 Pydantic model_ 命名空间警告
warnings.filterwarnings("ignore", message=".*Field \"model_.*has conflict with protected namespace.*")

# 抑制 SQLAlchemy sa_type 警告
warnings.filterwarnings("ignore", message=".*Can't validate argument 'sa_type'.*")

from archer.api.router import api_router
from app.core.config import settings

# 配置日志
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


# 创建 FastAPI 应用
@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    logger.info("=" * 60)
    logger.info(f"{settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info("=" * 60)

    # 【新增】初始化数据库
    from app.models import db_manager
    db_manager.connect()
    db_manager.create_tables()
    logger.info("✓ 数据库初始化完成")

    yield

    # 关闭时清理
    logger.info("应用关闭，清理资源...")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 在生产环境中应该设置具体的域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 包含 API 路由
app.include_router(api_router, prefix=settings.API_V1_STR)


# 根路径
@app.get("/")
def read_root():
    """根路径"""
    return {
        "message": "Welcome to Agno Multi-Agent Backend",
        "version": settings.APP_VERSION,
        "docs": f"{settings.API_V1_STR}/docs"
    }


# 健康检查
@app.get("/health")
def health_check():
    """健康检查"""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
