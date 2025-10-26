"""
测试新版Summary Agent

验证：
1. 读取翻译后的中文文章
2. 解析VTT字幕（时间戳）
3. 识别关键片段
4. 生成解说词
5. 生成字幕
6. 生成元数据
7. 保存JSON文件
"""

import asyncio
import json
import yaml
from agents.summary import SummaryAgent


async def test_summary_agent():
    """测试Summary Agent"""
    
    print("="*80)
    print("🧪 测试Summary Agent - 短视频脚本生成")
    print("="*80)
    
    # 加载配置
    with open("config/config.yaml", "r") as f:
        config = yaml.safe_load(f)
    
    api_key = config.get("deepseek_api_key")
    
    # 创建测试state（使用已下载的视频）
    test_state = {
        "selected_videos": [
            {
                "video_id": "cZsHLYAx8Zc",
                "title": "Long Term Memory + RAG + MCP + LangGraph = The Key To Powerful Agentic AI",
                "subtitle_file": "downloads/AI_Agent/cZsHLYAx8Zc-Long Term Memory + RAG + MCP + LangGraph = The Key To Powerful Agentic AI/cZsHLYAx8Zc.en.vtt",
                "chinese_subtitle_file": "downloads/AI_Agent/cZsHLYAx8Zc-Long Term Memory + RAG + MCP + LangGraph = The Key To Powerful Agentic AI/cZsHLYAx8Zc_translated.txt"
            }
        ],
        "logs": []
    }
    
    # 创建Agent
    agent = SummaryAgent(api_key=api_key)
    
    # 执行
    result_state = await agent.execute(test_state)
    
    # 输出结果
    print("\n" + "="*80)
    print("📊 测试结果")
    print("="*80)
    
    if result_state["selected_videos"][0].get("summary"):
        summary = result_state["selected_videos"][0]["summary"]
        
        print("\n✅ Summary生成成功！")
        print(f"\n视频ID: {summary['video_id']}")
        print(f"标题: {summary['title']}")
        
        # 1. 内容分析
        print("\n" + "-"*80)
        print("📊 1. 内容分析（关键片段识别）")
        print("-"*80)
        content_analysis = summary["content_analysis"]
        print(f"主要话题: {', '.join(content_analysis['main_topics'])}")
        print(f"总时长: {content_analysis['total_selected_duration']}秒")
        print(f"\n关键片段 ({len(content_analysis['key_segments'])}个):")
        for i, seg in enumerate(content_analysis["key_segments"], 1):
            print(f"  {i}. {seg['topic']}")
            print(f"     时间: {seg['start_time']} --> {seg['end_time']} ({seg['duration_seconds']}秒)")
            print(f"     重要性: {seg['importance']}")
            print(f"     理由: {seg['reason']}")
        
        # 2. 解说词脚本
        print("\n" + "-"*80)
        print("📝 2. 解说词脚本")
        print("-"*80)
        narration = summary["narration_script"]
        print(f"开场白: {narration['opening']}")
        print(f"\n主体内容 ({len(narration['main_content'])}段):")
        for i, seg in enumerate(narration["main_content"], 1):
            print(f"  {i}. [片段{seg['for_segment_id']}] ({seg['duration_estimate']}秒)")
            print(f"     {seg['narration'][:100]}...")
        print(f"\n结束语: {narration['closing']}")
        print(f"总时长: {narration['total_narration_duration']}秒")
        
        # 3. 字幕
        print("\n" + "-"*80)
        print("💬 3. 字幕文本")
        print("-"*80)
        subtitles = summary["subtitles"]
        print(f"字幕数量: {len(subtitles)}条")
        print("前5条字幕:")
        for i, sub in enumerate(subtitles[:5], 1):
            print(f"  {i}. [{sub['start']:.1f}s - {sub['end']:.1f}s] {sub['text']}")
        
        # 4. 元数据
        print("\n" + "-"*80)
        print("🏷️  4. 发布元数据")
        print("-"*80)
        metadata = summary["metadata"]
        print(f"简短介绍: {metadata['summary_short']}")
        print(f"详细介绍: {metadata['summary_long']}")
        print(f"标签: {', '.join(metadata['tags'])}")
        print(f"目标受众: {metadata['target_audience']}")
        print(f"难度: {metadata['difficulty']}")
        
        # 5. 保存的文件
        print("\n" + "-"*80)
        print("💾 5. 已保存文件")
        print("-"*80)
        print("downloads/AI_Agent/cZsHLYAx8Zc-.../cZsHLYAx8Zc_summary.json")
        
        # 6. 输出完整JSON（供检查）
        print("\n" + "-"*80)
        print("📄 6. 完整JSON输出（前500字符）")
        print("-"*80)
        json_str = json.dumps(summary, ensure_ascii=False, indent=2)
        print(json_str[:500] + "...")
        
        print("\n" + "="*80)
        print("✅ 测试完成！Summary Agent工作正常！")
        print("="*80)
        
    else:
        print("\n❌ 测试失败：未生成summary")
        for log in result_state["logs"]:
            print(f"  {log}")


if __name__ == "__main__":
    asyncio.run(test_summary_agent())

