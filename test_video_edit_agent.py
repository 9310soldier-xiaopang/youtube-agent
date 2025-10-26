"""
测试Video Edit Agent

测试视频剪辑功能：
1. 提取关键片段
2. 拼接成完整短视频
3. 调整为竖屏（9:16）
4. 嵌入字幕
"""

import asyncio
import os
import json
import logging
import sys

# 确保可以导入agents模块
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from agents.video_edit_simple import VideoEditAgent

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

async def test_video_edit_agent():
    print("================================================================================")
    print("🧪 测试Video Edit Agent - 视频剪辑")
    print("================================================================================")
    
    # 模拟一个state
    mock_video_id = "cZsHLYAx8Zc"
    mock_title = "Long Term Memory + RAG + MCP + LangGraph = The Key To Powerful Agentic AI"
    mock_video_dir = f"downloads/AI_Agent/{mock_video_id}-Long Term Memory + RAG + MCP + LangGraph = The Key To Powerful Agentic AI"
    mock_video_file = os.path.join(mock_video_dir, f"{mock_video_id}.mp4")
    mock_summary_file = os.path.join(mock_video_dir, f"{mock_video_id}_summary.json")
    
    # 检查文件是否存在
    if not os.path.exists(mock_video_file):
        print(f"❌ 错误: 视频文件不存在: {mock_video_file}")
        print("请先运行Download Agent下载视频。")
        return
    
    if not os.path.exists(mock_summary_file):
        print(f"❌ 错误: Summary文件不存在: {mock_summary_file}")
        print("请先运行Summary Agent生成脚本。")
        return
    
    # 读取summary数据
    with open(mock_summary_file, 'r', encoding='utf-8') as f:
        summary_output = json.load(f)
    
    print(f"\n✅ 找到视频文件: {mock_video_file}")
    print(f"✅ 找到Summary文件: {mock_summary_file}")
    
    # 模拟state
    mock_state = {
        "selected_videos": [
            {
                "video_id": mock_video_id,
                "title": mock_title,
                "video_file": mock_video_file,
                "summary": summary_output,
                "description": "This video explains how to build powerful AI agents using LangGraph, MCP, RAG, and long-term memory.",
                "duration": 720
            }
        ],
        "logs": []
    }
    
    # 初始化Video Edit Agent
    video_edit_agent_instance = VideoEditAgent()
    
    # 执行剪辑
    updated_state = await video_edit_agent_instance.execute(mock_state)
    
    print("\n================================================================================")
    print("📊 测试结果")
    print("================================================================================")
    
    if updated_state["selected_videos"][0].get("edited_video_file"):
        edited_file = updated_state["selected_videos"][0]["edited_video_file"]
        print(f"✅ 视频剪辑成功！")
        print(f"   输出文件: {edited_file}")
        
        # 检查文件大小
        if os.path.exists(edited_file):
            file_size = os.path.getsize(edited_file) / (1024 * 1024)  # MB
            print(f"   文件大小: {file_size:.2f} MB")
        
        print("\n📝 提示：可以使用以下命令播放视频：")
        print(f"   open \"{edited_file}\"")
        print(f"   或")
        print(f"   vlc \"{edited_file}\"")
    else:
        print("❌ 视频剪辑失败。")
        if "error_messages" in updated_state:
            for error in updated_state["error_messages"]:
                print(f"   错误: {error}")
    
    print("\n================================================================================")
    print("✅ 测试完成！")
    print("================================================================================")

if __name__ == "__main__":
    asyncio.run(test_video_edit_agent())

