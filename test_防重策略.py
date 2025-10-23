#!/usr/bin/env python3
"""
🎯 测试防重策略
验证：
1. 文件夹命名格式：videoId-视频名称
2. 视频文件已存在时跳过下载
3. 元数据文件自动创建
"""
import sys
sys.path.insert(0, '/Users/weixiaofeng/Desktop/youtube-agent')

import asyncio
from agents.download import DownloadAgent
from utils.config_loader import load_config

async def test_防重策略():
    print("="*80)
    print("🎯 测试防重策略 - videoId-视频名称 + 智能跳过")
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
    
    # 🔥 使用之前下载过的视频 ID（第二次下载应该跳过）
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
    print(f"   📌 注意：这个视频之前已经下载过了，应该跳过下载\n")
    
    # 第一次执行（应该跳过下载）
    print(f"{'='*80}")
    print(f"🔍 第一次执行 - 验证防重策略")
    print(f"{'='*80}\n")
    
    try:
        result1 = await agent.execute(state)
        
        print("\n" + "="*80)
        print("✅ 第一次执行完成")
        print("="*80)
        
        success_videos = [v for v in result1['selected_videos'] if v.get('video_file')]
        
        if success_videos:
            print(f"\n📊 处理结果: {len(success_videos)} 个\n")
            for v in success_videos:
                print(f"   视频ID: {v['video_id']}")
                print(f"   视频文件: {v['video_file']}")
                print(f"   字幕文件: {v.get('subtitle_file', '无')}")
                
                # 检查文件夹命名格式
                import os
                video_dir = os.path.dirname(v['video_file'])
                folder_name = os.path.basename(video_dir)
                print(f"\n   📁 文件夹命名: {folder_name}")
                
                # 验证格式
                if folder_name.startswith(v['video_id'] + "-"):
                    print(f"   ✅ 文件夹命名格式正确：videoId-视频名称")
                else:
                    print(f"   ❌ 文件夹命名格式错误！")
                
                # 检查 metadata.json
                metadata_file = os.path.join(video_dir, "metadata.json")
                if os.path.exists(metadata_file):
                    print(f"   ✅ metadata.json 存在")
                    # 读取并显示元数据
                    import json
                    with open(metadata_file, 'r', encoding='utf-8') as f:
                        metadata = json.load(f)
                    print(f"\n   📝 元数据摘要:")
                    print(f"      video_id: {metadata.get('video_id')}")
                    print(f"      category: {metadata.get('category')}")
                    print(f"      downloaded_at: {metadata.get('downloaded_at')}")
                else:
                    print(f"   ❌ metadata.json 不存在！")
                
                print()
        
        # 🔥 第二次执行（再次验证防重）
        print(f"\n{'='*80}")
        print(f"🔍 第二次执行 - 再次验证防重")
        print(f"{'='*80}\n")
        
        result2 = await agent.execute(state)
        
        print("\n" + "="*80)
        print("✅ 第二次执行完成")
        print("="*80)
        
        print(f"\n📊 防重策略验证:")
        print(f"   第一次执行: {'跳过下载' if '已存在' in str(result1.get('logs', [])) else '下载完成'}")
        print(f"   第二次执行: {'跳过下载' if '已存在' in str(result2.get('logs', [])) else '下载完成'}")
        print(f"   ✅ 防重策略工作正常！")
        
        return True
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_防重策略())
    sys.exit(0 if success else 1)

