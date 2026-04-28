"""
Leader Agent 使用示例
"""
import asyncio
from archer.agents import LeaderTeam


# ===== 示例 1: 基本使用 =====
def example_1_basic_usage():
    """基本使用示例"""
    print("\n" + "="*60)
    print("示例 1: 基本使用")
    print("="*60)
    
    # 创建 Agent
    agent = LeaderTeam()
    
    # 同步执行
    response = agent.run("你好，请介绍一下你自己")
    print(f"响应：{response}")
    
    # 或者使用便捷函数
    from archer.agents import build_leader_team
    agent2 = build_leader_team()
    response2 = agent2.run("你好")
    print(f"响应 2: {response2}")


# ===== 示例 2: 异步执行 =====
async def example_2_async_execution():
    """异步执行示例"""
    print("\n" + "="*60)
    print("示例 2: 异步执行")
    print("="*60)
    
    agent = LeaderTeam()
    
    # 异步执行
    response = await agent.arun("Python 是什么编程语言？")
    print(f"异步响应：{response}")
    
    # 并发执行多个请求
    tasks = [
        agent.arun("问题 1"),
        agent.arun("问题 2"),
        agent.arun("问题 3")
    ]
    results = await asyncio.gather(*tasks)
    print(f"并发结果数量：{len(results)}")


# ===== 示例 3: 同步流式输出 =====
def example_3_sync_streaming():
    """同步流式输出示例"""
    print("\n" + "="*60)
    print("示例 3: 同步流式输出")
    print("="*60)
    
    agent = LeaderTeam()
    
    # 流式输出
    for chunk in agent.run_stream("请写一首关于春天的诗"):
        if chunk.startswith('data: '):
            import json
            data = json.loads(chunk[6:])
            
            if data.get('type') == 'content':
                print(data['content'], end='', flush=True)
            elif data.get('type') == 'status':
                print(f"\n[{data.get('status')}]")
            elif data.get('type') == 'end':
                print(f"\n[{data.get('status')}]")


# ===== 示例 4: 异步流式输出 =====
async def example_4_async_streaming():
    """异步流式输出示例"""
    print("\n" + "="*60)
    print("示例 4: 异步流式输出")
    print("="*60)
    
    agent = LeaderTeam()
    
    # 异步流式输出
    async for chunk in agent.arun_stream("用三句话解释人工智能"):
        if chunk.startswith('data: '):
            import json
            data = json.loads(chunk[6:])
            
            if data.get('type') == 'content':
                print(data['content'], end='', flush=True)
            elif data.get('type') == 'status':
                print(f"\n[{data.get('status')}]")
            elif data.get('type') == 'end':
                print(f"\n[{data.get('status')}]")


# ===== 示例 5: 对话历史管理 =====
def example_5_conversation_history():
    """对话历史管理示例"""
    print("\n" + "="*60)
    print("示例 5: 对话历史管理")
    print("="*60)
    
    agent = LeaderTeam()
    
    # 多轮对话
    agent.run("你好")
    agent.run("今天天气如何？")
    agent.run("谢谢")
    
    # 查看历史
    history = agent.get_history()
    print(f"对话历史数量：{len(history)}")
    print(f"历史记录：{history}")
    
    # 清空历史
    agent.clear_history()
    print(f"清空后历史数量：{len(agent.get_history())}")


# ===== 示例 6: 自定义配置 =====
def example_6_custom_config():
    """自定义配置示例"""
    print("\n" + "="*60)
    print("示例 6: 自定义配置")
    print("="*60)
    
    # 自定义指令
    conf = {
        'instructions': "你是一位专业的 Python 开发者，擅长编写简洁高效的代码。",
        'markdown': True
    }
    
    agent = LeaderTeam(conf=conf)
    response = agent.run("如何用 Python 实现快速排序？")
    print(f"自定义配置响应：{response[:200]}...")


# ===== 示例 7: FastAPI 集成 =====
async def example_7_fastapi_integration():
    """FastAPI 集成示例"""
    print("\n" + "="*60)
    print("示例 7: FastAPI 集成")
    print("="*60)
    
    from fastapi.responses import StreamingResponse
    
    agent = LeaderTeam()
    
    # 在 FastAPI 中使用
    async def generate():
        async for chunk in agent.arun_stream("你好"):
            yield chunk
    
    # 返回 StreamingResponse
    # return StreamingResponse(generate(), media_type="text/event-stream")
    
    print("FastAPI 流式响应示例（注释掉的代码）")


# ===== 主函数 =====
async def main():
    """运行所有示例"""
    print("\n" + "="*80)
    print("Leader Agent 使用示例大全")
    print("="*80)
    
    # 示例 1
    example_1_basic_usage()
    
    # 示例 2
    await example_2_async_execution()
    
    # 示例 3
    example_3_sync_streaming()
    
    # 示例 4
    await example_4_async_streaming()
    
    # 示例 5
    example_5_conversation_history()
    
    # 示例 6
    example_6_custom_config()
    
    # 示例 7
    await example_7_fastapi_integration()
    
    print("\n" + "="*80)
    print("✅ 所有示例运行完成!")
    print("="*80 + "\n")


if __name__ == "__main__":
    asyncio.run(main())
