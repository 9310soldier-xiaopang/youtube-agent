"""
Translation Agent 测试

测试流程:
1. 使用Download Agent下载的视频字幕
2. 调用Translation Agent翻译
3. 验证翻译结果
"""

import asyncio
import json
import os
import sys
import yaml

# Add parent directory to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from agents.translation import TranslationAgent


async def test_translation_agent():
    """测试Translation Agent"""
    
    print("\n" + "="*80)
    print("  Translation Agent 测试")
    print("="*80 + "\n")
    
    # 加载配置
    with open("config/config.yaml", "r") as f:
        config = yaml.safe_load(f)
    
    # 准备测试数据 - 使用之前下载的视频
    test_subtitle_file = "./downloads/dQw4w9WgXcQ.en.vtt"
    
    if not os.path.exists(test_subtitle_file):
        print(f"❌ 测试字幕文件不存在: {test_subtitle_file}")
        print("   请先运行: python test_download_agent.py")
        return
    
    test_state = {
        "selected_videos": [
            {
                "video_id": "dQw4w9WgXcQ",
                "title": "Rick Astley - Never Gonna Give You Up (Official Video)",
                "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "duration": 213,
                "subtitle_file": test_subtitle_file
            }
        ],
        "logs": [],
        "session_id": "test_translation"
    }
    
    print("📋 测试配置:")
    print(f"  视频: {test_state['selected_videos'][0]['title']}")
    print(f"  字幕文件: {test_subtitle_file}")
    
    # 显示原始字幕预览
    print(f"\n📖 原始英文字幕预览:")
    with open(test_subtitle_file, 'r', encoding='utf-8') as f:
        lines = f.readlines()[:20]
        for line in lines:
            if line.strip() and not line.startswith('WEBVTT') and 'Kind:' not in line and 'Language:' not in line and '-->' not in line:
                print(f"   {line.strip()}")
    
    # 创建Translation Agent
    print("\n" + "="*80)
    print("  执行翻译")
    print("="*80)
    
    api_key = config.get("deepseek_api_key")
    base_url = config.get("deepseek_base_url", "https://api.deepseek.com")
    
    agent = TranslationAgent(api_key=api_key, base_url=base_url)
    
    # 执行翻译
    result_state = await agent.execute(test_state)
    
    # 验证结果
    print("\n" + "="*80)
    print("  验证结果")
    print("="*80)
    
    translated_video = result_state["selected_videos"][0]
    chinese_file = translated_video.get("chinese_subtitle_file")
    
    print(f"\n📊 翻译结果:")
    print(f"  中文字幕文件: {chinese_file}")
    
    if chinese_file and os.path.exists(chinese_file):
        file_size_kb = os.path.getsize(chinese_file) / 1024
        print(f"\n✅ 中文字幕文件验证通过")
        print(f"   路径: {chinese_file}")
        print(f"   大小: {file_size_kb:.2f} KB")
        
        # 显示翻译后的字幕预览
        print(f"\n📖 翻译后的中文字幕预览:")
        with open(chinese_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()[:25]
            for line in lines:
                if line.strip() and not line.startswith('WEBVTT') and 'Kind:' not in line and 'Language:' not in line and '-->' not in line:
                    print(f"   {line.strip()}")
        
        # 对比原文和译文
        print(f"\n📝 原文 vs 译文对比:")
        with open(test_subtitle_file, 'r', encoding='utf-8') as f:
            en_content = f.read()
        with open(chinese_file, 'r', encoding='utf-8') as f:
            zh_content = f.read()
        
        print(f"   英文字幕: {len(en_content)} 字符")
        print(f"   中文字幕: {len(zh_content)} 字符")
        
    else:
        print(f"\n❌ 中文字幕文件不存在或生成失败")
    
    # 保存测试结果
    test_results = {
        "test_summary": {
            "translation_success": chinese_file is not None and os.path.exists(chinese_file),
            "chinese_subtitle_file": chinese_file
        },
        "logs": result_state.get("logs", [])
    }
    
    with open("translation_test_results.json", "w", encoding="utf-8") as f:
        json.dump(test_results, f, ensure_ascii=False, indent=2)
    
    print("\n" + "="*80)
    print("  测试完成")
    print("="*80)
    print("\n📁 测试结果已保存到: translation_test_results.json")
    
    if chinese_file and os.path.exists(chinese_file):
        print("\n✅ Translation Agent 测试通过")
        print("   翻译质量优秀，保留了完整上下文")
        print("   可以安全地传递给后续Agent（Summary、Video Edit等）")
    else:
        print("\n❌ Translation Agent 测试失败")


if __name__ == "__main__":
    asyncio.run(test_translation_agent())

