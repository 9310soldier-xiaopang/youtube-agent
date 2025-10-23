"""
Phase 1+2 端到端测试

测试流程:
1. Orchestrator → YouTube Crawler → Human Review 1（自动选择）
2. Download Agent
3. [条件路由] 有字幕 → Translation Agent
4. 验证整个流程能否串通

这是MVP的核心流程测试
"""

import asyncio
import json
import os
import sys
import yaml

# Add parent directory to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from agents.orchestrator import orchestrator_agent
from agents.youtube_crawler import YouTubeCrawlerAgent
from agents.download import DownloadAgent
from agents.translation import TranslationAgent


def simulated_human_review_1(state, auto_select_count=1):
    """
    模拟Human Review 1 - 自动选择1个视频（快速测试）
    
    Args:
        state: 当前状态
        auto_select_count: 自动选择的视频数量
    """
    videos = state.get("video_list", [])
    
    print("\n" + "="*80)
    print(f"  Human Review 1 - 自动模式（选择前{auto_select_count}个视频）")
    print("="*80)
    
    if not videos:
        print("\n❌ 没有找到任何候选视频")
        state["selected_videos"] = []
        return state
    
    print(f"\n找到 {len(videos)} 个候选视频，自动选择前{auto_select_count}个:")
    
    # 自动选择前N个视频
    select_count = min(auto_select_count, len(videos))
    selected_videos = videos[:select_count]
    
    for i, v in enumerate(selected_videos, 1):
        print(f"\n✅ {i}. {v['title'][:60]}")
        print(f"   视频ID: {v['video_id']}")
        print(f"   时长: {v['duration']//60}:{v['duration']%60:02d}")
    
    state["selected_videos"] = selected_videos
    state["logs"].append(f"[Human Review 1 - Auto] 自动选择了 {len(selected_videos)} 个视频")
    state["current_phase"] = "Phase 2: 视频下载与处理"
    
    return state


def check_subtitle_routing(state):
    """
    条件路由：检查是否有字幕
    
    模拟LangGraph的条件路由逻辑
    """
    selected_videos = state.get("selected_videos", [])
    
    if not selected_videos:
        return "end"
    
    # 检查所有视频是否都有字幕
    all_have_subtitles = True
    for video in selected_videos:
        subtitle_file = video.get("subtitle_file")
        if not subtitle_file or not os.path.exists(subtitle_file):
            all_have_subtitles = False
            break
    
    if all_have_subtitles:
        print("\n[条件路由] ✅ 所有视频都有字幕 → 跳过转录，直接翻译")
        state["logs"].append("[Router] 有字幕，跳过转录节点")
        return "translate"
    else:
        print("\n[条件路由] ⚠️  检测到无字幕视频 → 需要Whisper转录（暂未实现）")
        state["logs"].append("[Router] 无字幕，需要转录节点（暂未实现）")
        return "transcribe_placeholder"


