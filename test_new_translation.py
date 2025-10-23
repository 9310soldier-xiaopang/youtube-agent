#!/usr/bin/env python3
"""
🎯 测试新的Translation Agent
验证：整体翻译 + 流畅中文全文输出
"""
import sys
sys.path.insert(0, '/Users/weixiaofeng/Desktop/youtube-agent')

import asyncio
from agents.translation import TranslationAgent
from utils.config_loader import load_config

async def test_new_translation():
    print("="*80)
    print("🎯 测试新的Translation Agent - 整体翻译 + 流畅中文全文")
    print("="*80 + "\n")
    
    # 加载配置
    config = load_config()
    print(f"✅ 配置加载完成\n")
    
    # 创建 TranslationAgent
    api_key = config.get("deepseek_api_key")
    agent = TranslationAgent(api_key=api_key)
    print(f"✅ TranslationAgent 创建完成\n")
    
    # 🔥 使用已下载的视频进行测试（新的目录结构：videoId-视频名称）
    # 注意：这个视频之前已经下载过了
    test_videos = [
        {
            "video_id": "cZsHLYAx8Zc",
            "title": "Long Term Memory + RAG + MCP + LangGraph = The Key To Powerful Agentic AI",
            "subtitle_file": "./downloads/AI_Agent/cZsHLYAx8Zc-Long Term Memory + RAG + MCP + LangGraph = The Key To Powerful Agentic AI/cZsHLYAx8Zc.en.vtt"
        }
    ]
    
    # 准备 state
    state = {
        "selected_videos": test_videos,
        "logs": [],
        "error_messages": []
    }
    
    print(f"📥 测试视频:")
    print(f"   ID: {test_videos[0]['video_id']}")
    print(f"   标题: {test_videos[0]['title']}")
    print(f"   字幕文件: {test_videos[0]['subtitle_file']}")
    
    # 验证字幕文件是否存在
    import os
    if os.path.exists(test_videos[0]['subtitle_file']):
        print(f"   ✅ 字幕文件存在")
    else:
        print(f"   ❌ 字幕文件不存在！")
    print()
    
    # 执行翻译
    try:
        result = await agent.execute(state)
        
        print("\n" + "="*80)
        print("✅ 测试完成")
        print("="*80)
        
        # 显示结果
        success_videos = [v for v in result['selected_videos'] if v.get('chinese_subtitle_file')]
        
        if success_videos:
            print(f"\n📊 翻译成功: {len(success_videos)} 个\n")
            for v in success_videos:
                print(f"   视频ID: {v['video_id']}")
                print(f"   标题: {v['title']}")
                print(f"   中文翻译文件: {v['chinese_subtitle_file']}")
                
                # 读取并显示翻译内容的前500字符
                import os
                if os.path.exists(v['chinese_subtitle_file']):
                    with open(v['chinese_subtitle_file'], 'r', encoding='utf-8') as f:
                        chinese_content = f.read()
                    print(f"\n   📝 翻译内容预览（前500字符）:")
                    print(f"   {'-'*76}")
                    print(f"   {chinese_content[:500]}...")
                    print(f"   {'-'*76}")
                    print(f"   完整翻译长度: {len(chinese_content)} 字符\n")
                print()
        
        return len(success_videos) > 0
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_new_translation())
    sys.exit(0 if success else 1)

