#!/usr/bin/env python3
"""
Phase 1-2 完整集成测试
测试从搜索视频到下载翻译的完整流程

流程：
1. Orchestrator: 解析用户输入
2. YouTube Crawler: 搜索视频、获取元数据
3. Human Review 1: 真实的人工筛选（用户选择）
4. Cookie Manager: Playwright获取cookies
5. Download Agent: 下载视频和字幕
6. Translation Agent: 翻译字幕
"""

import asyncio
import sys
import os
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from agents.orchestrator import orchestrator_agent
from agents.youtube_crawler import YouTubeCrawlerAgent
from agents.human_review import human_review_1_node
from agents.cookie_manager_persistent import CookieManagerPersistent
from agents.download import DownloadAgent
from agents.translation import TranslationAgent
from utils.config_loader import load_config


async def test_phase1_2_integration():
    """完整的Phase 1-2集成测试"""
    
    print("\n" + "="*80)
    print("🚀 Phase 1-2 完整集成测试")
    print("="*80)
    
    # 加载配置
    print("\n📋 加载配置...")
    config = load_config()
    
    print(f"✅ 配置加载成功")
    print(f"   YouTube API Key: {config['youtube_api_key'][:10]}...")
    print(f"   DeepSeek API Key: {config['deepseek_api_key'][:10]}...")
    print(f"   搜索关键词: {config['keywords']}")
    print(f"   top_n: {config['top_n']}")
    print(f"   max_search_results: {config['max_search_results']}")
    
    # 初始化state
    state = {
        "config": config,
        "logs": [],
        "selected_videos": [],
        "downloaded_videos": [],
        "translated_subtitles": [],
        "cookies_file": None,
        "errors": [],
        # Orchestrator需要的user_input结构
        "user_input": {
            "search_config": {
                "keywords": config.get("keywords", []),
                "channel_name": config.get("channel_name"),
                "top_n": config.get("top_n", 5),
                "max_search_results": config.get("max_search_results", 200),
                "page_size": config.get("page_size", 50),
                "time_range": config.get("time_range", "month"),
                "min_views": config.get("min_views", 500)
            },
            "processing_config": {
                "target_duration": config.get("target_duration", 180),
                "aspect_ratio": config.get("aspect_ratio", "9:16"),
                "platforms": config.get("platforms", ["douyin"])
            }
        }
    }
    
    # ========== Phase 1: 视频搜索与筛选 ==========
    print("\n" + "="*80)
    print("📍 Phase 1: 视频搜索与筛选")
    print("="*80)
    
    # Step 1: Orchestrator - 解析用户输入
    print("\n[Step 1] Orchestrator - 解析用户输入")
    print("-" * 80)
    
    # 模拟用户输入
    user_query = f"搜索关于{config['keywords']}的YouTube视频"
    print(f"用户输入: {user_query}")
    
    state = orchestrator_agent(state)
    
    print(f"✅ Orchestrator完成")
    print(f"   解析后的关键词: {state.get('parsed_keywords', config['keywords'])}")
    
    # Step 2: YouTube Crawler - 搜索视频
    print("\n[Step 2] YouTube Crawler - 搜索视频")
    print("-" * 80)
    
    crawler = YouTubeCrawlerAgent(config['youtube_api_key'])
    state = await crawler.execute(state)
    
    candidate_videos = state.get("video_list", [])
    print(f"\n✅ YouTube Crawler完成")
    print(f"   候选视频数量: {len(candidate_videos)}")
    
    if candidate_videos:
        print(f"\n📹 候选视频列表（前5个）:")
        for i, video in enumerate(candidate_videos[:5]):
            print(f"   {i+1}. {video['title']}")
            print(f"      频道: {video['channel_title']}")
            print(f"      观看: {video['view_count']:,} | 点赞: {video.get('like_count', 0):,}")
            print(f"      时长: {video.get('duration', 'N/A')} | 发布: {video.get('published_at', 'N/A')}")
            print()
    
    # Step 3: Human Review 1 - 人工筛选视频
    print("\n[Step 3] Human Review 1 - 人工筛选视频")
    print("-" * 80)
    print("💡 真实的人工筛选环节，由用户选择视频")
    print()
    
    state = human_review_1_node(state)
    
    selected_videos = state.get("selected_videos", [])
    print(f"\n✅ Human Review 1完成")
    print(f"   用户选择的视频数量: {len(selected_videos)}")
    
    if not selected_videos:
        print("\n❌ 未选择任何视频，测试终止")
        return
    
    print(f"\n📹 已选择的视频:")
    for i, video in enumerate(selected_videos):
        print(f"   {i+1}. {video['title']}")
        print(f"      视频ID: {video['video_id']}")
        print()
    
    # ========== Phase 2: 下载与处理 ==========
    print("\n" + "="*80)
    print("📍 Phase 2: 下载与处理")
    print("="*80)
    
    # Step 4: Cookie Manager - 获取cookies
    print("\n[Step 4] Cookie Manager - 获取YouTube Cookies")
    print("-" * 80)
    
    cookie_config = {
        "cookies_file": "./downloads/youtube_cookies.txt",
        "user_data_dir": "./chrome_user_data",
        "cookie_implementation": "persistent_context"
    }
    
    cookie_manager = CookieManagerPersistent(cookie_config)
    state = await cookie_manager.execute(state)
    
    cookies_file = state.get("cookies_file")
    if cookies_file and Path(cookies_file).exists():
        print(f"\n✅ Cookie Manager完成")
        print(f"   Cookies文件: {cookies_file}")
        print(f"   文件大小: {Path(cookies_file).stat().st_size} 字节")
    else:
        print(f"\n❌ Cookie Manager失败，无法获取cookies")
        print("💡 将尝试不使用cookies下载（可能失败）")
    
    # Step 5: Download Agent - 下载视频和字幕
    print("\n[Step 5] Download Agent - 下载视频和字幕")
    print("-" * 80)
    
    # DownloadAgent只需要output_dir参数
    downloader = DownloadAgent(output_dir=config.get("download_dir", "./downloads"))
    state = await downloader.execute(state)
    
    downloaded_videos = state.get("downloaded_videos", [])
    print(f"\n✅ Download Agent完成")
    print(f"   成功下载: {len(downloaded_videos)} 个视频")
    
    if downloaded_videos:
        print(f"\n📹 已下载的视频:")
        for i, video in enumerate(downloaded_videos):
            print(f"   {i+1}. {video['title']}")
            print(f"      视频文件: {video.get('video_file', 'N/A')}")
            print(f"      字幕文件: {video.get('subtitle_file', 'N/A')}")
            print(f"      下载状态: {video.get('download_status', 'unknown')}")
            print()
    
    # Step 6: Translation Agent - 翻译字幕
    print("\n[Step 6] Translation Agent - 翻译字幕")
    print("-" * 80)
    
    # 只翻译有字幕的视频
    videos_with_subtitles = [
        v for v in downloaded_videos 
        if v.get('subtitle_file') and Path(v['subtitle_file']).exists()
    ]
    
    if not videos_with_subtitles:
        print("⚠️  没有视频包含字幕，跳过翻译步骤")
    else:
        print(f"📝 找到 {len(videos_with_subtitles)} 个视频包含字幕")
        
        # TranslationAgent需要api_key和base_url参数
        translator = TranslationAgent(
            api_key=config.get("deepseek_api_key"),
            base_url=config.get("deepseek_api_base", "https://api.deepseek.com")
        )
        
        # 更新state中待翻译的视频列表
        state["downloaded_videos"] = videos_with_subtitles
        
        state = await translator.execute(state)
        
        translated_subtitles = state.get("translated_subtitles", [])
        print(f"\n✅ Translation Agent完成")
        print(f"   成功翻译: {len(translated_subtitles)} 个字幕文件")
        
        if translated_subtitles:
            print(f"\n📝 已翻译的字幕:")
            for i, subtitle in enumerate(translated_subtitles):
                print(f"   {i+1}. {subtitle['title']}")
                print(f"      原文: {subtitle.get('original_file', 'N/A')}")
                print(f"      译文: {subtitle.get('translated_file', 'N/A')}")
                print()
    
    # ========== 测试总结 ==========
    print("\n" + "="*80)
    print("📊 测试总结")
    print("="*80)
    
    print(f"\n✅ Phase 1 - 视频搜索与筛选:")
    print(f"   候选视频: {len(state.get('candidate_videos', []))} 个")
    print(f"   用户选择: {len(state.get('selected_videos', []))} 个")
    
    print(f"\n✅ Phase 2 - 下载与处理:")
    print(f"   Cookies: {'✅ 成功' if state.get('cookies_file') else '❌ 失败'}")
    print(f"   下载视频: {len(state.get('downloaded_videos', []))} 个")
    print(f"   翻译字幕: {len(state.get('translated_subtitles', []))} 个")
    
    if state.get("errors"):
        print(f"\n⚠️  错误信息:")
        for error in state["errors"]:
            print(f"   - {error}")
    
    print("\n" + "="*80)
    print("🎉 Phase 1-2 集成测试完成！")
    print("="*80)
    
    return state


if __name__ == "__main__":
    print("\n🎯 YouTube Agent - Phase 1-2 完整集成测试")
    print("="*80)
    print("📋 测试流程:")
    print("  Phase 1: 视频搜索与筛选")
    print("    1. Orchestrator - 解析用户输入")
    print("    2. YouTube Crawler - 搜索视频")
    print("    3. Human Review - 真实人工筛选（用户选择）")
    print("\n  Phase 2: 下载与处理")
    print("    4. Cookie Manager - 获取cookies（Playwright）")
    print("    5. Download Agent - 下载视频和字幕")
    print("    6. Translation Agent - 翻译字幕（DeepSeek）")
    print("="*80)
    
    confirm = input("\n✅ 准备开始测试？(yes/no): ")
    if confirm.lower() not in ['yes', 'y']:
        print("❌ 测试取消")
        sys.exit(0)
    
    try:
        asyncio.run(test_phase1_2_integration())
    except KeyboardInterrupt:
        print("\n\n⚠️  测试被用户中断")
    except Exception as e:
        print(f"\n\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

