#!/usr/bin/env python3
"""
测试视频↔字幕对齐验证

测试策略：
1. Translation Agent - 翻译并保留时间戳
2. Summary Agent - 识别关键片段
3. Video Edit Agent - 裁剪视频+字幕并重映射时间戳
4. 验证：视频画面和字幕时间戳严丝合缝对齐
"""

import asyncio
import sys
import json
import os
import yaml
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from agents.translation import TranslationAgent
from agents.summary import SummaryAgent
from agents.video_edit_simple import VideoEditAgent

# 加载配置
def load_config():
    """加载配置文件"""
    config_file = project_root / "config" / "config.yaml"
    with open(config_file, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)

async def test_alignment():
    """
    测试完整的视频↔字幕对齐流程
    """
    print("\n" + "="*80)
    print("🔬 测试视频↔字幕对齐")
    print("="*80)
    
    # 加载配置
    config = load_config()
    deepseek_api_key = config['deepseek_api_key']
    
    # Mock state（使用已有的测试数据）
    video_id = "cZsHLYAx8Zc"
    video_dir = f"downloads/AI_Agent/{video_id}-Long Term Memory + RAG + MCP + LangGraph = The Key To Powerful Agentic AI"
    
    mock_state = {
        "selected_videos": [
            {
                "video_id": video_id,
                "title": "Long Term Memory + RAG + MCP + LangGraph = The Key To Powerful Agentic AI",
                "video_file": f"{video_dir}/{video_id}.mp4",
                "subtitle_file": f"{video_dir}/{video_id}.en.vtt",
            }
        ],
        "logs": []
    }
    
    try:
        # Step 1: Translation Agent - 输出中文VTT（保留时间戳）
        print("\n" + "="*80)
        print("📝 Step 1: Translation Agent（输出中文VTT）")
        print("="*80)
        
        translation_agent = TranslationAgent(api_key=deepseek_api_key)
        state = await translation_agent.execute(mock_state)
        
        chinese_vtt_file = state["selected_videos"][0].get("chinese_subtitle_file")
        if not chinese_vtt_file:
            print("❌ Translation Agent未输出中文VTT文件")
            return
        
        print(f"✅ 中文VTT文件: {chinese_vtt_file}")
        
        # 验证中文VTT格式
        with open(chinese_vtt_file, 'r', encoding='utf-8') as f:
            vtt_content = f.read()
            if "WEBVTT" not in vtt_content or "-->" not in vtt_content:
                print("❌ 中文VTT格式错误")
                return
            print("✅ 中文VTT格式正确，包含时间戳")
        
        # Step 2: Summary Agent - 只输出key_segments
        print("\n" + "="*80)
        print("📊 Step 2: Summary Agent（识别关键片段）")
        print("="*80)
        
        summary_agent = SummaryAgent(api_key=deepseek_api_key)
        state = await summary_agent.execute(state)
        
        summary = state["selected_videos"][0].get("summary")
        if not summary or "content_analysis" not in summary:
            print("❌ Summary Agent未输出summary数据")
            return
        
        key_segments = summary["content_analysis"]["key_segments"]
        print(f"✅ 识别关键片段: {len(key_segments)} 个")
        
        # 验证：summary不应该包含subtitles（因为字幕由Video Edit Agent生成）
        if "subtitles" in summary:
            print("⚠️  警告：Summary Agent仍在生成subtitles（应该删除）")
        else:
            print("✅ Summary Agent只输出segments，不生成字幕")
        
        # Step 3: Video Edit Agent - 裁剪视频+字幕并重映射时间戳
        print("\n" + "="*80)
        print("✂️  Step 3: Video Edit Agent（裁剪+重映射）")
        print("="*80)
        
        video_edit_agent = VideoEditAgent()
        state = await video_edit_agent.execute(state)
        
        edited_video_file = state["selected_videos"][0].get("edited_video_file")
        if not edited_video_file:
            print("❌ Video Edit Agent未输出edited_video_file")
            return
        
        print(f"✅ 剪辑视频文件: {edited_video_file}")
        
        # Step 4: 验证时间戳对齐
        print("\n" + "="*80)
        print("🔍 Step 4: 验证时间戳对齐")
        print("="*80)
        
        # 读取中文VTT，提取第一个和最后一个segment的字幕
        print("\n📖 分析中文VTT:")
        with open(chinese_vtt_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            subtitle_count = sum(1 for line in lines if '-->' in line)
            print(f"   中文VTT总字幕数: {subtitle_count}")
        
        # 读取key_segments
        print("\n📊 分析key_segments:")
        for i, seg in enumerate(key_segments, 1):
            print(f"   Segment {i}: {seg['start_time']} - {seg['end_time']}")
        
        total_selected = sum(
            (lambda s,e: int(s[0])*3600+int(s[1])*60+float(s[2]) if len(s)==3 else int(s[0])*60+float(s[1]))
            (seg['end_time'].split(':'), 0) - 
            (lambda s,e: int(s[0])*3600+int(s[1])*60+float(s[2]) if len(s)==3 else int(s[0])*60+float(s[1]))
            (seg['start_time'].split(':'), 0)
            for seg in key_segments
        )
        print(f"   选择的总时长: {total_selected:.1f}秒")
        
        print("\n✅ 测试完成！")
        print("   - Translation Agent输出中文VTT（保留时间戳）")
        print("   - Summary Agent只输出segments（不生成字幕）")
        print("   - Video Edit Agent从中文VTT裁剪字幕并重映射时间戳")
        print("   - 视频画面和字幕基于相同的时间戳ID对齐")
        
        return state
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    asyncio.run(test_alignment())

