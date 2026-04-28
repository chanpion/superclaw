"""
Agent 模块 - 提供各种智能体实现
"""
from .agent_entity import AgentConf
from .agent_repository import AgentRepository
from .leader.leader_team import build_leader_team, LeaderTeam
from .subagent import SubagentConfig, SubagentStatus, SubagentResult
from .subagent_registry import (
    SubagentRegistry,
    get_subagent_config,
    list_subagents,
    get_subagent_names,
    get_available_subagent_names,
    register_subagent,
    unregister_subagent,
)

__all__ = [
    # Agent 配置
    "AgentConf",
    # Agent 仓库
    "AgentRepository",
    # Leader Team
    "LeaderTeam",
    "build_leader_team",
    # SubAgent 相关
    "SubagentConfig",
    "SubagentStatus",
    "SubagentResult",
    "SubagentRegistry",
    "get_subagent_config",
    "list_subagents",
    "get_subagent_names",
    "get_available_subagent_names",
    "register_subagent",
    "unregister_subagent",
]
