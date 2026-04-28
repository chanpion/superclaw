from dotenv import load_dotenv
from pydantic_settings import BaseSettings
from typing import Optional

# 加载环境变量
load_dotenv()


class Settings(BaseSettings):
    """应用配置类"""
    # 应用基本配置
    APP_NAME: str = "Agno Multi-Agent Backend"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True

    # 数据库配置
    DATABASE_URL: str = "sqlite:///./hiclaw.db"

    # API配置
    API_V1_STR: str = "/api/v1"

    # 安全配置
    SECRET_KEY: str = "your-secret-key-here"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # 认证开关
    AUTH_ENABLED: bool = True  # 是否启用认证，设为 False 可跳过登录

    # Agno 配置
    AGNO_API_KEY: Optional[str] = None
    AGNO_BASE_URL: str = "https://api.agno.ai"

    # OpenAI 配置（兼容阿里云等兼容模式）
    LLM_API_KEY: Optional[str] = None
    LLM_BASE_URL: str = "https://api.openai.com/v1"
    LLM_MODEL_NAME: str = "qwen-plus"  # 直接使用模型 ID，不带 provider 前缀

    # OpenAI API Key（供 Agno 和其他库使用）
    OPENAI_API_KEY: Optional[str] = None

    EMBEDDING_MODEL_NAME: str = "text-embedding-3-small"

    class Config:
        env_file = ".env"
        case_sensitive = True


# 创建全局配置实例
settings = Settings()
