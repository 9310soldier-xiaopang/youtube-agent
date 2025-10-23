#!/usr/bin/env python3
"""
🎯 自动化下载测试
直接测试 DownloadAgent 是否能正常下载
"""
import sys
sys.path.insert(0, '/Users/weixiaofeng/Desktop/youtube-agent')

import asyncio
from agents.download import DownloadAgent
from utils.config_loader import load_config

async def test_auto_download():
    print("="*80)
    print("🎯 自动化下载测试")
    print("="*80 + "\n")
    
    # 加载配置
    config = load_config()
    print(f"✅ 配置加载完成")
    print(f"   Cookies文件: {config.get('cookies_file')}\n")
    
    # 创建 DownloadAgent（传入output_dir路径，不是config字典）
    output_dir = config.get("output_dirs", {}).get("videos", "./downloads")
    agent = DownloadAgent(output_dir)
    # 🔥 重要：设置cookies_file
    agent.cookies_file = config.get("cookies_file")
    print(f"✅ DownloadAgent 创建完成")
    print(f"   Output Dir: {output_dir}")
    print(f"   Cookies File: {agent.cookies_file}\n")
    
    # 准备测试视频
    test_videos = [
        {
            "video_id": "cZsHLYAx8Zc",
            "title": "Long Term Memory + RAG + MCP + LangGraph = The Key To Powerful Agentic AI",
            "channel_title": "Gao Dalie (高達烈)",
            "view_count": 1104
        }
    ]
    
    # 准备 state
    state = {
        "selected_videos": test_videos,
        "cookies_file": config.get("cookies_file"),
        "logs": [],
        "error_messages": []
    }
    
    print(f"📥 开始下载测试视频:")
    print(f"   视频ID: {test_videos[0]['video_id']}")
    print(f"   标题: {test_videos[0]['title']}")
    print(f"   Cookies: {state['cookies_file']}\n")
    
    # 执行下载
    try:
        result = await agent.execute(state)
        
        print("\n" + "="*80)
        print("✅ 下载测试完成")
        print("="*80)
        
        # 统计成功和失败
        success_videos = [v for v in result['selected_videos'] if v.get('video_file')]
        failed_videos = [v for v in result['selected_videos'] if not v.get('video_file')]
        
        print(f"\n📊 下载结果:")
        print(f"   下载成功: {len(success_videos)} 个")
        print(f"   下载失败: {len(failed_videos)} 个")
        
        for i, video in enumerate(success_videos, 1):
            print(f"\n   [{i}] {video['title']}")
            print(f"       视频ID: {video['video_id']}")
            print(f"       视频文件: {video.get('video_file', 'N/A')}")
            print(f"       字幕文件: {video.get('subtitle_file', '无字幕')}")
        
        print(f"\n📝 日志:")
        for log in result['logs']:
            print(f"   {log}")
        
        if result.get('error_messages'):
            print(f"\n❌ 错误:")
            for error in result['error_messages']:
                print(f"   {error}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ 下载失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_auto_download())
    sys.exit(0 if success else 1)

