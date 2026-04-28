"""
Skill Repository - Skill 实体数据访问层
"""
from typing import Optional, List, Dict, Any
from sqlmodel import Session, select
import logging

from ..models.db_models import SkillConfig

logger = logging.getLogger(__name__)


class SkillRepository:
    """Skill 数据仓库"""
    
    def __init__(self, session: Session):
        self.session = session
    
    def create(self, skill_data: Dict[str, Any]) -> SkillConfig:
        """创建 Skill"""
        db_skill = SkillConfig(**skill_data)
        self.session.add(db_skill)
        self.session.commit()
        self.session.refresh(db_skill)
        logger.info(f"Skill 创建成功 | id: {skill_data['skill_id']}, name: {skill_data['name']}")
        return db_skill
    
    def get(self, skill_id: str) -> Optional[SkillConfig]:
        """获取 Skill"""
        statement = select(SkillConfig).where(SkillConfig.skill_id == skill_id)
        result = self.session.exec(statement)
        return result.first()
    
    def update(self, skill_id: str, skill_data: Dict[str, Any]) -> Optional[SkillConfig]:
        """更新 Skill"""
        db_skill = self.get(skill_id)
        if not db_skill:
            return None
        
        for key, value in skill_data.items():
            if key != 'skill_id':  # skill_id 不可修改
                setattr(db_skill, key, value)
        
        self.session.add(db_skill)
        self.session.commit()
        self.session.refresh(db_skill)
        logger.info(f"Skill 更新成功 | id: {skill_id}")
        return db_skill
    
    def delete(self, skill_id: str) -> bool:
        """删除 Skill"""
        db_skill = self.get(skill_id)
        if not db_skill:
            return False
        
        self.session.delete(db_skill)
        self.session.commit()
        logger.info(f"Skill 删除成功 | id: {skill_id}")
        return True
    
    def list_all(self, skip: int = 0, limit: int = 100) -> List[SkillConfig]:
        """列出所有 Skills"""
        statement = select(SkillConfig).offset(skip).limit(limit)
        results = self.session.exec(statement)
        return results.all()
    
    def exists(self, skill_id: str) -> bool:
        """检查 Skill 是否存在"""
        return self.get(skill_id) is not None
