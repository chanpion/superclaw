"""
流式聊天 API - 使用 Agno Agent 调用大模型服务
"""
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any, AsyncGenerator, List
from datetime import datetime
import asyncio
import json
import logging
import uuid

# archer 模块已在 main.py 中添加到 Python 路径
from archer.agents import LeaderTeam, build_leader_team

# 配置日志
logger = logging.getLogger(__name__)

router = APIRouter()


class ChatRequest(BaseModel):
    """聊天请求模型"""
    model_config = {"protected_namespaces": ()}

    message: str
    session_id: Optional[str] = None
    user_id: Optional[str] = None
    stream: Optional[bool] = True  # 默认启用流式
    model_name: Optional[str] = "gpt-3.5-turbo"  # 模型名称
    system_prompt: Optional[str] = None  # 系统提示词
    context: Optional[Dict[str, Any]] = None


async def generate_streaming_response(leader_team: LeaderTeam, message: str, session_id: Optional[str] = None, 
                                     user_id: Optional[str] = None) -> AsyncGenerator[str, None]:
    """
    生成流式响应（Agno 自动管理历史）
    
    Args:
        leader_team: LeaderTeam 实例
        message: 用户消息
        session_id: 会话 ID
        user_id: 用户 ID
        
    Yields:
        SSE 格式的数据块
    """
    try:
        # 使用 LeaderTeam 的异步流式方法，传递会话参数
        # Agno 会自动保存会话历史到 storage
        async for chunk in leader_team.arun_stream(message, session_id=session_id, user_id=user_id):
            yield chunk

    except Exception as e:
        logger.error(f"流式响应生成错误：{str(e)}", exc_info=True)
        error_data = {
            "type": "error",
            "error": str(e)
        }
        yield f"data: {json.dumps(error_data)}\n\n"


@router.post("/chat")
async def chat(request: ChatRequest):
    """
    聊天接口（支持流式）- 使用 Agno 记忆系统
    
    Args:
        request: 聊天请求
        
    Returns:
        流式响应或普通响应
    """
    try:
        logger.info(f"收到聊天请求 | user_id: {request.user_id}, session_id: {request.session_id}")
        logger.info(f"消息内容：{request.message[:100]}...")

        # 如果没有提供 session_id，自动生成
        session_id = request.session_id or str(uuid.uuid4())

        # 创建 LeaderTeam（Agno 会自动管理会话历史）
        leader_team = build_leader_team(
            conf={
                'name': "Chat Team",
                'instructions': request.system_prompt or "你是一个有帮助的 AI 助手。",
                'markdown': True
            }
        )

        # 如果启用流式
        if request.stream:
            return StreamingResponse(
                generate_streaming_response(leader_team, request.message, session_id, request.user_id),
                media_type="text/event-stream",
                headers={
                    "Cache-Control": "no-cache",
                    "Connection": "keep-alive",
                    "X-Session-ID": session_id,
                    "X-User-ID": request.user_id or ""
                }
            )
        else:
            # 非流式模式，直接返回完整响应（Agno 自动保存历史）
            content = await leader_team.arun(
                request.message,
                session_id=session_id,
                user_id=request.user_id
            )

            return {
                "status": "success",
                "message": content,
                "model": request.model_name,
                "session_id": session_id
            }

    except Exception as e:
        logger.error(f"聊天处理错误：{str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"聊天处理失败：{str(e)}"
        )


@router.post("/chat/completions")
async def chat_completions(request: ChatRequest):
    """
    聊天完成接口（OpenAI 兼容格式）
    
    Args:
        request: 聊天请求
        
    Returns:
        OpenAI 格式的响应
    """
    try:
        # 创建 LeaderTeam
        leader_team = build_leader_team(
            conf={
                'name': "Chat Team",
                'instructions': request.system_prompt or "你是一个有帮助的 AI 助手。",
                'markdown': True
            }
        )

        # 获取响应
        content = await leader_team.arun(request.message)

        # 返回 OpenAI 格式
        return {
            "id": f"chatcmpl-{request.session_id or 'default'}",
            "object": "chat.completion",
            "created": int(asyncio.get_event_loop().time()),
            "model": request.model_name,
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": content
                    },
                    "finish_reason": "stop"
                }
            ],
            "usage": {
                "prompt_tokens": 0,  # 实际使用时需要计算
                "completion_tokens": 0,
                "total_tokens": 0
            }
        }

    except Exception as e:
        logger.error(f"聊天完成接口错误：{str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"聊天完成失败：{str(e)}"
        )


# ===== 对话历史管理 API（使用 Agno 记忆系统）=====

@router.get("/history/{session_id}", summary="获取会话历史")
async def get_chat_history(session_id: str):
    """
    获取指定会话的对话历史（从 Agno Storage）
    
    - **session_id**: 会话 ID
    """
    try:
        # 创建 LeaderTeam 以访问 storage
        leader_team = build_leader_team()
        
        # 从 Agno storage 中获取历史
        messages = leader_team.get_agno_session_history(session_id)
        
        if messages is None:
            raise HTTPException(status_code=404, detail=f"会话 {session_id} 不存在")
        
        return {
            "session_id": session_id,
            "messages": messages,
            "total_count": len(messages)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取对话历史失败：{str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取失败：{str(e)}")


@router.get("/sessions", summary="获取会话列表")
async def list_sessions(user_id: Optional[str] = None):
    """
    获取会话列表（从 Agno Storage）
    
    - **user_id**: 用户 ID（可选，用于过滤）
    """
    try:
        # 创建 LeaderTeam 以访问 storage
        leader_team = build_leader_team()
        
        # 获取所有会话
        sessions = leader_team.get_all_sessions(user_id=user_id)
        
        return sessions
        
    except Exception as e:
        logger.error(f"获取会话列表失败：{str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取失败：{str(e)}")


@router.delete("/history/{session_id}", summary="删除会话历史")
async def delete_chat_history(session_id: str):
    """
    删除指定会话的所有历史记录（从 Agno Storage）
    
    - **session_id**: 会话 ID
    """
    try:
        # 创建 LeaderTeam 以访问 storage
        leader_team = build_leader_team()
        
        # 删除会话
        success = leader_team.delete_session(session_id)
        
        if not success:
            raise HTTPException(status_code=404, detail=f"会话 {session_id} 不存在或删除失败")
        
        return {"message": f"会话 {session_id} 的历史记录已删除"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除会话历史失败：{str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"删除失败：{str(e)}")
