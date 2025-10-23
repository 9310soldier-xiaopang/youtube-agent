"""
真正的LangGraph Workflow测试
直接使用workflow_phase1_2.py中定义的LangGraph编排
不在测试脚本中重复串联逻辑

测试流程:
1. 加载workflow (已编排好)
2. 准备初始state
3. 执行workflow (LangGraph自动编排)
4. 处理interrupt (Human Review)
5. 继续执行
"""

import asyncio
import json
from utils.config_loader import load_config
from workflow_phase1_2 import build_workflow


def test_real_workflow():
    """
    使用真正的LangGraph workflow测试
    """
    
    print("\n" + "="*80)
    print("🎯 LangGraph Workflow 真实测试")
    print("   使用workflow_phase1_2.py中定义的编排")
    print("="*80 + "\n")
    
    # ============================================================
    # 1. 加载配置
    # ============================================================
    
    print("[Step 1] 加载配置...")
    config = load_config()
    
    print(f"✅ 配置加载完成")
    print(f"   YouTube API Key: {config['youtube_api_key'][:10]}...")
    print(f"   DeepSeek API Key: {config['deepseek_api_key'][:10]}...")
    print(f"   搜索关键词: {config['keywords']}")
    print(f"   top_n: {config['top_n']}")
    print(f"   max_search_results: {config['max_search_results']}")
    
    # ============================================================
    # 2. 构建LangGraph workflow
    # ============================================================
    
    print("\n[Step 2] 构建LangGraph workflow...")
    app = build_workflow()
    print("✅ Workflow编译完成")
    print("   节点: Orchestrator → YouTube Crawler → Human Review 1")
    print("         → Cookie Manager → Download → [条件路由] → Translation")
    
    # ============================================================
    # 3. 准备初始state
    # ============================================================
    
    print("\n[Step 3] 准备初始state...")
    
    # 🔍 调试：打印config中的keywords
    print(f"   🔍 Config keywords: {config.get('keywords')}")
    
    # LangGraph需要扁平化的state结构，嵌套字典不会被正确merge
    initial_state = {
        # 直接在top level传递配置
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
        },
        "config": config,
        "logs": [],
        "selected_videos": [],
        "downloaded_videos": [],
        "translated_subtitles": [],
        "cookies_file": config.get("cookies_file", "./downloads/youtube_cookies.txt"),  # 🔥 直接从config获取
        "errors": [],
        "session_id": "test_workflow_real"
    }
    
    # 打印调试信息
    print(f"   🔍 Initial state user_input: {initial_state.get('user_input', {})}")
    
    print("✅ State准备完成")
    
    # ============================================================
    # 4. 执行workflow (直到第一个interrupt)
    # ============================================================
    
    print("\n" + "="*80)
    print("🚀 执行Workflow (Phase 1)")
    print("="*80 + "\n")
    
    thread_config = {"configurable": {"thread_id": "test_thread_1"}}
    
    # 执行到Human Review前 (interrupt_before=["human_review_1"])
    print("[执行中] Orchestrator → YouTube Crawler → Human Review 1...")
    
    for event in app.stream(initial_state, thread_config):
        node_name = list(event.keys())[0]
        print(f"\n📍 节点执行: {node_name}")
        
        # 调试：打印Orchestrator输出
        if node_name == "orchestrator":
            node_state = list(event.values())[0]
            print(f"   🔍 search_keywords: {node_state.get('search_keywords', 'NOT SET')}")
            print(f"   🔍 search_strategy: {node_state.get('search_strategy', 'NOT SET')}")
    
    # 获取当前state（使用LangGraph API）
    current_state = app.get_state(thread_config)
    state = current_state.values
    
    # ============================================================
    # 5. 处理Human Review (用户交互)
    # ============================================================
    
    print("\n" + "="*80)
    print("🛑 Workflow暂停: Human Review 1")
    print("="*80 + "\n")
    
    videos = state.get("video_list", [])
    
    if not videos:
        print("❌ 没有找到任何候选视频，流程结束")
        return
    
    print(f"\n找到 {len(videos)} 个候选视频:\n")
    
    for i, v in enumerate(videos, 1):
        print(f"{i}. {v.get('title', 'N/A')}")
        print(f"   频道: {v.get('channel_title', 'N/A')}")
        print(f"   观看: {v.get('view_count', 0):,} | 点赞: {v.get('like_count', 0):,}")
        print(f"   时长: {v.get('duration', 'N/A')}秒 | 发布: {v.get('published_at', 'N/A')[:10]}")
        print(f"   视频ID: {v.get('video_id', 'N/A')}")
        print(f"   URL: {v.get('url', 'N/A')}")
        print()
    
    # 用户选择
    print("-" * 80)
    print("请选择要处理的视频 (输入视频编号，多个用逗号分隔，如: 1,3,5)")
    print("-" * 80)
    choice = input(">>> 你的选择: ").strip()
    
    if not choice:
        print("❌ 未选择视频，流程结束")
        return
    
    # 解析用户选择
    try:
        indices = [int(x.strip()) - 1 for x in choice.split(",")]
        selected_videos = [videos[i] for i in indices if 0 <= i < len(videos)]
        
        if not selected_videos:
            print(f"❌ 无效的视频编号，请选择 1-{len(videos)} 之间的数字")
            return
            
    except Exception as e:
        print(f"❌ 输入解析失败: {e}")
        print(f"   你的输入: '{choice}'")
        print(f"   请输入数字编号，多个用逗号分隔")
        return
    
    print(f"\n✅ 你选择了 {len(selected_videos)} 个视频")
    for i, v in enumerate(selected_videos, 1):
        print(f"   {i}. {v['title'][:60]}")
    
    # ✅ 正确方式：使用update_state更新LangGraph的state
    app.update_state(
        thread_config,
        {
            "selected_videos": selected_videos,
            "logs": state.get("logs", []) + [f"[Human Review 1] 用户选择了 {len(selected_videos)} 个视频"],
            # 🔥 重要：确保cookies_file传递下去
            "cookies_file": config.get("cookies_file", "./downloads/youtube_cookies.txt")
        }
    )
    
    # ============================================================
    # 6. 继续执行workflow (Phase 2)
    # ============================================================
    
    print("\n" + "="*80)
    print("🚀 继续执行Workflow (Phase 2)")
    print("="*80 + "\n")
    
    # 从Human Review后继续
    for event in app.stream(None, thread_config):
        print(f"\n📍 节点执行: {list(event.keys())[0]}")
        state = list(event.values())[0]
        
        # 打印关键信息
        node_name = list(event.keys())[0]
        
        if node_name == "cookie_manager":
            cookies_file = state.get("cookies_file")
            if cookies_file:
                print(f"   ✅ Cookies已获取: {cookies_file}")
        
        elif node_name == "download":
            downloaded = state.get("downloaded_videos", [])
            print(f"   ✅ 下载完成: {len(downloaded)} 个视频")
        
        elif node_name == "translation":
            translated = state.get("translated_subtitles", [])
            print(f"   ✅ 翻译完成: {len(translated)} 个字幕")
    
    # ============================================================
    # 7. 测试结果
    # ============================================================
    
    print("\n" + "="*80)
    print("✅ Workflow执行完成")
    print("="*80 + "\n")
    
    print("📊 最终结果:")
    print(f"   选择视频: {len(state.get('selected_videos', []))} 个")
    print(f"   下载视频: {len(state.get('downloaded_videos', []))} 个")
    print(f"   翻译字幕: {len(state.get('translated_subtitles', []))} 个")
    
    # 保存结果
    result = {
        "test_name": "LangGraph Workflow Real Test",
        "selected_videos_count": len(state.get('selected_videos', [])),
        "downloaded_videos_count": len(state.get('downloaded_videos', [])),
        "translated_subtitles_count": len(state.get('translated_subtitles', [])),
        "logs": state.get("logs", []),
        "errors": state.get("errors", [])
    }
    
    with open("test_workflow_real_results.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    
    print(f"\n📁 测试结果已保存: test_workflow_real_results.json")
    
    return state


if __name__ == "__main__":
    test_real_workflow()

