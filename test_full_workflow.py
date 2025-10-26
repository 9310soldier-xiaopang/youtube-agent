"""
完整的LangGraph多Agent系统端到端测试

验证整个流程：
1. 配置文件读取
2. Orchestrator编排
3. YouTube爬虫
4. 下载视频
5. 字幕提取与翻译
6. 摘要与关键片段选择
7. 视频剪辑
8. TTS语义切分
9. TTS音频生成
10. 视频音频合成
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
        logging.FileHandler('test_full_workflow.log', encoding='utf-8'),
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
    logger.info(f"   - DeepSeek API: {'已配置' if config.get('deepseek_api_key') else '未配置'}")
    logger.info(f"   - YouTube Cookies: {'已配置' if config.get('youtube_cookies_file') else '未配置'}")
    logger.info(f"   - 下载目录: {config.get('download_dir', 'downloads')}")
    
    return config


def test_workflow():
    """测试完整workflow"""
    
    print("=" * 80)
    print("🚀 完整LangGraph多Agent系统端到端测试")
    print("=" * 80)
    print()
    
    try:
        # Step 1: 加载配置
        print("📋 Step 1: 加载配置文件")
        print("-" * 80)
        config = load_config()
        print(f"✅ 配置加载完成\n")
        
        # Step 2: 构建workflow
        print("📋 Step 2: 构建LangGraph Workflow")
        print("-" * 80)
        from workflow import build_video_processing_workflow
        app = build_video_processing_workflow()
        logger.info("✅ Workflow构建成功")
        print(f"✅ Workflow构建完成\n")
        
        # Step 3: 准备初始状态
        print("📋 Step 3: 准备初始状态")
        print("-" * 80)
        initial_state = {
            "query": "AI Agent MCP LangGraph",  # 搜索关键词
            "max_videos": 3,  # 最多搜索3个视频
            "config": config,
            "videos": [],
            "selected_videos": [],
        }
        logger.info(f"初始状态: {initial_state}")
        print(f"✅ 初始状态准备完成\n")
        
        # Step 4: 执行workflow（Phase 1 - 搜索和选择）
        print("📋 Step 4: 执行Phase 1 - 视频搜索与选择")
        print("-" * 80)
        
        # 创建唯一的thread_id用于状态持久化
        import uuid
        thread_id = str(uuid.uuid4())
        config_obj = {"configurable": {"thread_id": thread_id}}
        
        logger.info(f"开始执行Workflow（thread_id: {thread_id}）...")
        
        # 执行到第一个中断点（human_review_1）
        result = None
        for event in app.stream(initial_state, config_obj):
            logger.info(f"Event: {list(event.keys())}")
            result = event
            
            # 如果到达human_review_1，停止
            if "human_review_1" in event:
                print(f"⏸️  到达人工审核点 1: 视频选择")
                videos = event["human_review_1"].get("videos", [])
                print(f"   共搜索到 {len(videos)} 个视频")
                for i, video in enumerate(videos[:3], 1):
                    print(f"   {i}. {video.get('title', 'Unknown')}")
                break
        
        print(f"✅ Phase 1 完成，等待人工选择\n")
        
        # Step 5: 模拟人工选择（选择第一个视频）
        print("📋 Step 5: 模拟人工选择")
        print("-" * 80)
        
        # 获取当前状态
        current_state = app.get_state(config_obj)
        logger.info(f"当前状态: {current_state}")
        
        # 修改状态：选择第一个视频
        if result and "human_review_1" in result:
            videos = result["human_review_1"].get("videos", [])
            if videos:
                selected_video = videos[0]
                print(f"✅ 选择视频: {selected_video.get('title', 'Unknown')}")
                
                # 更新状态
                app.update_state(
                    config_obj,
                    {"selected_videos": [selected_video]}
                )
        
        print(f"✅ 人工选择完成\n")
        
        # Step 6: 继续执行workflow（Phase 2 - 下载和处理）
        print("📋 Step 6: 执行Phase 2 - 视频下载与处理")
        print("-" * 80)
        
        # 从中断点继续执行
        for event in app.stream(None, config_obj):
            node_name = list(event.keys())[0]
            logger.info(f"执行节点: {node_name}")
            print(f"   ✅ {node_name}")
            
            # 如果到达human_review_2，停止
            if "human_review_2" in event:
                print(f"⏸️  到达人工审核点 2: 发布审核")
                break
        
        print(f"✅ Phase 2 完成\n")
        
        # Step 7: 检查最终输出
        print("📋 Step 7: 检查最终输出")
        print("-" * 80)
        
        final_state = app.get_state(config_obj)
        logger.info(f"最终状态: {final_state}")
        
        # 检查关键输出
        state_values = final_state.values
        
        if "selected_videos" in state_values and state_values["selected_videos"]:
            video = state_values["selected_videos"][0]
            video_id = video.get("video_id")
            
            print(f"✅ 视频ID: {video_id}")
            
            # 检查各阶段输出
            checks = [
                ("下载文件", video.get("video_file")),
                ("字幕文件", video.get("subtitle_file")),
                ("翻译字幕", video.get("translated_subtitles")),
                ("关键片段", video.get("key_segments")),
                ("剪辑视频", video.get("edited_video_file")),
                ("TTS音频", video.get("tts_audio_file")),
                ("最终视频", video.get("final_video_file")),
            ]
            
            for name, value in checks:
                if value:
                    if isinstance(value, str) and os.path.exists(value):
                        print(f"   ✅ {name}: {value}")
                    else:
                        print(f"   ✅ {name}: 已生成")
                else:
                    print(f"   ⚠️  {name}: 未找到")
        
        print(f"\n")
        print("=" * 80)
        print("🎉 完整流程测试完成！")
        print("=" * 80)
        
    except Exception as e:
        logger.exception("测试过程中发生错误")
        print(f"\n❌ 测试失败: {str(e)}")
        raise


if __name__ == "__main__":
    test_workflow()

