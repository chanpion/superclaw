from typing import Dict, Any, Optional

from agno.knowledge.embedder.openai import OpenAIEmbedder
from agno.models.base import Model
from agno.models.openai import OpenAILike

from app.core.config import settings


class ModelFactory:
    """模型工厂，用于创建不同类型的模型实例"""

    def __init__(self):
        """初始化模型工厂"""
        self.models: Dict[str, Any] = {}

    def create_openai_like_model(self,
                                 model_name: str,
                                 api_key: Optional[str] = None,
                                 base_url: Optional[str] = None,
                                 **kwargs) -> OpenAILike:
        """创建OpenAILike模型实例
        
        Args:
            model_name: 模型名称
            api_key: API密钥，如果不提供则使用配置文件中的值
            base_url: API基础URL，如果不提供则使用配置文件中的值
            **kwargs: 其他参数
            
        Returns:
            OpenAILike模型实例
        """
        # 生成模型ID
        model_id = model_name

        # 检查模型是否已存在
        if model_id in self.models:
            return self.models[model_id]

        # 使用配置文件中的默认值
        if api_key is None:
            api_key = settings.LLM_API_KEY

        if base_url is None:
            base_url = settings.LLM_BASE_URL

        print(f"Creating model {model_name} with api_key={api_key} and base_url={base_url}")
        # 创建模型实例
        model = OpenAILike(
            id=model_name,
            api_key=api_key,
            base_url=base_url,
            **kwargs
        )

        # 存储模型实例
        self.models[model_id] = model

        return model

    def create_embedding_model(self,
                               model_name: str = None,
                               api_key: Optional[str] = None,
                               base_url: Optional[str] = None,
                               **kwargs) -> OpenAIEmbedder:
        """创建Embedding模型实例
        
        Args:
            model_name: 模型名称，默认为配置文件中的DEFAULT_EMBEDDING_MODEL
            api_key: API密钥，如果不提供则使用配置文件中的值
            base_url: API基础URL，如果不提供则使用配置文件中的值
            **kwargs: 其他参数
            
        Returns:
            用于embedding的OpenAILike模型实例
        """
        # 使用配置文件中的默认值
        if model_name is None:
            model_name = settings.EMBEDDING_MODEL_NAME

        # 生成模型ID
        model_id = model_name

        # 检查模型是否已存在
        if model_id in self.models:
            return self.models[model_id]

        # 使用配置文件中的默认值
        if api_key is None:
            api_key = settings.LLM_API_KEY

        if base_url is None:
            base_url = settings.LLM_BASE_URL

        # 创建模型实例
        model = OpenAIEmbedder(
            id=model_name,
            api_key=api_key,
            base_url=base_url,
            **kwargs
        )

        # 存储模型实例
        self.models[model_id] = model

        return model

    def get_model(self, model_id: str) -> Any:
        """获取模型实例
        
        Args:
            model_id: 模型ID
            
        Returns:
            模型实例
        """
        if model_id not in self.models:
            raise ValueError(f"Model {model_id} not found")
        return self.models[model_id]

    def list_models(self) -> Dict[str, Any]:
        """列出所有模型实例
        
        Returns:
            模型实例字典
        """
        return self.models

    def remove_model(self, model_id: str):
        """移除模型实例
        
        Args:
            model_id: 模型ID
        """
        if model_id in self.models:
            del self.models[model_id]

    def get_default_model(self, **kwargs) -> Model:
        return self.create_openai_like_model(
            model_name=settings.LLM_MODEL_NAME,
            base_url=settings.LLM_BASE_URL,
            api_key=settings.LLM_API_KEY,
            **kwargs
        )


# 创建全局模型工厂实例
model_factory = ModelFactory()
