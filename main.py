"""
YouTube视频自动化处理与发布系统 - 主入口

MVP版本：命令行交互式运行
"""

import yaml
import logging
import uuid
from datetime import datetime
from workflow import build_video_processing_workflow
from state import VideoProcessState

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('youtube_agent.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


def load_config(config_file="config/config.yaml"):
    """
    加载配置文件
    
    Args:
        config_file: 配置文件路径
        
    Returns:
        配置字典
    """
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        logger.info(f"[Main] 配置加载成功: {config_file}")
        return config
    except Exception as e:
        logger.error(f"[Main] 配置加载失败: {str(e)}")
        raise


def prepare_initial_state(config):
    """
    准备初始状态
    
    Args:
        config: 配置字典
        
    Returns:
        初始状态字典
    """
    session_id = f"session_{uuid.uuid4().hex[:8]}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    initial_state = {
        "user_input": {
            "search_config": config.get("search_config", {}),
            "processing_config": config.get("processing_config", {})
        },
        "logs": [],
        "error_messages": [],
        "session_id": session_id,
        "current_phase": "Phase 0: 初始化"
    }
    
    logger.info(f"[Main] 会话ID: {session_id}")
    
    return initial_state


def print_banner():
    """打印欢迎横幅"""
    banner = """
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║       YouTube视频自动化处理与发布系统 - MVP v1.0            ║
║                                                              ║
║  功能: YouTube视频搜索 → 下载 → 翻译 → 剪辑 → 发布          ║
║  平台: 抖音、小红书                                          ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
"""
    print(banner)


def print_config_summary(config):
    """打印配置摘要"""
    search_config = config.get("search_config", {})
    processing_config = config.get("processing_config", {})
    
    print("\n" + "="*60)
    print("当前配置:")
    print("="*60)
    print(f"搜索关键词: {', '.join(search_config.get('keywords', []))}")
    if search_config.get("channel_name"):
        print(f"目标频道: {search_config['channel_name']}")
    print(f"获取数量: Top {search_config.get('top_n', 50)}")
    print(f"时间范围: {search_config.get('time_range', 'week')}")
    print(f"最低观看: {search_config.get('min_views', 10000)}")
    print(f"目标时长: {processing_config.get('target_duration', 180)}秒")
    print(f"发布平台: {', '.join(processing_config.get('platforms', ['douyin']))}")
    print("="*60)


def print_final_summary(state):
    """打印最终总结"""
    print("\n" + "="*60)
    print("执行总结:")
    print("="*60)
    
    # 统计信息
    selected_videos = state.get("selected_videos", [])
    logs = state.get("logs", [])
    errors = state.get("error_messages", [])
    
    print(f"✅ 处理视频数: {len(selected_videos)}")
    print(f"📝 日志记录数: {len(logs)}")
    
    if errors:
        print(f"❌ 错误数: {len(errors)}")
        print("\n错误详情:")
        for error in errors[:5]:  # 只显示前5个错误
            print(f"  - {error}")
    
    print("\n" + "="*60)
    
    # 保存日志
    log_file = f"session_log_{state['session_id']}.txt"
    with open(log_file, 'w', encoding='utf-8') as f:
        f.write(f"会话ID: {state['session_id']}\n")
        f.write(f"开始时间: {datetime.now()}\n\n")
        f.write("="*60 + "\n")
        f.write("日志记录:\n")
        f.write("="*60 + "\n")
        for log in logs:
            f.write(f"{log}\n")
        
        if errors:
            f.write("\n" + "="*60 + "\n")
            f.write("错误记录:\n")
            f.write("="*60 + "\n")
            for error in errors:
                f.write(f"{error}\n")
    
    print(f"📄 详细日志已保存到: {log_file}")


def main():
    """主函数"""
    try:
        # 打印横幅
        print_banner()
        
        # 加载配置
        config = load_config()
        
        # 打印配置摘要
        print_config_summary(config)
        
        # 确认开始
        confirm = input("\n是否开始处理? (y/n): ").strip().lower()
        if confirm not in ['y', 'yes']:
            print("\n❌ 已取消")
            return
        
        # 准备初始状态
        initial_state = prepare_initial_state(config)
        
        # 构建工作流
        logger.info("[Main] 构建工作流...")
        print("\n🔧 正在构建工作流...")
        app = build_video_processing_workflow()
        
        # 运行工作流
        logger.info("[Main] 开始执行工作流...")
        print("🚀 开始执行工作流...\n")
        
        # 配置
        config_dict = {
            "configurable": {
                "thread_id": initial_state["session_id"]
            }
        }
        
        # 执行工作流（LangGraph会在interrupt点自动暂停）
        for output in app.stream(initial_state, config_dict):
            # 每个节点执行后的输出
            for node_name, node_output in output.items():
                logger.info(f"[Main] 节点 '{node_name}' 执行完成")
                
                # 如果遇到interrupt，需要用户交互后继续
                if node_name in ["human_review_1", "human_review_2"]:
                    # 人工审核已在节点内部处理，这里继续执行
                    pass
        
        # 获取最终状态
        final_state = app.get_state(config_dict).values
        
        # 打印最终总结
        print_final_summary(final_state)
        
        print("\n✅ 工作流执行完成!")
        
    except KeyboardInterrupt:
        print("\n\n⚠️  用户中断")
        logger.warning("[Main] 用户中断执行")
    except Exception as e:
        logger.error(f"[Main] 执行失败: {str(e)}", exc_info=True)
        print(f"\n❌ 执行失败: {str(e)}")
        print("请查看日志文件获取详细信息: youtube_agent.log")


if __name__ == "__main__":
    main()

