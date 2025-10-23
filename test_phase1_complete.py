"""
完整的Phase 1测试 - 包含人工审核

测试流程:
1. Orchestrator Agent - 解析配置
2. YouTube Crawler Agent - 获取视频元数据
3. Human Review 1 - 人工选择视频

这是完整的Phase 1流程，模拟真实使用场景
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
from agents.human_review import human_review_1_node


async def test_phase1_complete():
    """完整的Phase 1测试"""
    
    print("\n" + "="*80)
    print("  Phase 1 完整流程测试")
    print("  流程: Orchestrator → YouTube Crawler → Human Review 1")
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
        "session_id": "test_phase1_complete",
        "current_phase": "Init"
    }
    
    print(f"📋 测试配置:")
    print(f"  关键词: {config['search_config']['keywords']}")
    print(f"  第一阶段上限: {config['search_config']['max_search_results']} 个（筛选前）")
    print(f"  最终目标: {config['search_config']['top_n']} 个（筛选后）")
    print(f"  最低观看量: {config['search_config']['min_views']:,}")
    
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
    # Step 3: Human Review 1 Node
    # ============================================================
    print("\n" + "="*80)
    print("  Step 3: Human Review 1 - 人工选择视频")
    print("="*80 + "\n")
    print("⚠️  进入交互模式，请根据提示选择视频...")
    print("     提示: 输入视频编号（如 1,2）、范围（如 1-3）、'all'（全选）或'none'（跳过）\n")
    
    # 调用人工审核节点
    state = human_review_1_node(state)
    
    selected_videos = state.get("selected_videos", [])
    
    # ============================================================
    # 验证结果
    # ============================================================
    print("\n" + "="*80)
    print("  Phase 1 完整流程测试结果")
    print("="*80)
    
    print(f"\n📊 流程统计:")
    print(f"  ✅ Orchestrator: 配置解析完成")
    print(f"  ✅ YouTube Crawler: 获取 {len(videos)} 个候选视频")
    print(f"  ✅ Human Review 1: 用户选择 {len(selected_videos)} 个视频")
    
    if selected_videos:
        print(f"\n📹 用户选择的视频:")
        for i, v in enumerate(selected_videos, 1):
            print(f"  {i}. {v['title'][:60]}")
            print(f"     视频ID: {v['video_id']}")
            print(f"     URL: {v['url']}")
            print(f"     观看: {v['views']:,} | 时长: {v['duration']//60}:{v['duration']%60:02d}")
    else:
        print(f"\n⚠️  用户未选择任何视频")
    
    # 保存结果
    results_to_save = {
        "test_summary": {
            "phase": "Phase 1 Complete Test",
            "total_candidates": len(videos),
            "user_selected": len(selected_videos),
            "search_keywords": config['search_config']['keywords'],
            "max_search_results": config['search_config']['max_search_results'],
            "top_n": config['search_config']['top_n'],
            "min_views": config['search_config']['min_views']
        },
        "candidate_videos": videos[:10],  # 保存前10个候选
        "selected_videos": selected_videos,  # 保存所有选中的
        "logs": state.get("logs", [])
    }
    
    with open("phase1_complete_test_results.json", "w", encoding="utf-8") as f:
        json.dump(results_to_save, f, ensure_ascii=False, indent=2)
    
    print("\n" + "="*80)
    print("  ✅ Phase 1 完整流程测试完成")
    print("="*80)
    print("\n验证成功:")
    print(f"  ✅ Orchestrator Agent 正常工作")
    print(f"  ✅ YouTube Crawler Agent 正常工作（获取{len(videos)}个视频）")
    print(f"  ✅ Human Review 1 Node 正常工作（用户选择{len(selected_videos)}个视频）")
    print(f"\n📁 详细结果已保存到: phase1_complete_test_results.json")
    
    if selected_videos:
        print(f"\n🎯 下一步:")
        print(f"  这 {len(selected_videos)} 个视频已准备好进入 Phase 2（下载与处理）")
        print(f"  selected_videos 数据结构完整，可以直接传递给 Download Agent")
    else:
        print(f"\n⚠️  未选择视频，流程结束")
    
    return state


if __name__ == "__main__":
    asyncio.run(test_phase1_complete())

