from typing import Dict, Any, List, Optional
import logging
from agno.skills.skill import Skill
import json
import os

# 配置日志
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


class GlobalSkillRegistry:
    """全局技能注册表，管理所有可用的技能"""
    
    def __init__(self):
        """初始化技能注册表"""
        self.skills: Dict[str, Skill] = {}
        self.skills_metadata: Dict[str, Dict[str, Any]] = {}
    
    def register_skill(self, skill_id: str, skill: Skill, metadata: Optional[Dict[str, Any]] = None):
        """注册技能"""
        self.skills[skill_id] = skill
        if metadata:
            self.skills_metadata[skill_id] = metadata
        else:
            self.skills_metadata[skill_id] = {
                "id": skill_id,
                "name": getattr(skill, "name", skill_id),
                "description": getattr(skill, "description", "No description provided"),
                "version": getattr(skill, "version", "1.0.0")
            }
    
    def get_skill(self, skill_id: str) -> Skill:
        """获取技能"""
        if skill_id not in self.skills:
            raise ValueError(f"Skill {skill_id} not found")
        return self.skills[skill_id]
    
    def get_skill_metadata(self, skill_id: str) -> Dict[str, Any]:
        """获取技能元数据"""
        if skill_id not in self.skills_metadata:
            raise ValueError(f"Skill {skill_id} not found")
        return self.skills_metadata[skill_id]
    
    def list_skills(self) -> List[str]:
        """列出所有技能ID"""
        return list(self.skills.keys())
    
    def list_skills_with_metadata(self) -> List[Dict[str, Any]]:
        """列出所有技能及其元数据"""
        return list(self.skills_metadata.values())
    
    def unregister_skill(self, skill_id: str):
        """注销技能"""
        if skill_id in self.skills:
            del self.skills[skill_id]
        if skill_id in self.skills_metadata:
            del self.skills_metadata[skill_id]
    
    def load_skills_from_directory(self, directory: str):
        """从目录加载技能"""
        if not os.path.exists(directory):
            return
        
        # 遍历目录下的子目录
        for skill_dir in os.listdir(directory):
            skill_path = os.path.join(directory, skill_dir)
            if os.path.isdir(skill_path):
                # 检查是否存在SKILL.md文件
                skill_md_path = os.path.join(skill_path, "SKILL.md")
                if os.path.exists(skill_md_path):
                    try:
                        # 动态导入技能模块
                        module = __import__(f"src.archer.skills.{skill_dir}", fromlist=["*"])
                        # 查找技能类
                        for name in dir(module):
                            obj = getattr(module, name)
                            if isinstance(obj, type) and issubclass(obj, Skill) and obj != Skill:
                                # 创建技能实例
                                skill_instance = obj()
                                # 注册技能
                                self.register_skill(skill_dir, skill_instance)
                                break
                    except Exception as e:
                        logger.error(f"Error loading skill {skill_dir}: {e}")
    
    def save_skills_metadata(self, file_path: str):
        """保存技能元数据到文件"""
        with open(file_path, "w") as f:
            json.dump(self.skills_metadata, f, indent=2)
    
    def load_skills_metadata(self, file_path: str):
        """从文件加载技能元数据"""
        if not os.path.exists(file_path):
            return
        
        with open(file_path, "r") as f:
            self.skills_metadata = json.load(f)


# 创建全局技能注册表实例
global_skill_registry = GlobalSkillRegistry()
