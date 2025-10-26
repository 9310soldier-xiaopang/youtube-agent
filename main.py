"""
YouTube视频处理主程序

完整的LangGraph多Agent系统，包含所有真实Agent和Human-in-the-loop确认点

执行流程：
Phase 1: 视频搜索与元数据获取
  - Orchestrator: 解析用户输入
  - YouTube Crawler: 搜索并获取视频列表
  - Human Review 1: 人工选择视频 ⏸️

Phase 2: 视频处理
  - Download: 下载视频和字幕
  - Transcription: 提取/生成字幕
  - Translation: 翻译字幕为中文
  - Summary: 分析并选择关键片段
  - Video Edit: 剪辑视频

Phase 2.5: TTS处理（核心流程）
  - TTS Text Optimizer: DeepSeek语义切分
  - TTS Aligned: 超自然大模型音色TTS
  - Final Merge: 合成视频和音频

Phase 3: 内容生成
  - Script Generation: 生成文案
  - Thumbnail: 生成缩略图
  - Social Copy: 生成社交媒体文案
  - Human Review 2: 人工审核发布内容 ⏸️

Phase 4: 发布
  - Douyin Publisher: 发布到抖音
  - Xiaohongshu Publisher: 发布到小红书
"""

import os
import sys
import logging
import yaml
from pathlib import Path

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('main.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


def load_config(config_path: str = "config/config.yaml") -> dict:
    """加载配置文件"""
    logger.info(f"📖 加载配置文件: {config_path}")
    
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"配置文件不存在: {config_path}")
    
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    logger.info(f"✅ 配置加载成功")
    return config


def print_banner():
    """打印启动横幅"""
    print("\n" + "=" * 80)
    print("🎬 YouTube视频处理系统 - LangGraph多Agent架构")
    print("=" * 80)
    print("\n📋 完整流程：")
    print("  Phase 1: 视频搜索与元数据获取")
    print("  Phase 1.5: 👤 Human Review 1 - 视频选择")
    print("  Phase 2: 视频下载与处理")
    print("  Phase 2.5: TTS音频生成（DeepSeek语义切分 + 超自然音色）")
    print("  Phase 3: 内容生成（文案、缩略图）")
    print("  Phase 3.5: 👤 Human Review 2 - 发布审核")
    print("  Phase 4: 发布到平台")
    print("=" * 80)
    print()


def get_user_input() -> dict:
    """获取用户输入的搜索条件"""
    print("\n📝 请输入搜索条件：")
    print("-" * 80)
    
    # 搜索关键词
    query = input("🔍 搜索关键词（例如: AI Agent LangGraph）: ").strip()
    if not query:
        query = "AI Agent LangGraph MCP"
        print(f"   使用默认关键词: {query}")
    
    # 视频数量
    try:
        max_videos = int(input("📊 最多搜索多少个视频（默认5个）: ").strip() or "5")
    except:
        max_videos = 5
        print(f"   使用默认值: {max_videos}")
    
    return {
        "query": query,
        "max_videos": max_videos
    }


