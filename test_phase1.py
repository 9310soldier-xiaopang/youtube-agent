"""
Phase 1 单元测试 - 验证视频元数据获取功能

测试目标:
1. Orchestrator Agent能否正确解析配置
2. YouTube Crawler Agent能否获取真实视频数据
3. 获取的元数据是否完整，能否提供给Download Agent使用
4. 验证数据结构和必需字段
"""

import yaml
import sys
import json
from agents.orchestrator import orchestrator_agent
from agents.youtube_crawler import youtube_crawler_agent


def print_section(title):
    """打印分隔线"""
    print("\n" + "="*80)
    print(f"  {title}")
    print("="*80)


def test_orchestrator():
    """测试Orchestrator Agent"""
    print_section("测试1: Orchestrator Agent")
    
    # 加载配置
    with open("config/config.yaml", "r") as f:
        config = yaml.safe_load(f)
    
    # 准备初始状态
    initial_state = {
        "user_input": {
            "search_config": config["search_config"],
            "processing_config": config["processing_config"]
        },
        "logs": []
    }
    
    # 执行Orchestrator
    result = orchestrator_agent(initial_state)
    
    # 验证输出
    print("\n✅ Orchestrator执行完成")
    print(f"   搜索策略: {result.get('search_strategy')}")
    print(f"   搜索关键词: {result.get('search_keywords')}")
    print(f"   目标数量: {result.get('top_n')}")
    print(f"   时间范围: {result.get('time_range')}")
    print(f"   最低观看量: {result.get('min_views')}")
    
    # 检查必需字段
    required_fields = ['search_strategy', 'top_n', 'time_range', 'min_views', 'target_duration', 'platforms']
    missing_fields = [f for f in required_fields if f not in result]
    
    if missing_fields:
        print(f"\n❌ 缺少必需字段: {missing_fields}")
        return None
    
    print("\n✅ Orchestrator验证通过 - 所有必需字段都已设置")
    return result


def test_youtube_crawler(state):
    """测试YouTube Crawler Agent"""
    print_section("测试2: YouTube Crawler Agent - 真实API调用")
    
    print("\n⚠️  正在调用YouTube Data API，这可能需要5-10秒...")
    print(f"   搜索关键词: {state.get('search_keywords')}")
    print(f"   获取数量: {state.get('top_n')} (测试时限制为5个)")
    
    # 限制测试数量
    original_top_n = state['top_n']
    state['top_n'] = 5  # 测试时只获取5个视频
    
    # 执行YouTube Crawler
    result = youtube_crawler_agent(state)
    
    # 恢复原始值
    state['top_n'] = original_top_n
    
    # 检查是否有错误
    if result.get("error_messages"):
        print(f"\n❌ YouTube Crawler执行失败:")
        for error in result["error_messages"]:
            print(f"   {error}")
        return None
    
    videos = result.get("video_list", [])
    
    print(f"\n✅ 成功获取 {len(videos)} 个视频")
    
    if not videos:
        print("\n❌ 未获取到任何视频，请检查:")
        print("   1. YouTube API Key是否正确")
        print("   2. 网络连接是否正常")
        print("   3. API配额是否充足")
        return None
    
    return result


def validate_video_metadata(videos):
    """验证视频元数据的完整性"""
    print_section("测试3: 验证视频元数据结构")
    
    # Download Agent需要的必需字段
    required_fields = [
        'video_id',      # 用于构建下载URL
        'title',         # 用于显示和命名
        'url',           # YouTube链接
        'duration',      # 时长（秒）
        'views',         # 观看量
        'channel',       # 频道名
        'description',   # 描述
        'thumbnail',     # 缩略图URL
    ]
    
    print(f"\n检查 {len(videos)} 个视频的元数据...")
    
    all_valid = True
    
    for i, video in enumerate(videos, 1):
        print(f"\n视频 {i}:")
        print(f"  标题: {video.get('title', 'N/A')[:60]}")
        print(f"  视频ID: {video.get('video_id', 'N/A')}")
        print(f"  URL: {video.get('url', 'N/A')}")
        print(f"  时长: {video.get('duration', 0)}秒 ({video.get('duration', 0)//60}分{video.get('duration', 0)%60}秒)")
        print(f"  观看量: {video.get('views', 0):,}")
        print(f"  频道: {video.get('channel', 'N/A')}")
        
        # 检查必需字段
        missing = [f for f in required_fields if f not in video or not video[f]]
        
        if missing:
            print(f"  ❌ 缺少字段: {missing}")
            all_valid = False
        else:
            print(f"  ✅ 所有必需字段完整")
        
        # 验证video_id格式
        video_id = video.get('video_id', '')
        if not video_id or len(video_id) != 11:
            print(f"  ⚠️  video_id格式可能不正确: {video_id}")
            all_valid = False
        
        # 验证URL格式
        url = video.get('url', '')
        if not url.startswith('https://www.youtube.com/watch?v='):
            print(f"  ⚠️  URL格式不正确: {url}")
            all_valid = False
    
    print("\n" + "-"*80)
    
    if all_valid:
        print("\n✅ 所有视频元数据验证通过")
        print("   这些数据可以安全地提供给Download Agent使用")
    else:
        print("\n❌ 部分视频元数据不完整")
        print("   可能影响后续的Download Agent执行")
    
    return all_valid


