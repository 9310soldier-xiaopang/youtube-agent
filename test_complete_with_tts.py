#!/usr/bin/env python3
"""
完整流程测试：视频剪辑 + 智能语义切分 + TTS音频生成 + 最终合成

流程：
1. Video Edit Agent - 剪辑视频+字幕（已完成，使用现有结果）
2. TTS Text Optimizer Agent - 智能语义切分（使用DeepSeek大模型）
3. TTS Aligned Agent - 为字幕生成TTS音频（使用优化后的切分）
4. Final Merge Agent - 合成视频和音频（去掉原音）
"""

import asyncio
import sys
import logging
from pathlib import Path

# 🔥 配置日志输出
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)  # 输出到标准输出
    ]
)

logger = logging.getLogger(__name__)

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from agents.tts_aligned import TTSAlignedAgent
from agents.tts_text_optimizer import TTSTextOptimizerAgent
from agents.final_merge import FinalMergeAgent
import yaml


async def test_complete_workflow():
    """
    测试完整的视频处理流程
    """
    print("\n" + "="*80)
    print("🎬 完整流程测试：剪辑视频 → TTS音频 → 最终合成")
    print("="*80)
    
    # Mock state（使用Video Edit Agent的输出）
    video_id = "cZsHLYAx8Zc"
    video_dir = f"downloads/AI_Agent/{video_id}-Long Term Memory + RAG + MCP + LangGraph = The Key To Powerful Agentic AI"
    
    # 模拟Video Edit Agent的输出
    # 注意：实际的remapped_subtitles应该从Video Edit Agent获取
    # 这里我们需要重新运行Video Edit Agent来获取remapped_subtitles
    
    print("\n⚠️  注意：需要先运行Video Edit Agent获取remapped_subtitles")
    print("   为了测试，我们需要重新生成字幕数据...")
    
    # 从剪辑后的视频重新生成remapped_subtitles
    # 简化方案：直接读取中文VTT并提取前268秒的字幕
    import json
    
    # 读取中文VTT
    chinese_vtt_file = f"{video_dir}/{video_id}_chinese.vtt"
    
    def parse_vtt(vtt_file):
        """解析VTT文件"""
        with open(vtt_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        entries = []
        lines = content.split('\n')
        i = 0
        
        while i < len(lines):
            line = lines[i].strip()
            
            if '-->' in line:
                time_parts = line.split('-->')
                start_time_str = time_parts[0].strip().split()[0]
                end_time_str = time_parts[1].strip().split()[0]
                
                # 转换为秒数
                def time_to_seconds(t):
                    parts = t.split(':')
                    if len(parts) == 3:
                        return int(parts[0])*3600 + int(parts[1])*60 + float(parts[2])
                    else:
                        return int(parts[0])*60 + float(parts[1])
                
                start_seconds = time_to_seconds(start_time_str)
                end_seconds = time_to_seconds(end_time_str)
                
                # 提取文本
                i += 1
                text_lines = []
                while i < len(lines) and lines[i].strip():
                    text = lines[i].strip()
                    if text:
                        text_lines.append(text)
                    i += 1
                
                if text_lines:
                    entries.append({
                        'start': start_seconds,
                        'end': end_seconds,
                        'text': ' '.join(text_lines)
                    })
            
            i += 1
        
        return entries
    
    # 读取summary获取key_segments
    with open(f'{video_dir}/{video_id}_summary.json', 'r', encoding='utf-8') as f:
        summary = json.load(f)
    
    key_segments = summary['content_analysis']['key_segments']
    
    # 模拟Video Edit Agent的字幕重映射逻辑
    print("\n📝 模拟Video Edit Agent的字幕重映射...")
    logger.info("开始解析VTT文件...")
    all_subtitles = parse_vtt(chinese_vtt_file)
    print(f"   中文VTT共有 {len(all_subtitles)} 条字幕")
    logger.info(f"VTT解析完成：共{len(all_subtitles)}条字幕")
    
    print(f"   关键片段数: {len(key_segments)}")
    logger.info(f"开始重映射{len(key_segments)}个关键片段的字幕...")
    
    remapped_subtitles = []
    current_offset = 0.0
    
    for seg_idx, seg in enumerate(key_segments, 1):
        # 解析时间
        def parse_time(t):
            parts = t.split(':')
            if len(parts) == 3:
                return int(parts[0])*3600 + int(parts[1])*60 + float(parts[2])
            else:
                return int(parts[0])*60 + float(parts[1])
        
        seg_start = parse_time(seg['start_time'])
        seg_end = parse_time(seg['end_time'])
        
        # 筛选segment内的字幕（保留原逻辑，确保不丢数据）
        segment_subtitles = [
            sub for sub in all_subtitles
            if seg_start <= sub['start'] < seg_end or           # 字幕开始在segment内
               seg_start < sub['end'] <= seg_end or             # 字幕结束在segment内
               (sub['start'] <= seg_start and sub['end'] >= seg_end)  # 字幕包含整个segment
        ]
        
        # 重映射时间戳
        for sub in segment_subtitles:
            new_start = (sub['start'] - seg_start) + current_offset
            new_end = (sub['end'] - seg_start) + current_offset
            
            new_start = max(new_start, current_offset)
            new_end = min(new_end, current_offset + (seg_end - seg_start))
            
            remapped_subtitles.append({
                'start': new_start,
                'end': new_end,
                'text': sub['text']
            })
        
        current_offset += (seg_end - seg_start)
        
        if seg_idx <= 3:
            logger.info(f"  片段{seg_idx}: [{seg['start_time']}-{seg['end_time']}] 包含{len(segment_subtitles)}条字幕")
    
    # 🔥 去重：只按text去重（保留第一次出现的，时间戳以第一次为准）
    original_count = len(remapped_subtitles)
    seen_texts = set()
    unique_subtitles = []
    duplicates = []
    
    for sub in remapped_subtitles:
        # 只用text作为唯一标识（因为同一条字幕可能被多个segment选中，重映射后时间戳不同）
        text = sub['text']
        if text not in seen_texts:
            seen_texts.add(text)
            unique_subtitles.append(sub)
        else:
            duplicates.append(text[:50])  # 记录重复的text
    
    remapped_subtitles = unique_subtitles
    
    if duplicates:
        logger.warning(f"⚠️  去重：原{original_count}条 → {len(remapped_subtitles)}条（去除{len(duplicates)}条重复）")
        for i, dup in enumerate(duplicates[:3], 1):  # 只显示前3条
            logger.warning(f"    重复{i}: {dup}...")
    
    print(f"   重映射后共有 {len(remapped_subtitles)} 条字幕")
    logger.info(f"字幕重映射完成：共{len(remapped_subtitles)}条")
    
    # 显示前3条字幕示例
    print("\n   示例字幕（前3条）:")
    for i, sub in enumerate(remapped_subtitles[:3], 1):
        print(f"     [{i}] [{sub['start']:.1f}s-{sub['end']:.1f}s] {sub['text'][:50]}...")
    
    # 构建mock_state（使用全部字幕 + summary信息）
    logger.info("构建测试状态...")
    mock_state = {
        "selected_videos": [
            {
                "video_id": video_id,
                "title": "Long Term Memory + RAG + MCP + LangGraph = The Key To Powerful Agentic AI",
                "edited_video_file": f"{video_dir}/{video_id}_edited.mp4",
                "remapped_subtitles": remapped_subtitles,  # 使用全部字幕
                "summary_output": summary,  # 🔥 添加summary（包含key_segments）
            }
        ],
        "logs": []
    }
    
    try:
        # Step 1: TTS Text Optimizer Agent - 智能语义切分
        print("\n" + "="*80)
        print("🧠 Step 1: TTS Text Optimizer Agent（智能语义切分）")
        print("="*80)
        
        logger.info("初始化TTS Text Optimizer Agent...")
        # 读取配置
        with open('config/config.yaml', 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        optimizer_agent = TTSTextOptimizerAgent(
            api_key=config['deepseek_api_key'],
            base_url=config['deepseek_base_url']
        )
        
        logger.info("开始进行语义切分优化...")
        logger.info("🔥 使用DeepSeek大模型进行智能切分（保证语义完整性）")
        
        state = await optimizer_agent.execute(mock_state)
        logger.info("TTS Text Optimizer Agent执行完成")
        
        # Step 2: TTS Aligned Agent - 生成TTS音频
        print("\n" + "="*80)
        print("🎙️  Step 2: TTS Aligned Agent（生成TTS音频）")
        print("="*80)
        
        logger.info("初始化TTS Aligned Agent...")
        tts_agent = TTSAlignedAgent()
        
        logger.info(f"开始生成TTS音频（共{len(remapped_subtitles)}条字幕）...")
        logger.info("🔥 使用优化后的语义切分 + 超自然大模型音色")
        
        state = await tts_agent.execute(state)
        
        logger.info("TTS Aligned Agent执行完成")
        
        tts_audio_file = state["selected_videos"][0].get("tts_audio_file")
        if not tts_audio_file:
            print("❌ TTS Agent未输出音频文件")
            return
        
        print(f"✅ TTS音频文件: {tts_audio_file}")
        
        # Step 3: Final Merge Agent - 合成视频和音频
        print("\n" + "="*80)
        print("🎬 Step 3: Final Merge Agent（合成视频和音频）")
        print("="*80)
        
        logger.info("初始化Final Merge Agent...")
        final_merge_agent = FinalMergeAgent()
        
        logger.info("开始合成视频和音频（去除原音）...")
        state = await final_merge_agent.execute(state)
        
        logger.info("Final Merge Agent执行完成")
        
        final_video_file = state["selected_videos"][0].get("final_video_file")
        if not final_video_file:
            print("❌ Final Merge Agent未输出最终视频")
            return
        
        print(f"✅ 最终视频文件: {final_video_file}")
        
        print("\n" + "="*80)
        print("🎉 完整流程测试成功！")
        print("="*80)
        print(f"\n播放视频查看效果：")
        print(f"open \"{final_video_file}\"")
        
        return state
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return None


if __name__ == "__main__":
    asyncio.run(test_complete_workflow())

