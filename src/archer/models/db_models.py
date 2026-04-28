"""
数据库模型 - Skill, Tool
"""
from typing import Optional
from datetime import datetime
from sqlmodel import SQLModel, Field
from sqlalchemy import JSON as SA_JSON


# ============== Skill 模型 ==============
class SkillConfig(SQLModel, table=True):
    """Skill 配置数据库表"""
    __tablename__ = "skills"

    id: Optional[int] = Field(default=None, primary_key=True)
    skill_id: str = Field(..., description="Skill ID", max_length=100)
    name: str = Field(..., description="Skill 名称", max_length=100)
    description: str = Field(..., description="Skill 描述")
    version: str = Field(default="1.0.0", description="Skill 版本", max_length=20)
    module_path: str = Field(..., description="模块路径", max_length=200)
    class_name: Optional[str] = Field(None, description="类名", max_length=100)
    metadata_json: Optional[str] = Field(
        default=None,
        description="Skill 元数据 (JSON 字符串)",
        sa_column_kwargs={"sa_type": SA_JSON, "nullable": True}
    )
    status: str = Field(default="active", description="Skill 状态", max_length=20)
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="更新时间")


# ============== Tool 模型 ==============
class ToolBase(SQLModel):
    """Tool 基础模型"""
    tool_id: str = Field(..., description="Tool ID", max_length=100)
    name: str = Field(..., description="Tool 名称", max_length=100)
    description: str = Field(..., description="Tool 描述")
    module_path: str = Field(..., description="模块路径", max_length=200)
    function_name: str = Field(..., description="函数名", max_length=100)
    parameters: Optional[str] = Field(
        default=None,
        description="参数定义 (JSON 字符串)",
        sa_column_kwargs={"sa_type": SA_JSON, "nullable": True}
    )
    return_type: Optional[str] = Field(None, description="返回类型", max_length=100)
    metadata_json: Optional[str] = Field(
        default=None,
        description="Tool 元数据 (JSON 字符串)",
        sa_column_kwargs={"sa_type": SA_JSON, "nullable": True}
    )
    status: str = Field(default="active", description="Tool 状态", max_length=20)


class Tool(ToolBase, table=True):
    """Tool 数据库表"""
    __tablename__ = "tools"

    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="更新时间")
