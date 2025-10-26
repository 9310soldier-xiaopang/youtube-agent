#!/usr/bin/env python3
"""
腾讯云长文本TTS资源包生效等待脚本
每30秒自动重试，最多重试10次
"""

import asyncio
import tempfile
import time
from agents.tts_aligned import TTSAlignedAgent


async def test_long_text_api():
    """测试长文本API是否可用"""
    agent = TTSAlignedAgent()
    temp_dir = tempfile.mkdtemp()
    
    test_text = '这是测试文本，验证长文本API资源包是否已生效。'
    
    try:
        audio = await agent._synthesize_long_text(test_text, temp_dir, 1)
        return True, audio
    except Exception as e:
        if 'PkgExhausted' in str(e):
            return False, "资源包尚未生效"
        else:
            return False, str(e)


async def main():
    print("=" * 80)
    print("⏰ 腾讯云长文本TTS资源包生效等待")
    print("=" * 80)
    print()
    print("购买时间: 2025-10-23 21:11:25")
    print("预计生效: 5-10分钟后")
    print("重试策略: 每30秒重试一次，最多10次")
    print()
    
    max_retries = 10
    retry_interval = 30  # 秒
    
    for i in range(1, max_retries + 1):
        print(f"🔄 第 {i}/{max_retries} 次尝试...")
        
        success, result = await test_long_text_api()
        
        if success:
            print()
            print("=" * 80)
            print("✅ 成功！长文本资源包已生效！")
            print("=" * 80)
            print(f"音频文件: {result}")
            print()
            print("🎉 现在可以运行完整测试了:")
            print("   python test_complete_with_tts.py")
            break
        else:
            print(f"   ❌ {result}")
            
            if i < max_retries:
                print(f"   ⏳ {retry_interval}秒后重试...\n")
                await asyncio.sleep(retry_interval)
            else:
                print()
                print("=" * 80)
                print("⚠️  重试次数已用完")
                print("=" * 80)
                print()
                print("建议:")
                print("1. 进入腾讯云控制台检查资源包状态")
                print("2. 确认资源包是否已激活")
                print("3. 联系腾讯云客服确认")


if __name__ == "__main__":
    asyncio.run(main())

