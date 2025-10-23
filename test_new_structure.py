#!/usr/bin/env python3
"""
🎯 测试新的目录结构
验证：分类/视频标题/文件 + metadata.json
"""
import sys
sys.path.insert(0, '/Users/weixiaofeng/Desktop/youtube-agent')

import asyncio
from agents.download import DownloadAgent
from utils.config_loader import load_config

async def test_new_structure():
    print("="*80)
    print("🎯 测试新的目录结构")
    print("="*80 + "\n")
    
    # 加载配置
    config = load_config()
    print(f"✅ 配置加载完成\n")
    
    # 创建 DownloadAgent
    output_dir = config.get("output_dirs", {}).get("videos", "./downloads")
    agent = DownloadAgent(output_dir)
    agent.cookies_file = config.get("cookies_file")
    print(f"✅ DownloadAgent 创建完成")
    print(f"   输出目录: {output_dir}")
    print(f"   Cookies: {agent.cookies_file}\n")
    
    # 准备测试视频（包含完整的视频信息）
    test_videos = [
        {
            "video_id": "cZsHLYAx8Zc",
            "title": "Long Term Memory + RAG + MCP + LangGraph = The Key To Powerful Agentic AI",
            "channel_title": "Gao Dalie (高達烈)",
            "view_count": 1104,
            "like_count": 56,
            "comment_count": 12
        }
    ]
    
    # 准备 state
    state = {
        "selected_videos": test_videos,
        "cookies_file": config.get("cookies_file"),
        "logs": [],
        "error_messages": []
    }
    
    print(f"📥 测试视频:")
    print(f"   ID: {test_videos[0]['video_id']}")
    print(f"   标题: {test_videos[0]['title']}")
    print(f"   频道: {test_videos[0]['channel_title']}\n")
    
    # 执行下载
    try:
        result = await agent.execute(state)
        
        print("\n" + "="*80)
        print("✅ 测试完成")
        print("="*80)
        
        # 显示结果
        success_videos = [v for v in result['selected_videos'] if v.get('video_file')]
        
        if success_videos:
            print(f"\n📊 下载成功: {len(success_videos)} 个\n")
            for v in success_videos:
                print(f"   视频ID: {v['video_id']}")
                print(f"   标题: {v['title']}")
                print(f"   视频文件: {v['video_file']}")
                print(f"   字幕文件: {v.get('subtitle_file', '无')}")
                
                # 检查 metadata.json
                import os
                video_dir = os.path.dirname(v['video_file'])
                metadata_file = os.path.join(video_dir, "metadata.json")
                if os.path.exists(metadata_file):
                    print(f"   元数据: {metadata_file}")
                    # 读取并显示元数据
                    import json
                    with open(metadata_file, 'r', encoding='utf-8') as f:
                        metadata = json.load(f)
                    print(f"\n   📝 元数据内容:")
                    for key, value in metadata.items():
                        print(f"      {key}: {value}")
                print()
        
        return len(success_videos) > 0
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_new_structure())
    sys.exit(0 if success else 1)