def main():
    """主函数"""
    try:
        # 打印横幅
        print_banner()
        
        # Step 1: 加载配置
        logger.info("Step 1: 加载系统配置...")
        config = load_config()
        print(f"✅ 配置加载完成\n")
        
        # Step 2: 获取用户输入
        logger.info("Step 2: 获取用户输入...")
        user_input = get_user_input()
        print(f"\n✅ 用户输入完成")
        print(f"   搜索关键词: {user_input['query']}")
        print(f"   视频数量: {user_input['max_videos']}\n")
        
        # Step 3: 构建Workflow
        logger.info("Step 3: 构建LangGraph Workflow...")
        print("🔧 正在构建LangGraph Workflow...")
        
        from workflow import build_video_processing_workflow
        app = build_video_processing_workflow()
        
        print(f"✅ Workflow构建完成\n")
        
        # Step 4: 准备初始状态
        logger.info("Step 4: 准备初始状态...")
        
        # 🔥 按照orchestrator期望的格式构建state
        initial_state = {
            "user_input": {
                "search_config": config.get("search_config", {}),
                "processing_config": config.get("processing_config", {})
            },
            "config": config,  # 保留完整config供其他agent使用
            "query": user_input["query"],
            "max_videos": user_input["max_videos"],
            "videos": [],
            "selected_videos": [],
            "logs": [],
            "error_messages": [],
            # 🔥 Cookie管理与容错
            "cookies_file": config.get("output_dirs", {}).get("downloads", "./downloads") + "/youtube_cookies.txt",
            "download_retry_count": 0,  # 初始化重试计数
        }
        
        logger.info(f"初始状态配置: search_config={config.get('search_config', {})}")
        print(f"✅ 初始状态准备完成\n")
        
        # Step 5: 执行Workflow
        print("=" * 80)
        print("🚀 开始执行完整流程")
        print("=" * 80)
        print()
        
        # 创建唯一的thread_id用于状态持久化
        import uuid
        thread_id = str(uuid.uuid4())
        config_obj = {"configurable": {"thread_id": thread_id}}
        
        logger.info(f"Thread ID: {thread_id}")
        
        # ========== Phase 1: 视频搜索 ==========
        print("\n" + "🔍" * 40)
        print("Phase 1: 视频搜索与元数据获取")
        print("🔍" * 40)
        
        result = None
        for event in app.stream(initial_state, config_obj):
            node_name = list(event.keys())[0]
            
            if node_name == "orchestrator":
                print(f"\n✅ Orchestrator: 解析用户输入完成")
            elif node_name == "youtube_crawler":
                videos = event[node_name].get("video_list", [])
                print(f"✅ YouTube Crawler: 找到 {len(videos)} 个视频")
                result = event
            elif node_name == "__interrupt__":
                # 到达第一个中断点
                break
        
        # ========== Human Review 1: 视频选择 ==========
        print("\n" + "👤" * 40)
        print("Phase 1.5: 👤 Human Review 1 - 视频选择")
        print("👤" * 40)
        
        current_state = app.get_state(config_obj)
        videos = current_state.values.get("video_list", [])
        
        if not videos:
            print("\n❌ 没有找到任何视频，流程结束")
            return
        
        print(f"\n📺 共找到 {len(videos)} 个视频：")
        print("-" * 80)
        for i, video in enumerate(videos, 1):
            print(f"{i}. {video.get('title', 'Unknown')}")
            print(f"   视频ID: {video.get('video_id')}")
            print(f"   频道: {video.get('channel_title')}")
            print(f"   观看量: {video.get('view_count', 0):,}")
            print(f"   时长: {video.get('duration', 0)}秒")
            print()
        
        # 用户选择
        while True:
            try:
                choice = input(f"👉 请选择要处理的视频（输入序号 1-{len(videos)}，0取消）: ").strip()
                choice_idx = int(choice)
                
                if choice_idx == 0:
                    print("❌ 用户取消，流程结束")
                    return
                
                if 1 <= choice_idx <= len(videos):
                    selected_video = videos[choice_idx - 1]
                    print(f"\n✅ 已选择: {selected_video.get('title')}\n")
                    break
                else:
                    print(f"⚠️  请输入有效的序号（1-{len(videos)}）")
            except ValueError:
                print(f"⚠️  请输入数字")
        
        # 更新状态
        app.update_state(config_obj, {"selected_videos": [selected_video]})
        
        # ========== Phase 2: 视频处理 ==========
        print("\n" + "⚙️" * 40)
        print("Phase 2: 视频下载与处理")
        print("⚙️" * 40)
        
        for event in app.stream(None, config_obj):
            node_name = list(event.keys())[0]
            
            if node_name == "download":
                print(f"\n✅ Download Agent: 下载完成")
            elif node_name == "transcription":
                print(f"✅ Transcription Agent: 字幕提取完成")
            elif node_name == "translation":
                print(f"✅ Translation Agent: 字幕翻译完成")
            elif node_name == "summary":
                key_segments = event[node_name]["selected_videos"][0].get("key_segments", [])
                print(f"✅ Summary Agent: 选择了 {len(key_segments)} 个关键片段")
            elif node_name == "video_edit":
                print(f"✅ Video Edit Agent: 视频剪辑完成")
            
            # ========== Phase 2.5: TTS处理 ==========
            elif node_name == "tts_optimizer":
                print(f"\n🎯 TTS Text Optimizer Agent: DeepSeek语义切分完成")
            elif node_name == "tts_aligned":
                print(f"🎙️  TTS Aligned Agent: 超自然大模型音色TTS生成完成")
            elif node_name == "final_merge":
                video = event[node_name]["selected_videos"][0]
                final_video = video.get("final_video_file")
                print(f"🎬 Final Merge Agent: 视频音频合成完成")
                print(f"   📁 最终视频: {final_video}")
            
            # ========== Phase 3: 内容生成 ==========
            elif node_name == "script_gen":
                print(f"\n✅ Script Generation Agent: 文案生成完成")
            elif node_name == "thumbnail":
                print(f"✅ Thumbnail Agent: 缩略图生成完成")
            elif node_name == "social_copy":
                print(f"✅ Social Copy Agent: 社交媒体文案生成完成")
            elif node_name == "__interrupt__":
                # 到达第二个中断点
                break
        
        # ========== Human Review 2: 发布审核 ==========
        print("\n" + "👤" * 40)
        print("Phase 3.5: 👤 Human Review 2 - 发布审核")
        print("👤" * 40)
        
        current_state = app.get_state(config_obj)
        selected_videos = current_state.values.get("selected_videos", [])
        
        # 🔥 检查是否有视频（避免IndexError）
        if not selected_videos:
            logger.warning("⚠️  没有已处理的视频，跳过Human Review 2")
            print("\n⚠️  没有已处理的视频，流程结束")
            break
        
        video = selected_videos[0]
        
        print("\n📋 生成内容预览：")
        print("-" * 80)
        print(f"视频: {video.get('final_video_file')}")
        print(f"文案: {video.get('script', {}).get('content', 'N/A')[:200]}...")
        print(f"缩略图: {video.get('thumbnail_file', 'N/A')}")
        print()
        
        # 用户审核
        while True:
            choice = input("👉 是否批准发布？(y/n): ").strip().lower()
            if choice in ['y', 'yes']:
                print(f"\n✅ 审核通过，准备发布\n")
                app.update_state(config_obj, {"publish_approved": True})
                break
            elif choice in ['n', 'no']:
                print(f"\n❌ 审核未通过，流程结束\n")
                return
            else:
                print("⚠️  请输入 y 或 n")
        
        # ========== Phase 4: 发布 ==========
        print("\n" + "🚀" * 40)
        print("Phase 4: 发布到平台")
        print("🚀" * 40)
        
        for event in app.stream(None, config_obj):
            node_name = list(event.keys())[0]
            
            if node_name == "douyin_publish":
                print(f"\n✅ Douyin Publisher: 发布到抖音完成")
            elif node_name == "xiaohongshu_publish":
                print(f"✅ Xiaohongshu Publisher: 发布到小红书完成")
        
        # ========== 完成 ==========
        print("\n" + "=" * 80)
        print("🎉 完整流程执行成功！")
        print("=" * 80)
        
        # 最终状态
        final_state = app.get_state(config_obj)
        video = final_state.values.get("selected_videos", [{}])[0]
        
        print("\n📊 执行结果：")
        print("-" * 80)
        print(f"✅ 视频标题: {video.get('title')}")
        print(f"✅ 最终视频: {video.get('final_video_file')}")
        print(f"✅ TTS音频: {video.get('tts_audio_file')}")
        print(f"✅ 剪辑视频: {video.get('edited_video_file')}")
        
        # 打开最终视频
        final_video = video.get('final_video_file')
        if final_video and os.path.exists(final_video):
            print(f"\n🎬 正在打开最终视频...")
            os.system(f'open "{final_video}"')
        
    except KeyboardInterrupt:
        print("\n\n⚠️  用户中断执行")
        logger.info("用户中断执行")
    except Exception as e:
        logger.exception("执行过程中发生错误")
        print(f"\n❌ 执行失败: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
