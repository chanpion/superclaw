"""
Skills 管理 API - 实现技能的 CRUD 操作和数据库存储
符合 Claude Code Skills 标准
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from datetime import datetime
import logging

from src.archer.models.database import get_db_session
from sqlalchemy.orm import Session
from src.archer.models.db_models import SkillConfig
from src.archer.skills import SkillRepository

# 配置日志
logger = logging.getLogger(__name__)

router = APIRouter()


# ============== Schema 定义 ==============

class SkillCreate(BaseModel):
    """创建 Skill 的请求模型"""
    skill_id: str
    name: str
    description: str
    version: Optional[str] = "1.0.0"
    module_path: str
    class_name: Optional[str] = None
    metadata_json: Optional[Dict[str, Any]] = None
    status: Optional[str] = "active"


class SkillUpdate(BaseModel):
    """更新 Skill 的请求模型"""
    name: Optional[str] = None
    description: Optional[str] = None
    version: Optional[str] = None
    module_path: Optional[str] = None
    class_name: Optional[str] = None
    metadata_json: Optional[Dict[str, Any]] = None
    status: Optional[str] = None


class SkillResponse(BaseModel):
    """Skill 响应模型"""
    id: int
    skill_id: str
    name: str
    description: str
    version: str
    module_path: str
    class_name: Optional[str] = None
    metadata_json: Optional[Dict[str, Any]] = None
    status: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


# ============== 辅助函数 ==============

def get_skill_repository(db: Session = Depends(get_db_session)) -> SkillRepository:
    """获取 Skill Repository"""
    return SkillRepository(db)


# ============== API 接口 ==============

@router.post("/skills", response_model=SkillResponse, summary="创建 Skill")
async def create_skill(
    skill_data: SkillCreate,
    skill_repo: SkillRepository = Depends(get_skill_repository)
):
    """
    创建一个新的 Skill
    
    - **skill_id**: Skill 唯一标识（必需）
    - **name**: Skill 名称（必需）
    - **description**: Skill 描述（必需）
    - **version**: Skill 版本，默认 "1.0.0"
    - **module_path**: 模块路径（必需）
    - **class_name**: 类名（可选）
    - **metadata_json**: 元数据（JSON 对象，符合 Claude Code Skills 标准）
    - **status**: Skill 状态，默认 "active"
    """
    try:
        # 检查 Skill 是否已存在
        existing = skill_repo.get(skill_data.skill_id)
        if existing:
            raise HTTPException(status_code=400, detail=f"Skill {skill_data.skill_id} 已存在")
        
        # 准备数据库模型数据
        db_skill_data = {
            "skill_id": skill_data.skill_id,
            "name": skill_data.name,
            "description": skill_data.description,
            "version": skill_data.version,
            "module_path": skill_data.module_path,
            "class_name": skill_data.class_name,
            "metadata_json": skill_data.metadata_json,
            "status": skill_data.status
        }
        
        # 创建 Skill
        db_skill = skill_repo.create(db_skill_data)
        
        logger.info(f"创建 Skill 成功 | id: {skill_data.skill_id}, name: {skill_data.name}")
        
        return db_skill
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"创建 Skill 失败：{str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"创建失败：{str(e)}")


@router.get("/skills", response_model=List[SkillResponse], summary="获取所有 Skills")
async def list_skills(
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    skill_repo: SkillRepository = Depends(get_skill_repository)
):
    """
    获取所有 Skills 列表
    
    - **skip**: 跳过数量，用于分页
    - **limit**: 返回数量限制，默认 100
    - **status**: 按状态筛选
    """
    try:
        skills = skill_repo.list_all(skip=skip, limit=limit)
        
        # 状态筛选
        if status:
            skills = [s for s in skills if s.status == status]
        
        return skills
        
    except Exception as e:
        logger.error(f"获取 Skills 列表失败：{str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取失败：{str(e)}")


@router.get("/skills/{skill_id}", response_model=SkillResponse, summary="获取单个 Skill")
async def get_skill(
    skill_id: str,
    skill_repo: SkillRepository = Depends(get_skill_repository)
):
    """
    根据 ID 获取 Skill 详细信息
    """
    try:
        skill = skill_repo.get(skill_id)
        
        if not skill:
            raise HTTPException(status_code=404, detail=f"Skill {skill_id} 不存在")
        
        return skill
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取 Skill 失败：{str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取失败：{str(e)}")


@router.put("/skills/{skill_id}", response_model=SkillResponse, summary="更新 Skill")
async def update_skill(
    skill_id: str,
    skill_data: SkillUpdate,
    skill_repo: SkillRepository = Depends(get_skill_repository)
):
    """
    更新 Skill 信息
    
    - **name**: 新名称（可选）
    - **description**: 新描述（可选）
    - **version**: 新版本（可选）
    - **module_path**: 新模块路径（可选）
    - **class_name**: 新类名（可选）
    - **metadata_json**: 新元数据（可选）
    - **status**: 新状态（可选）
    """
    try:
        # 检查 Skill 是否存在
        existing_skill = skill_repo.get(skill_id)
        if not existing_skill:
            raise HTTPException(status_code=404, detail=f"Skill {skill_id} 不存在")
        
        # 准备更新数据
        update_data = {}
        if skill_data.name is not None:
            update_data["name"] = skill_data.name
        if skill_data.description is not None:
            update_data["description"] = skill_data.description
        if skill_data.version is not None:
            update_data["version"] = skill_data.version
        if skill_data.module_path is not None:
            update_data["module_path"] = skill_data.module_path
        if skill_data.class_name is not None:
            update_data["class_name"] = skill_data.class_name
        if skill_data.metadata_json is not None:
            update_data["metadata_json"] = skill_data.metadata_json
        if skill_data.status is not None:
            update_data["status"] = skill_data.status
        
        # 更新 Skill
        db_skill = skill_repo.update(skill_id, update_data)
        
        logger.info(f"更新 Skill 成功 | id: {skill_id}")
        
        return db_skill
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新 Skill 失败：{str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"更新失败：{str(e)}")


@router.delete("/skills/{skill_id}", summary="删除 Skill")
async def delete_skill(
    skill_id: str,
    skill_repo: SkillRepository = Depends(get_skill_repository)
):
    """
    删除 Skill
    """
    try:
        # 检查 Skill 是否存在
        existing_skill = skill_repo.get(skill_id)
        if not existing_skill:
            raise HTTPException(status_code=404, detail=f"Skill {skill_id} 不存在")
        
        # 删除 Skill
        skill_repo.delete(skill_id)
        
        logger.info(f"删除 Skill 成功 | id: {skill_id}")
        
        return {"message": f"Skill {skill_id} 已删除"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除 Skill 失败：{str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"删除失败：{str(e)}")


@router.post("/skills/{skill_id}/enable", summary="启用 Skill")
async def enable_skill(
    skill_id: str,
    skill_repo: SkillRepository = Depends(get_skill_repository)
):
    """
    启用 Skill
    """
    try:
        skill = skill_repo.get(skill_id)
        if not skill:
            raise HTTPException(status_code=404, detail=f"Skill {skill_id} 不存在")
        
        update_data = {"status": "active"}
        db_skill = skill_repo.update(skill_id, update_data)
        
        logger.info(f"启用 Skill | id: {skill_id}")
        
        return {"message": f"Skill {skill_id} 已启用"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"启用 Skill 失败：{str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"启用失败：{str(e)}")


@router.post("/skills/{skill_id}/disable", summary="禁用 Skill")
async def disable_skill(
    skill_id: str,
    skill_repo: SkillRepository = Depends(get_skill_repository)
):
    """
    禁用 Skill
    """
    try:
        skill = skill_repo.get(skill_id)
        if not skill:
            raise HTTPException(status_code=404, detail=f"Skill {skill_id} 不存在")
        
        update_data = {"status": "inactive"}
        db_skill = skill_repo.update(skill_id, update_data)
        
        logger.info(f"禁用 Skill | id: {skill_id}")
        
        return {"message": f"Skill {skill_id} 已禁用"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"禁用 Skill 失败：{str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"禁用失败：{str(e)}")
