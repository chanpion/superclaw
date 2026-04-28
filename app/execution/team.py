from typing import Dict, Any, List, Optional
from app.execution.engine import execution_engine


class TeamManager:
    """团队管理器，用于管理团队的执行"""
    
    def __init__(self):
        """初始化团队管理器"""
        self.teams: Dict[str, Dict[str, Any]] = {}
    
    def create_team(self, team_id: str, team_def: Dict[str, Any]) -> Dict[str, Any]:
        """创建团队"""
        self.teams[team_id] = team_def
        return {
            "status": "success",
            "team_id": team_id
        }
    
    def get_team(self, team_id: str) -> Dict[str, Any]:
        """获取团队"""
        if team_id not in self.teams:
            raise ValueError(f"Team {team_id} not found")
        return self.teams[team_id]
    
    def execute_team(self, team_id: str, task: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """执行团队任务"""
        if team_id not in self.teams:
            raise ValueError(f"Team {team_id} not found")
        
        team = self.teams[team_id]
        return execution_engine.execute_team(team, task, context)
    
    def list_teams(self) -> List[str]:
        """列出所有团队ID"""
        return list(self.teams.keys())
    
    def update_team(self, team_id: str, team_def: Dict[str, Any]) -> Dict[str, Any]:
        """更新团队"""
        if team_id not in self.teams:
            raise ValueError(f"Team {team_id} not found")
        
        self.teams[team_id] = team_def
        return {
            "status": "success",
            "team_id": team_id
        }
    
    def delete_team(self, team_id: str) -> Dict[str, Any]:
        """删除团队"""
        if team_id in self.teams:
            del self.teams[team_id]
        return {
            "status": "success",
            "team_id": team_id
        }


# 创建全局团队管理器实例
team_manager = TeamManager()