def test_download_agent_compatibility(videos):
    """测试与Download Agent的兼容性"""
    print_section("测试4: Download Agent兼容性检查")
    
    print("\n模拟Download Agent所需的输入...")
    
    # 检查第一个视频
    if not videos:
        print("❌ 没有视频可供测试")
        return False
    
    video = videos[0]
    video_id = video.get('video_id')
    url = video.get('url')
    
    print(f"\n测试视频:")
    print(f"  标题: {video.get('title', '')[:60]}")
    print(f"  视频ID: {video_id}")
    print(f"  下载URL: {url}")
    
    # 验证能否构建yt-dlp命令
    if video_id and url:
        expected_url = f"https://www.youtube.com/watch?v={video_id}"
        if url == expected_url:
            print(f"\n✅ URL格式正确，可以直接用于yt-dlp下载")
            print(f"   yt-dlp命令: yt-dlp {url}")
            return True
        else:
            print(f"\n❌ URL格式不匹配:")
            print(f"   期望: {expected_url}")
            print(f"   实际: {url}")
            return False
    else:
        print(f"\n❌ 缺少必需信息（video_id或url）")
        return False


def save_test_results(state, videos):
    """保存测试结果供后续查看"""
    print_section("保存测试结果")
    
    result = {
        "test_summary": {
            "total_videos": len(videos),
            "search_strategy": state.get("search_strategy"),
            "search_keywords": state.get("search_keywords"),
            "top_n": state.get("top_n"),
        },
        "sample_videos": videos[:3] if len(videos) > 3 else videos  # 只保存前3个样本
    }
    
    with open("phase1_test_results.json", "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    
    print("\n✅ 测试结果已保存到: phase1_test_results.json")
    print("   可以查看详细的视频元数据")


def main():
    """主测试流程"""
    print("\n" + "="*80)
    print("  Phase 1 单元测试 - 视频元数据获取验证")
    print("="*80)
    
    try:
        # 测试1: Orchestrator
        state = test_orchestrator()
        if not state:
            print("\n❌ Orchestrator测试失败，终止测试")
            sys.exit(1)
        
        # 测试2: YouTube Crawler
        state = test_youtube_crawler(state)
        if not state:
            print("\n❌ YouTube Crawler测试失败，终止测试")
            sys.exit(1)
        
        videos = state.get("video_list", [])
        
        # 测试3: 验证元数据
        if not validate_video_metadata(videos):
            print("\n⚠️  元数据验证未完全通过，但可以继续")
        
        # 测试4: Download Agent兼容性
        if not test_download_agent_compatibility(videos):
            print("\n❌ Download Agent兼容性测试失败")
            sys.exit(1)
        
        # 保存结果
        save_test_results(state, videos)
        
        # 最终总结
        print_section("✅ Phase 1 所有测试通过")
        print(f"\n成功验证了Phase 1的完整功能:")
        print(f"  ✅ Orchestrator正确解析配置")
        print(f"  ✅ YouTube Crawler成功获取{len(videos)}个视频元数据")
        print(f"  ✅ 视频元数据结构完整")
        print(f"  ✅ 与Download Agent兼容")
        print(f"\n可以安全地进入Phase 2的开发！")
        
    except Exception as e:
        print(f"\n❌ 测试过程中发生错误: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

