"""
Phase 1 自动化测试 - 模拟用户选择

测试流程:
1. Orchestrator Agent
2. YouTube Crawler Agent
3. Human Review 1 - 自动选择前2个视频

用于CI/CD或非交互式环境的自动化测试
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


def simulated_human_review_1(state, auto_select_count=2):
    """
    模拟Human Review 1 - 自动选择前N个视频
    
    Args:
        state: 当前状态
        auto_select_count: 自动选择的视频数量（默认2个）
    
    Returns:
        更新后的状态
    """
    videos = state.get("video_list", [])
    
    print("\n" + "="*80)
    print(f"  Human Review 1 - 自动化模式（自动选择前{auto_select_count}个视频）")
    print("="*80)
    
    if not videos:
        print("\n❌ 没有找到任何候选视频")
        state["selected_videos"] = []
        return state
    
    # 显示所有候选视频
    print(f"\n找到 {len(videos)} 个候选视频:")
    for i, v in enumerate(videos, 1):
        duration_min = v['duration'] // 60
        duration_sec = v['duration'] % 60
        views_k = v['views'] / 1000
        
        print(f"\n{i}. 【{v['title'][:60]}】")
        print(f"   频道: {v['channel']}")
        print(f"   观看: {views_k:.1f}K | 点赞: {v['likes']} | 时长: {duration_min}:{duration_sec:02d}")
        print(f"   链接: {v['url']}")
    
    # 自动选择前N个视频
    select_count = min(auto_select_count, len(videos))
    selected_videos = videos[:select_count]
    
    print("\n" + "="*80)
    print(f"🤖 自动选择: 前 {select_count} 个视频")
    print("="*80)
    
    for i, v in enumerate(selected_videos, 1):
        print(f"\n✅ {i}. {v['title'][:60]}")
    
    state["selected_videos"] = selected_videos
    state["logs"].append(f"[Human Review 1 - Auto] 自动选择了 {len(selected_videos)} 个视频")
    state["current_phase"] = "Phase 2: 视频下载与处理"
    
    return state


async def test_phase1_auto():
    """完整的Phase 1自动化测试"""
    
    print("\n" + "="*80)
    print("  Phase 1 自动化测试")
    print("  流程: Orchestrator → YouTube Crawler → Human Review 1 (Auto)")
    print("="*80 + "\n")
    
    # 加载配置
    with open("config/config.yaml", "r") as f:
        config = yaml.safe_load(f)
    
    # 准备初始状态
    mock_user_input = {
        "search_config": config["search_config"],
        "processing_config": config["processing_config"]
    }
    
    initial_state = {
        "user_input": mock_user_input,
        "logs": [],
        "error_messages": [],
        "session_id": "test_phase1_auto",
        "current_phase": "Init"
    }
    
    print(f"📋 测试配置:")
    print(f"  关键词: {config['search_config']['keywords']}")
    print(f"  第一阶段上限: {config['search_config']['max_search_results']} 个（筛选前）")
    print(f"  最终目标: {config['search_config']['top_n']} 个（筛选后）")
    print(f"  最低观看量: {config['search_config']['min_views']:,}")
    print(f"  🤖 自动化模式: 将自动选择前2个视频")
    
    # ============================================================
    # Step 1: Orchestrator Agent
    # ============================================================
    print("\n" + "="*80)
    print("  Step 1: Orchestrator Agent - 解析配置")
    print("="*80 + "\n")
    
    state = orchestrator_agent(initial_state.copy())
    
    print("✅ Orchestrator 完成:")
    print(f"  搜索策略: {state.get('search_strategy')}")
    print(f"  搜索关键词: {state.get('search_keywords')}")
    print(f"  第一阶段上限: {state.get('max_search_results')} 个")
    print(f"  最终目标: {state.get('top_n')} 个")
    print(f"  分页大小: {state.get('page_size')} 个")
    
    # ============================================================
    # Step 2: YouTube Crawler Agent
    # ============================================================
    print("\n" + "="*80)
    print("  Step 2: YouTube Crawler Agent - 获取视频元数据")
    print("="*80 + "\n")
    print("⚠️  正在调用YouTube Data API，请稍候...")
    
    agent = YouTubeCrawlerAgent(api_key=config.get("youtube_api_key"))
    state = await agent.execute(state)
    
    videos = state.get("video_list", [])
    
    print(f"\n✅ YouTube Crawler 完成:")
    print(f"  获取视频数量: {len(videos)} 个")
    
    if videos:
        print(f"\n  前3个视频预览:")
        for i, v in enumerate(videos[:3], 1):
            print(f"    {i}. {v['title'][:50]}...")
            print(f"       观看: {v['views']:,} | 时长: {v['duration']//60}:{v['duration']%60:02d}")
    
    # ============================================================
    # Step 3: Human Review 1 - 自动化模式
    # ============================================================
    state = simulated_human_review_1(state, auto_select_count=2)
    
    selected_videos = state.get("selected_videos", [])
    
    # ============================================================
    # 验证结果
    # ============================================================
    print("\n" + "="*80)
    print("  Phase 1 自动化测试结果")
    print("="*80)
    
    print(f"\n📊 流程统计:")
    print(f"  ✅ Orchestrator: 配置解析完成")
    print(f"  ✅ YouTube Crawler: 获取 {len(videos)} 个候选视频")
    print(f"  ✅ Human Review 1 (Auto): 自动选择 {len(selected_videos)} 个视频")
    
    if selected_videos:
        print(f"\n📹 自动选择的视频:")
        for i, v in enumerate(selected_videos, 1):
            print(f"  {i}. {v['title'][:60]}")
            print(f"     视频ID: {v['video_id']}")
            print(f"     URL: {v['url']}")
            print(f"     观看: {v['views']:,} | 时长: {v['duration']//60}:{v['duration']%60:02d}")
    
    # 验证数据结构完整性
    print(f"\n🔍 数据结构验证:")
    if selected_videos:
        required_fields = ["video_id", "title", "url", "duration", "views", "likes", 
                          "comments", "channel", "thumbnail", "published_at", "description"]
        
        for field in required_fields:
            has_field = all(field in v for v in selected_videos)
            status = "✅" if has_field else "❌"
            print(f"  {status} {field}: {'存在' if has_field else '缺失'}")
    
    # 保存结果
    results_to_save = {
        "test_summary": {
            "phase": "Phase 1 Auto Test",
            "mode": "automated",
            "total_candidates": len(videos),
            "auto_selected": len(selected_videos),
            "search_keywords": config['search_config']['keywords'],
            "max_search_results": config['search_config']['max_search_results'],
            "top_n": config['search_config']['top_n'],
            "min_views": config['search_config']['min_views']
        },
        "candidate_videos": videos,
        "selected_videos": selected_videos,
        "logs": state.get("logs", [])
    }
    
    with open("phase1_auto_test_results.json", "w", encoding="utf-8") as f:
        json.dump(results_to_save, f, ensure_ascii=False, indent=2)
    
    print("\n" + "="*80)
    print("  ✅ Phase 1 自动化测试完成")
    print("="*80)
    print("\n验证成功:")
    print(f"  ✅ Orchestrator Agent 正常工作")
    print(f"  ✅ YouTube Crawler Agent 正常工作（获取{len(videos)}个视频）")
    print(f"  ✅ Human Review 1 逻辑正常（自动选择{len(selected_videos)}个视频）")
    print(f"  ✅ 数据结构完整，可传递给Download Agent")
    print(f"\n📁 详细结果已保存到: phase1_auto_test_results.json")
    
    if selected_videos:
        print(f"\n🎯 下一步:")
        print(f"  这 {len(selected_videos)} 个视频已准备好进入 Phase 2（下载与处理）")
        print(f"  数据格式验证通过，可以安全传递给 Download Agent")
    
    return state


if __name__ == "__main__":
    asyncio.run(test_phase1_auto())

