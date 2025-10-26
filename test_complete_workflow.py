"""
完整工作流测试

测试流程：
Summary Agent → Video Edit Agent → TTS Agent → Final Merge Agent

最终输出：
- 完整的短视频（画面+字幕+AI配音）
"""

import asyncio
import os
import json
import logging
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from agents.summary import SummaryAgent
from agents.video_edit_simple import VideoEditAgent
from agents.tts_tencent_ssml import TencentTTSAgent  # 🔥 腾讯云TTS（SSML版）
from agents.final_merge import FinalMergeAgent

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

async def test_complete_workflow():
    print("="*100)
    print("🧪 测试完整工作流 - Summary → VideoEdit → TTS → FinalMerge")
    print("="*100)
    
    # 模拟state
    mock_video_id = "cZsHLYAx8Zc"
    mock_title = "Long Term Memory + RAG + MCP + LangGraph = The Key To Powerful Agentic AI"
    mock_video_dir = f"downloads/AI_Agent/{mock_video_id}-Long Term Memory + RAG + MCP + LangGraph = The Key To Powerful Agentic AI"
    
    # 检查文件
    mock_video_file = os.path.join(mock_video_dir, f"{mock_video_id}.mp4")
    mock_summary_file = os.path.join(mock_video_dir, f"{mock_video_id}_summary.json")
    mock_edited_file = os.path.join(mock_video_dir, f"{mock_video_id}_edited.mp4")
    
    if not os.path.exists(mock_video_file):
        print(f"❌ 原视频不存在: {mock_video_file}")
        return
    
    if not os.path.exists(mock_summary_file):
        print(f"❌ Summary文件不存在: {mock_summary_file}")
        return
    
    # 读取summary
    with open(mock_summary_file, 'r', encoding='utf-8') as f:
        summary_output = json.load(f)
    
    print(f"\n✅ 找到原视频: {mock_video_file}")
    print(f"✅ 找到Summary: {mock_summary_file}")
    
    # 初始化state
    mock_state = {
        "selected_videos": [
            {
                "video_id": mock_video_id,
                "title": mock_title,
                "video_file": mock_video_file,
                "summary_output": summary_output,  # 🔥 TencentTTSAgent期望summary_output字段
                "description": "",
                "duration": 720
            }
        ],
        "logs": []
    }
    
    # Step 1: Video Edit Agent（如果还没剪辑）
    if not os.path.exists(mock_edited_file):
        print("\n" + "="*100)
        print("📹 Step 1: Video Edit Agent - 剪辑视频")
        print("="*100)
        video_edit_agent = VideoEditAgent()
        mock_state = await video_edit_agent.execute(mock_state)
    else:
        print(f"\n✅ 剪辑视频已存在，跳过: {mock_edited_file}")
        mock_state["selected_videos"][0]["edited_video_file"] = mock_edited_file
    
    # Step 2: TTS Agent - 生成AI配音
    print("\n" + "="*100)
    print("🎤 Step 2: TTS Agent - 生成AI配音")
    print("="*100)
    tts_agent = TencentTTSAgent()  # 🔥 使用腾讯云TTS（SSML版，语速-1）
    mock_state = await tts_agent.execute(mock_state)
    
    # Step 3: Final Merge Agent - 合成最终视频
    print("\n" + "="*100)
    print("🎬 Step 3: Final Merge Agent - 合成最终视频")
    print("="*100)
    final_merge_agent = FinalMergeAgent()
    mock_state = await final_merge_agent.execute(mock_state)
    
    # 结果
    print("\n" + "="*100)
    print("🎉 完整工作流测试结果")
    print("="*100)
    
    if mock_state["selected_videos"][0].get("final_video_file"):
        final_video = mock_state["selected_videos"][0]["final_video_file"]
        print(f"✅ 最终视频生成成功！")
        print(f"\n📄 文件信息：")
        print(f"   原视频:   {mock_video_file}")
        print(f"   剪辑视频: {mock_state['selected_videos'][0].get('edited_video_file')}")
        print(f"   配音音频: {mock_state['selected_videos'][0].get('narration_audio_file')}")
        print(f"   最终视频: {final_video}")
        
        # 文件大小
        if os.path.exists(final_video):
            file_size = os.path.getsize(final_video) / (1024 * 1024)
            print(f"\n📊 最终视频：")
            print(f"   文件大小: {file_size:.2f} MB")
            print(f"   ✅ 包含：画面 + 字幕 + AI配音")
        
        print(f"\n📝 播放命令：")
        print(f"   open \"{final_video}\"")
        print(f"   或")
        print(f"   vlc \"{final_video}\"")
    else:
        print("❌ 最终视频生成失败")
        if "error_messages" in mock_state:
            for error in mock_state["error_messages"]:
                print(f"   错误: {error}")
    
    print("\n" + "="*100)
    print("✅ 测试完成！")
    print("="*100)

if __name__ == "__main__":
    asyncio.run(test_complete_workflow())

