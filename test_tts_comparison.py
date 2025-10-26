"""
TTS方案对比测试

测试3个方案：
1. ChatTTS（免费，无需API Key）
2. 腾讯云TTS（需要API Key）
3. 阿里云CosyVoice（需要API Key）

使用方法：
python test_tts_comparison.py --method chattts
python test_tts_comparison.py --method tencent
python test_tts_comparison.py --method aliyun
"""

import asyncio
import os
import json
import logging
import argparse

from agents.tts_chattts import ChatTTSAgent
from agents.tts_tencent import TencentTTSAgent
from agents.tts_aliyun import AliyunTTSAgent

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

async def test_tts(method: str):
    """
    测试指定的TTS方案
    
    Args:
        method: 方案名称（chattts/tencent/aliyun）
    """
    print("="*100)
    print(f"🧪 测试TTS方案: {method.upper()}")
    print("="*100)
    
    # 模拟state
    mock_video_id = "cZsHLYAx8Zc"
    mock_title = "Long Term Memory + RAG + MCP + LangGraph = The Key To Powerful Agentic AI"
    mock_video_dir = f"downloads/AI_Agent/{mock_video_id}-Long Term Memory + RAG + MCP + LangGraph = The Key To Powerful Agentic AI"
    
    # 检查文件
    mock_video_file = os.path.join(mock_video_dir, f"{mock_video_id}.mp4")
    mock_summary_file = os.path.join(mock_video_dir, f"{mock_video_id}_summary.json")
    
    if not os.path.exists(mock_video_file):
        print(f"❌ 原视频不存在: {mock_video_file}")
        return
    
    if not os.path.exists(mock_summary_file):
        print(f"❌ Summary文件不存在: {mock_summary_file}")
        return
    
    # 读取summary
    with open(mock_summary_file, 'r', encoding='utf-8') as f:
        summary_output = json.load(f)
    
    print(f"\n✅ 找到原视频: {mock_video_file}")
    print(f"✅ 找到Summary: {mock_summary_file}")
    
    # 初始化state
    mock_state = {
        "selected_videos": [
            {
                "video_id": mock_video_id,
                "title": mock_title,
                "video_file": mock_video_file,
                "summary": summary_output,
                "description": "",
                "duration": 720
            }
        ],
        "logs": []
    }
    
    # 选择TTS Agent
    try:
        if method == "chattts":
            agent = ChatTTSAgent()
        elif method == "tencent":
            agent = TencentTTSAgent()
        elif method == "aliyun":
            agent = AliyunTTSAgent()
        else:
            print(f"❌ 未知的TTS方案: {method}")
            print("支持的方案: chattts, tencent, aliyun")
            return
        
        # 执行TTS
        print("\n" + "="*100)
        print(f"🎤 开始生成配音: {method.upper()}")
        print("="*100)
        
        result_state = await agent.execute(mock_state)
        
        # 结果
        print("\n" + "="*100)
        print(f"🎉 测试结果: {method.upper()}")
        print("="*100)
        
        if result_state["selected_videos"][0].get("narration_audio_file"):
            audio_file = result_state["selected_videos"][0]["narration_audio_file"]
            print(f"✅ 配音生成成功！")
            print(f"\n📄 文件信息：")
            print(f"   配音音频: {audio_file}")
            
            # 文件大小
            if os.path.exists(audio_file):
                file_size = os.path.getsize(audio_file) / 1024
                print(f"\n📊 音频信息：")
                print(f"   文件大小: {file_size:.2f} KB")
                print(f"   ✅ 可以播放试听")
            
            print(f"\n📝 播放命令：")
            print(f"   open \"{audio_file}\"")
            print(f"   或")
            print(f"   vlc \"{audio_file}\"")
        else:
            print("❌ 配音生成失败")
            if "error_messages" in result_state:
                for error in result_state["error_messages"]:
                    print(f"   错误: {error}")
        
        print("\n" + "="*100)
        print("✅ 测试完成！")
        print("="*100)
        
    except ValueError as e:
        print(f"\n❌ 配置错误: {e}")
        print(f"\n💡 解决方案:")
        if method == "chattts":
            print("   ChatTTS无需配置，请检查是否正确安装")
        elif method == "tencent":
            print("   1. 访问: https://console.cloud.tencent.com/cam/capi")
            print("   2. 获取 SecretId 和 SecretKey")
            print("   3. 在 config/config.yaml 中配置:")
            print("      tencent_tts:")
            print("        secret_id: \"你的SecretId\"")
            print("        secret_key: \"你的SecretKey\"")
        elif method == "aliyun":
            print("   1. 访问: https://dashscope.console.aliyun.com/apiKey")
            print("   2. 获取 API Key")
            print("   3. 在 config/config.yaml 中配置:")
            print("      aliyun_tts:")
            print("        api_key: \"你的API Key\"")
    except Exception as e:
        print(f"\n❌ 执行失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="TTS方案对比测试")
    parser.add_argument(
        "--method",
        type=str,
        required=True,
        choices=["chattts", "tencent", "aliyun"],
        help="TTS方案：chattts（免费）, tencent（腾讯云）, aliyun（阿里云）"
    )
    
    args = parser.parse_args()
    
    asyncio.run(test_tts(args.method))

