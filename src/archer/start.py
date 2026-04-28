#!/usr/bin/env python3
"""
启动脚本 - 添加 src 到 Python 路径并启动 FastAPI 应用
"""
import sys
from pathlib import Path

# 获取当前文件所在目录（archer）
current_dir = Path(__file__).resolve().parent

# 添加当前目录到 Python 路径（这样可以直接 import archer）
sys.path.insert(0, str(current_dir))

print(f"✓ 添加路径：{current_dir}")
print(f"Python 路径:")
for path in sys.path[:5]:
    print(f"  - {path}")
print()

# 启动 uvicorn
import uvicorn
from archer.main import app

if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
