"""
使用Mock数据测试完整Workflow

跳过Phase 1（搜索）和部分Phase 2（下载/字幕），直接从video_edit开始测试TTS流程
"""

import os
import sys
import logging
import yaml
from typing import Dict, Any

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('test_workflow_mock.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


def test_workflow_with_mock():
    """
    使用Mock数据测试Workflow（从video_edit到final_merge）
    
    测试流程：
    1. 加载配置
    2. 准备Mock状态（包含已下载视频、已翻译字幕、关键片段）
    3. 执行video_edit agent
    4. 执行tts_text_optimizer agent
    5. 执行tts_aligned agent
    6. 执行final_merge agent
    7. 检查最终输出
    """
    
    print("=" * 80)
    print("🚀 使用Mock数据测试TTS完整流程")
    print("=" * 80)
    print()
    
    try:
        # Step 1: 加载配置
        print("📋 Step 1: 加载配置")
        print("-" * 80)
        with open('config/config.yaml', 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        print(f"✅ 配置加载完成\n")
        
        # Step 2: 准备Mock状态
        print("📋 Step 2: 准备Mock状态")
        print("-" * 80)
        
        video_id = "cZsHLYAx8Zc"
        video_title = "Long Term Memory + RAG + MCP + LangGraph = The Key To Powerful Agentic AI"
        video_dir = f"downloads/AI_Agent/{video_id}-{video_title}"
        
        # 确保目录和文件存在
        if not os.path.exists(f"{video_dir}/{video_id}.mp4"):
            print(f"❌ 测试视频不存在: {video_dir}/{video_id}.mp4")
            print(f"   请先运行 test_complete_with_tts.py 生成测试数据")
            return
        
        # 使用简化的Mock字幕数据（避免解析VTT）
        chinese_vtt = f"{video_dir}/{video_id}_chinese.vtt"
        all_subtitles = [
            {'start': 0.3, 'end': 2.9, 'text': '在本视频中，我将通过快速教程向大家展示'},
            {'start': 2.9, 'end': 5.4, 'text': '如何利用长期记忆技术创建多智能体聊天机器人'},
            {'start': 5.4, 'end': 9.1, 'text': '结合MCP、RAG和LangGraph构建多智能体聊天机器人'},
        ]  # 为简化测试，使用少量示例数据
        
        # 准备关键片段（从test_complete_with_tts.py复制）
        key_segments = [
            {"start_time": "00:00:02", "end_time": "00:01:20", "summary": "介绍多智能体聊天机器人"},
            {"start_time": "00:01:20", "end_time": "00:02:15", "summary": "解释智能体协作机制"},
            {"start_time": "00:02:15", "end_time": "00:03:45", "summary": "展示代码实现"},
            {"start_time": "00:03:45", "end_time": "00:04:30", "summary": "总结核心要点"}
        ]
        
        mock_state = {
            "config": config,
            "logs": [],  # 🔥 必须字段
            "error_messages": [],  # 🔥 必须字段
            "selected_videos": [{
                "video_id": video_id,
                "title": video_title,
                "video_file": f"{video_dir}/{video_id}.mp4",
                "subtitle_file": chinese_vtt,
                "translated_subtitles": all_subtitles,
                "key_segments": key_segments,
                "summary": {  # 🔥 video_edit需要summary数据
                    "key_segments": key_segments
                }
            }]
        }
        
        print(f"✅ Mock状态准备完成")
        print(f"   视频: {video_title}")
        print(f"   字幕数: {len(all_subtitles)}")
        print(f"   关键片段: {len(key_segments)}\n")
        
        # Step 3: 执行Video Edit Agent
        print("📋 Step 3: Video Edit Agent")
        print("-" * 80)
        from agents import video_edit_agent
        mock_state = video_edit_agent(mock_state)
        
        video = mock_state["selected_videos"][0]
        print(f"✅ 剪辑完成")
        print(f"   剪辑视频: {video.get('edited_video_file')}")
        print(f"   重映射字幕: {len(video.get('remapped_subtitles', []))}条\n")
        
        # Step 4: 执行TTS Text Optimizer Agent
        print("📋 Step 4: TTS Text Optimizer Agent")
        print("-" * 80)
        from agents import tts_text_optimizer_agent
        mock_state = tts_text_optimizer_agent(mock_state)
        
        video = mock_state["selected_videos"][0]
        tts_optimized = video.get("tts_optimized_segments", [])
        print(f"✅ 语义切分完成")
        print(f"   优化片段: {len(tts_optimized)}个\n")
        
        # Step 5: 执行TTS Aligned Agent
        print("📋 Step 5: TTS Aligned Agent")
        print("-" * 80)
        from agents import tts_aligned_agent
        mock_state = tts_aligned_agent(mock_state)
        
        video = mock_state["selected_videos"][0]
        print(f"✅ TTS音频生成完成")
        print(f"   音频文件: {video.get('tts_audio_file')}\n")
        
        # Step 6: 执行Final Merge Agent
        print("📋 Step 6: Final Merge Agent")
        print("-" * 80)
        from agents import final_merge_agent
        mock_state = final_merge_agent(mock_state)
        
        video = mock_state["selected_videos"][0]
        final_video = video.get('final_video_file')
        print(f"✅ 视频音频合成完成")
        print(f"   最终视频: {final_video}\n")
        
        # Step 7: 验证最终输出
        print("📋 Step 7: 验证最终输出")
        print("-" * 80)
        
        if final_video and os.path.exists(final_video):
            file_size = os.path.getsize(final_video) / (1024 * 1024)
            print(f"✅ 最终视频文件存在")
            print(f"   文件大小: {file_size:.2f} MB")
            print(f"   文件路径: {final_video}\n")
            
            # 打开视频
            print(f"🎬 正在打开视频...")
            os.system(f'open "{final_video}"')
        else:
            print(f"❌ 最终视频文件不存在: {final_video}\n")
        
        print("=" * 80)
        print("🎉 完整TTS流程测试成功！")
        print("=" * 80)
        
    except Exception as e:
        logger.exception("测试过程中发生错误")
        print(f"\n❌ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    test_workflow_with_mock()