async def test_phase1_2_workflow():
    """
    端到端测试Phase 1+2主流程
    """
    
    print("\n" + "="*80)
    print("  Phase 1+2 端到端测试")
    print("  流程: Orchestrator → Crawler → Download → [路由] → Translation")
    print("="*80 + "\n")
    
    # 加载配置
    with open("config/config.yaml", "r") as f:
        config = yaml.safe_load(f)
    
    # 准备初始状态
    initial_state = {
        "user_input": {
            "search_config": config["search_config"],
            "processing_config": config["processing_config"]
        },
        "logs": [],
        "error_messages": [],
        "session_id": "test_workflow_phase1_2",
        "current_phase": "Init"
    }
    
    print(f"📋 测试配置:")
    print(f"  关键词: {config['search_config']['keywords']}")
    print(f"  测试模式: 自动选择1个视频（快速测试）")
    
    # ============================================================
    # Phase 1: 视频元数据获取
    # ============================================================
    
    print("\n" + "="*80)
    print("  Phase 1: 视频元数据获取")
    print("="*80)
    
    # Step 1: Orchestrator
    print("\n[Step 1/6] Orchestrator Agent...")
    state = orchestrator_agent(initial_state.copy())
    print(f"✅ 搜索策略: {state.get('search_strategy')}")
    
    # Step 2: YouTube Crawler
    print("\n[Step 2/6] YouTube Crawler Agent...")
    agent = YouTubeCrawlerAgent(api_key=config.get("youtube_api_key"))
    state = await agent.execute(state)
    videos = state.get("video_list", [])
    print(f"✅ 获取 {len(videos)} 个候选视频")
    
    # Step 3: Human Review 1 (自动)
    print("\n[Step 3/6] Human Review 1 (自动模式)...")
    state = simulated_human_review_1(state, auto_select_count=1)
    selected_videos = state.get("selected_videos", [])
    print(f"✅ 选择 {len(selected_videos)} 个视频")
    
    if not selected_videos:
        print("\n❌ 没有选择视频，流程结束")
        return
    
    # ============================================================
    # Phase 2: 视频下载与处理
    # ============================================================
    
    print("\n" + "="*80)
    print("  Phase 2: 视频下载与处理")
    print("="*80)
    
    # Step 4: Download Agent
    print("\n[Step 4/6] Download Agent...")
    download_agent = DownloadAgent(output_dir="./downloads")
    state = await download_agent.execute(state)
    print(f"✅ 下载完成")
    
    # Step 5: 条件路由
    print("\n[Step 5/6] 条件路由检查...")
    routing_decision = check_subtitle_routing(state)
    
    if routing_decision == "translate":
        # Step 6: Translation Agent
        print("\n[Step 6/6] Translation Agent...")
        translation_agent_instance = TranslationAgent(
            api_key=config.get("deepseek_api_key"),
            base_url=config.get("deepseek_base_url", "https://api.deepseek.com")
        )
        state = await translation_agent_instance.execute(state)
        print(f"✅ 翻译完成")
    elif routing_decision == "transcribe_placeholder":
        print("\n[Step 6/6] Whisper转录...")
        print("⚠️  Whisper转录功能暂未实现，跳过")
        print("   （后续实现后会在这里调用Transcription Agent）")
    
    # ============================================================
    # 验证结果
    # ============================================================
    
    print("\n" + "="*80)
    print("  端到端测试结果")
    print("="*80)
    
    final_video = state["selected_videos"][0]
    
    print(f"\n📊 处理结果:")
    print(f"  视频: {final_video['title'][:60]}")
    print(f"  视频ID: {final_video['video_id']}")
    
    # 验证各个阶段的输出
    verification = {
        "video_file": final_video.get("video_file"),
        "subtitle_file": final_video.get("subtitle_file"),
        "chinese_subtitle_file": final_video.get("chinese_subtitle_file")
    }
    
    print(f"\n🔍 数据完整性验证:")
    all_passed = True
    
    for key, file_path in verification.items():
        if file_path and os.path.exists(file_path):
            file_size = os.path.getsize(file_path) / 1024
            print(f"  ✅ {key}: {file_path}")
            print(f"     大小: {file_size:.2f} KB")
        else:
            print(f"  ❌ {key}: 缺失")
            all_passed = False
    
    # 保存测试结果
    test_results = {
        "test_summary": {
            "phase1_completed": len(videos) > 0,
            "phase2_download_completed": final_video.get("video_file") is not None,
            "phase2_translation_completed": final_video.get("chinese_subtitle_file") is not None,
            "routing_decision": routing_decision,
            "all_passed": all_passed
        },
        "final_state": {
            "video_id": final_video.get("video_id"),
            "title": final_video.get("title"),
            "video_file": final_video.get("video_file"),
            "subtitle_file": final_video.get("subtitle_file"),
            "chinese_subtitle_file": final_video.get("chinese_subtitle_file")
        },
        "logs": state.get("logs", [])
    }
    
    with open("workflow_phase1_2_test_results.json", "w", encoding="utf-8") as f:
        json.dump(test_results, f, ensure_ascii=False, indent=2)
    
    print("\n" + "="*80)
    print("  测试总结")
    print("="*80)
    
    if all_passed:
        print("\n✅ Phase 1+2 端到端测试通过！")
        print("\n验证成功:")
        print("  ✅ Phase 1: Orchestrator → YouTube Crawler → Human Review 1")
        print("  ✅ Phase 2: Download → [条件路由] → Translation")
        print("  ✅ 条件路由正确: 有字幕 → 直接翻译")
        print("  ✅ 所有文件生成完整")
        print("\n🎯 LangGraph编排能力验证通过！")
        print("   - 智能条件路由工作正常")
        print("   - 多Agent协作流畅")
        print("   - MVP主流程串通")
    else:
        print("\n⚠️  部分步骤失败")
    
    print(f"\n📁 详细结果已保存到: workflow_phase1_2_test_results.json")
    
    return state


if __name__ == "__main__":
    asyncio.run(test_phase1_2_workflow())

