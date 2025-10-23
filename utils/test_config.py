"""
配置测试工具

测试API密钥和基础配置是否正确
"""

import yaml
import sys
import os

# 添加父目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_youtube_api():
    """测试YouTube Data API"""
    print("\n🔍 测试YouTube Data API...")
    
    try:
        from googleapiclient.discovery import build
        
        with open("config/config.yaml", "r") as f:
            config = yaml.safe_load(f)
        
        api_key = config.get("youtube_api_key")
        
        if not api_key or api_key == "YOUR_YOUTUBE_API_KEY":
            print("❌ 未配置YouTube API密钥")
            return False
        
        # 测试API调用
        youtube = build('youtube', 'v3', developerKey=api_key)
        request = youtube.search().list(
            part="snippet",
            q="test",
            maxResults=1
        )
        response = request.execute()
        
        print("✅ YouTube Data API测试成功")
        return True
        
    except Exception as e:
        print(f"❌ YouTube Data API测试失败: {str(e)}")
        return False


def test_deepseek_api():
    """测试DeepSeek API"""
    print("\n🔍 测试DeepSeek API...")
    
    try:
        from openai import OpenAI
        
        with open("config/config.yaml", "r") as f:
            config = yaml.safe_load(f)
        
        api_key = config.get("deepseek_api_key")
        base_url = config.get("deepseek_base_url", "https://api.deepseek.com")
        
        if not api_key or api_key == "YOUR_DEEPSEEK_API_KEY":
            print("❌ 未配置DeepSeek API密钥")
            return False
        
        # 测试API调用
        client = OpenAI(api_key=api_key, base_url=base_url)
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role": "user", "content": "Hello"}],
            max_tokens=10
        )
        
        print("✅ DeepSeek API测试成功")
        return True
        
    except Exception as e:
        print(f"❌ DeepSeek API测试失败: {str(e)}")
        return False


def test_ffmpeg():
    """测试FFmpeg"""
    print("\n🔍 测试FFmpeg...")
    
    import subprocess
    
    try:
        result = subprocess.run(
            ["ffmpeg", "-version"],
            capture_output=True,
            text=True,
            timeout=5
        )
        
        if result.returncode == 0:
            version_line = result.stdout.split('\n')[0]
            print(f"✅ FFmpeg已安装: {version_line}")
            return True
        else:
            print("❌ FFmpeg未正确安装")
            return False
            
    except Exception as e:
        print(f"❌ FFmpeg测试失败: {str(e)}")
        return False


def test_yt_dlp():
    """测试yt-dlp"""
    print("\n🔍 测试yt-dlp...")
    
    import subprocess
    
    try:
        result = subprocess.run(
            ["yt-dlp", "--version"],
            capture_output=True,
            text=True,
            timeout=5
        )
        
        if result.returncode == 0:
            version = result.stdout.strip()
            print(f"✅ yt-dlp已安装: v{version}")
            return True
        else:
            print("❌ yt-dlp未正确安装")
            return False
            
    except Exception as e:
        print(f"❌ yt-dlp测试失败: {str(e)}")
        print("提示: pip install yt-dlp")
        return False


def test_config_file():
    """测试配置文件"""
    print("\n🔍 测试配置文件...")
    
    try:
        if not os.path.exists("config/config.yaml"):
            print("❌ 配置文件不存在: config/config.yaml")
            print("提示: 复制 config/config.yaml.template 为 config/config.yaml")
            return False
        
        with open("config/config.yaml", "r") as f:
            config = yaml.safe_load(f)
        
        # 检查必需配置
        required_keys = [
            "youtube_api_key",
            "deepseek_api_key",
            "search_config",
            "processing_config"
        ]
        
        missing_keys = []
        for key in required_keys:
            if key not in config:
                missing_keys.append(key)
        
        if missing_keys:
            print(f"❌ 配置文件缺少必需项: {', '.join(missing_keys)}")
            return False
        
        print("✅ 配置文件格式正确")
        return True
        
    except Exception as e:
        print(f"❌ 配置文件测试失败: {str(e)}")
        return False


def main():
    """主函数"""
    print("="*60)
    print("YouTube视频自动化处理系统 - 配置测试")
    print("="*60)
    
    results = {}
    
    # 测试配置文件
    results["配置文件"] = test_config_file()
    
    # 测试工具
    results["FFmpeg"] = test_ffmpeg()
    results["yt-dlp"] = test_yt_dlp()
    
    # 测试API（只有配置文件正确时才测试）
    if results["配置文件"]:
        results["YouTube API"] = test_youtube_api()
        results["DeepSeek API"] = test_deepseek_api()
    
    # 总结
    print("\n" + "="*60)
    print("测试总结:")
    print("="*60)
    
    for name, result in results.items():
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{name}: {status}")
    
    all_passed = all(results.values())
    
    print("\n" + "="*60)
    if all_passed:
        print("✅ 所有测试通过！可以运行系统了")
        print("\n运行命令: python main.py")
    else:
        print("❌ 部分测试未通过，请检查配置")
        print("\n请参考README.md进行配置")
    print("="*60)


if __name__ == "__main__":
    main()

