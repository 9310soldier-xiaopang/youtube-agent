"""
测试TTS智能分组方案
对比原方案（一口气读完）和新方案（智能分组+静音）的效果
"""

import asyncio
import os
import sys
import yaml
from agents.tts_aligned import TTSAlignedAgent

def test_intelligent_grouping():
    """测试智能分组函数"""
    agent = TTSAlignedAgent()
    
    # 测试用例1：多个短句子
    text1 = "AI技术发展迅速。机器学习是核心。未来可期。深度学习很重要。神经网络是基础。算法不断优化。数据是关键。模型越来越大。"
    print("=" * 80)
    print("测试用例1：多个短句子")
    print(f"原文: {text1}")
    print(f"长度: {len(text1)}字符")
    groups1 = agent._segment_text_by_sentences(text1, min_len=50, max_len=100)
    print(f"\n分组结果 ({len(groups1)}组):")
    for i, group in enumerate(groups1, 1):
        print(f"  [{i}] ({len(group)}字) {group}")
    
    # 测试用例2：长短句混合
    text2 = "今天的视频主要讲解人工智能的基本概念。首先我们需要了解什么是机器学习，它是人工智能的一个重要分支。然后我们会介绍深度学习。最后讨论应用场景。总结一下今天的内容，希望大家有所收获。"
    print("\n" + "=" * 80)
    print("测试用例2：长短句混合")
    print(f"原文: {text2}")
    print(f"长度: {len(text2)}字符")
    groups2 = agent._segment_text_by_sentences(text2, min_len=100, max_len=200)
    print(f"\n分组结果 ({len(groups2)}组):")
    for i, group in enumerate(groups2, 1):
        print(f"  [{i}] ({len(group)}字) {group}")
    
    # 测试用例3：超长句子
    text3 = "在现代社会中，人工智能技术已经渗透到我们生活的方方面面，从智能手机到自动驾驶汽车，从语音助手到推荐系统，AI正在改变着我们的生活方式和工作方式，这不仅提高了效率，也带来了新的挑战和机遇。同时，我们也需要关注AI技术的伦理问题和安全问题，确保技术发展能够真正造福人类社会。"
    print("\n" + "=" * 80)
    print("测试用例3：超长句子")
    print(f"原文: {text3}")
    print(f"长度: {len(text3)}字符")
    groups3 = agent._segment_text_by_sentences(text3, min_len=100, max_len=200)
    print(f"\n分组结果 ({len(groups3)}组):")
    for i, group in enumerate(groups3, 1):
        print(f"  [{i}] ({len(group)}字) {group}")
    
    # 测试用例4：真实场景（YouTube视频字幕）
    text4 = "大家好，欢迎来到今天的视频。今天我们要讨论的主题是深度学习在计算机视觉中的应用。首先让我们回顾一下卷积神经网络的基本原理，它是如何通过卷积层、池化层和全连接层来提取图像特征的。接下来我们会详细讲解ResNet残差网络的设计思想，以及它是如何解决深层网络训练困难的问题。最后，我们会通过一个实际案例来展示如何使用深度学习模型进行图像分类。希望这个视频对大家有所帮助，如果喜欢请点赞关注。"
    print("\n" + "=" * 80)
    print("测试用例4：真实场景（YouTube视频字幕）")
    print(f"原文: {text4}")
    print(f"长度: {len(text4)}字符")
    groups4 = agent._segment_text_by_sentences(text4, min_len=100, max_len=200)
    print(f"\n分组结果 ({len(groups4)}组):")
    for i, group in enumerate(groups4, 1):
        print(f"  [{i}] ({len(group)}字) {group}")
    
    print("\n" + "=" * 80)
    print("✅ 智能分组测试完成")
    print("\n📊 分组统计:")
    print(f"  - 测试用例1: {len(groups1)}组 (平均{sum(len(g) for g in groups1)/len(groups1):.0f}字/组)")
    print(f"  - 测试用例2: {len(groups2)}组 (平均{sum(len(g) for g in groups2)/len(groups2):.0f}字/组)")
    print(f"  - 测试用例3: {len(groups3)}组 (平均{sum(len(g) for g in groups3)/len(groups3):.0f}字/组)")
    print(f"  - 测试用例4: {len(groups4)}组 (平均{sum(len(g) for g in groups4)/len(groups4):.0f}字/组)")


async def test_tts_generation():
    """测试实际TTS生成（需要腾讯云配置）"""
    print("\n" + "=" * 80)
    print("🎙️  测试实际TTS生成（智能分组 + 静音插入）")
    print("=" * 80)
    
    agent = TTSAlignedAgent()
    
    # 模拟一个segment的字幕
    subtitles = [
        {"start": 0.0, "end": 3.5, "text": "大家好，欢迎来到今天的视频。"},
        {"start": 3.5, "end": 8.2, "text": "今天我们要讨论的主题是人工智能技术的最新进展。"},
        {"start": 8.2, "end": 12.8, "text": "首先让我们看一下深度学习在自然语言处理中的应用。"},
        {"start": 12.8, "end": 17.5, "text": "然后我们会详细介绍大语言模型的工作原理。"},
        {"start": 17.5, "end": 21.0, "text": "希望这个视频对大家有所帮助。"}
    ]
    
    print(f"\n📝 模拟字幕: {len(subtitles)}条")
    for sub in subtitles:
        print(f"  [{sub['start']:.1f}s-{sub['end']:.1f}s] {sub['text']}")
    
    import tempfile
    temp_dir = tempfile.mkdtemp(prefix="tts_test_")
    
    try:
        print(f"\n🔄 开始生成TTS音频...")
        audio_file = agent._generate_audio_for_segment(
            subtitles=subtitles,
            segment_idx=1,
            temp_dir=temp_dir
        )
        
        print(f"\n✅ TTS音频已生成: {audio_file}")
        
        # 获取音频时长
        duration = agent._get_audio_duration(audio_file)
        print(f"   音频时长: {duration:.1f}秒")
        
        # 计算原始字幕时长
        total_subtitle_duration = subtitles[-1]['end'] - subtitles[0]['start']
        print(f"   字幕时长: {total_subtitle_duration:.1f}秒")
        
        print(f"\n🎉 测试完成！请播放音频文件检查效果：")
        print(f"   {audio_file}")
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # 保留临时文件供检查
        print(f"\n📁 临时文件保留在: {temp_dir}")
        print("   （请手动删除）")


def main():
    """主函数"""
    print("=" * 80)
    print("🔥 TTS智能分组方案测试")
    print("=" * 80)
    print()
    print("测试内容：")
    print("  1. 智能分组函数测试（验证分组逻辑）")
    print("  2. 实际TTS生成测试（验证音频效果）")
    print()
    
    # 测试1：智能分组函数
    print("【测试1】智能分组函数")
    test_intelligent_grouping()
    
    # 测试2：实际TTS生成
    print("\n" + "=" * 80)
    choice = input("\n是否继续测试实际TTS生成？（需要腾讯云配置，会产生少量费用）(y/N): ")
    
    if choice.lower() == 'y':
        asyncio.run(test_tts_generation())
    else:
        print("⏭️  跳过实际TTS生成测试")
    
    print("\n" + "=" * 80)
    print("✅ 所有测试完成！")
    print("=" * 80)


if __name__ == "__main__":
    main()

