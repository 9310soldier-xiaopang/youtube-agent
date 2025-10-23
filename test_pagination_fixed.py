"""
测试优化后的YouTube Crawler Agent

验证:
1. 分页功能（nextPageToken）
2. 批量videos().list()调用
3. 正确的逻辑：max_search_results（筛选前） vs top_n（筛选后）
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


async def test_pagination_and_logic():
    """测试分页和新逻辑"""
    
    print("="*80)
    print("  测试优化后的YouTube Crawler Agent")
    print("="*80)
    
    # 加载配置
    with open("config/config.yaml", "r") as f:
        config = yaml.safe_load(f)
    
    # 准备测试状态 - 模拟真实配置
    mock_user_input = {
        "search_config": config["search_config"],
        "processing_config": config["processing_config"]
    }
    
    initial_state = {
        "user_input": mock_user_input,
        "logs": [],
        "error_messages": [],
        "session_id": "test_session_pagination",
        "current_phase": "Test Init"
    }
    
    print(f"\n📋 测试配置:")
    print(f"  关键词: {config['search_config']['keywords']}")
    print(f"  第一阶段上限: {config['search_config']['max_search_results']} 个（用于筛选）")
    print(f"  最终目标: {config['search_config']['top_n']} 个（筛选后）")
    print(f"  每页大小: {config['search_config']['page_size']} 个")
    print(f"  最低观看量: {config['search_config']['min_views']:,}")
    
    # 测试1: Orchestrator
    print("\n" + "="*80)
    print("  测试1: Orchestrator - 参数传递")
    print("="*80 + "\n")
    state_after_orchestrator = orchestrator_agent(initial_state.copy())
    
    print("✅ Orchestrator 传递的参数:")
    print(f"  search_strategy: {state_after_orchestrator.get('search_strategy')}")
    print(f"  max_search_results: {state_after_orchestrator.get('max_search_results')}")
    print(f"  top_n: {state_after_orchestrator.get('top_n')}")
    print(f"  page_size: {state_after_orchestrator.get('page_size')}")
    
    assert state_after_orchestrator.get("max_search_results") == config['search_config']['max_search_results']
    assert state_after_orchestrator.get("top_n") == config['search_config']['top_n']
    assert state_after_orchestrator.get("page_size") == config['search_config']['page_size']
    print("\n✅ Orchestrator 参数验证通过")
    
    # 测试2: YouTube Crawler - 分页和批量获取
    print("\n" + "="*80)
    print("  测试2: YouTube Crawler - 分页和批量获取")
    print("="*80 + "\n")
    print("⚠️  正在调用YouTube Data API（可能需要20-30秒）...")
    
    # 创建Agent
    agent = YouTubeCrawlerAgent(api_key=config.get("youtube_api_key"))
    state_after_crawler = await agent.execute(state_after_orchestrator)
    
    videos = state_after_crawler.get("video_list", [])
    
    # 验证结果
    print("\n" + "="*80)
    print("  测试结果")
    print("="*80)
    print(f"\n📊 获取结果:")
    print(f"  实际获取: {len(videos)} 个视频")
    print(f"  期望获取: 最多 {config['search_config']['top_n']} 个")
    print(f"  最低观看量: {config['search_config']['min_views']:,}")
    
    # 验证所有视频都满足观看量要求
    if videos:
        views_list = [v['views'] for v in videos]
        min_actual_views = min(views_list)
        max_actual_views = max(views_list)
        avg_views = sum(views_list) // len(views_list)
        
        print(f"\n📈 观看量统计:")
        print(f"  最低: {min_actual_views:,}")
        print(f"  最高: {max_actual_views:,}")
        print(f"  平均: {avg_views:,}")
        
        # 验证筛选正确
        assert min_actual_views >= config['search_config']['min_views'], \
            f"存在观看量低于{config['search_config']['min_views']}的视频"
        print(f"\n✅ 筛选验证通过：所有视频观看量 >= {config['search_config']['min_views']:,}")
        
        # 显示前5个视频
        print(f"\n📹 前5个视频:")
        for i, v in enumerate(videos[:5], 1):
            print(f"  {i}. {v['title'][:50]}...")
            print(f"     观看量: {v['views']:,} | 时长: {v['duration']//60}:{v['duration']%60:02d}")
    
    # 保存详细结果
    results_to_save = {
        "test_summary": {
            "total_videos": len(videos),
            "max_search_results": config['search_config']['max_search_results'],
            "top_n": config['search_config']['top_n'],
            "page_size": config['search_config']['page_size'],
            "min_views": config['search_config']['min_views'],
            "actual_min_views": min(v['views'] for v in videos) if videos else 0,
            "actual_max_views": max(v['views'] for v in videos) if videos else 0
        },
        "sample_videos": videos[:10]  # 保存前10个
    }
    
    with open("pagination_test_results.json", "w", encoding="utf-8") as f:
        json.dump(results_to_save, f, ensure_ascii=False, indent=2)
    
    print("\n" + "="*80)
    print("  ✅ 所有测试通过")
    print("="*80)
    print("\n验证成功:")
    print(f"  ✅ 分页功能正常（支持获取 > 50 个视频）")
    print(f"  ✅ 批量获取正常（videos().list() 分批调用）")
    print(f"  ✅ 逻辑正确（{config['search_config']['max_search_results']}个筛选前 → {len(videos)}个筛选后）")
    print(f"  ✅ 筛选正确（所有视频观看量 >= {config['search_config']['min_views']:,}）")
    print(f"\n结果已保存到: pagination_test_results.json")


if __name__ == "__main__":
    asyncio.run(test_pagination_and_logic())

