"""
LangGraph Workflow - Phase 1 + Phase 2 (部分)

体现LangGraph的核心能力：
1. 条件路由（有字幕 vs 无字幕）
2. 多Agent编排
3. Human-in-the-Loop

当前实现：
Phase 1: Orchestrator → YouTube Crawler → Human Review 1
Phase 2: Download → [条件分支] → Translation
  - 有字幕: 直接翻译
  - 无字幕: Whisper转录（暂未实现） → 翻译
"""

from typing import Dict, Any, Literal
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

# 导入已实现的Agents
from agents.orchestrator import orchestrator_agent
from agents.youtube_crawler import youtube_crawler_agent
from agents.human_review import human_review_1_node
from agents.cookie_manager_persistent import CookieManagerPersistent  # 🔥 Playwright Persistent Context
from agents.download import download_agent
from agents.translation import translation_agent

# 导入正确的State定义
from state import VideoProcessState


# ============================================================
# 条件路由函数 - LangGraph的核心能力
# ============================================================

def should_skip_transcription(state: VideoProcessState) -> Literal["translate", "transcribe"]:
    """
    条件路由：判断是否需要转录
    
    这是LangGraph的核心能力 - 智能决策路由
    
    Args:
        state: 当前状态
        
    Returns:
        "translate": 有字幕，直接翻译
        "transcribe": 无字幕，需要Whisper转录
    """
    selected_videos = state.get("selected_videos", [])
    
    if not selected_videos:
        return "translate"  # 没有视频，直接结束
    
    # 检查所有视频是否都有字幕
    all_have_subtitles = True
    for video in selected_videos:
        subtitle_file = video.get("subtitle_file")
        if not subtitle_file:
            all_have_subtitles = False
            break
    
    if all_have_subtitles:
        print("\n[LangGraph Router] ✅ 所有视频都有字幕，跳过转录，直接翻译")
        state["logs"].append("[Router] 检测到字幕，跳过转录节点")
        return "translate"
    else:
        print("\n[LangGraph Router] ⚠️  检测到无字幕视频，需要Whisper转录")
        state["logs"].append("[Router] 检测到无字幕，路由到转录节点")
        return "transcribe"


def should_continue_after_human_review(state: VideoProcessState) -> Literal["download", "end"]:
    """
    条件路由：人工审核后是否继续
    
    Args:
        state: 当前状态
        
    Returns:
        "download": 用户选择了视频，继续下载
        "end": 用户未选择，流程结束
    """
    selected_videos = state.get("selected_videos", [])
    
    if selected_videos and len(selected_videos) > 0:
        print(f"\n[LangGraph Router] ✅ 用户选择了 {len(selected_videos)} 个视频，继续流程")
        return "download"
    else:
        print("\n[LangGraph Router] ❌ 用户未选择视频，流程结束")
        return "end"


# ============================================================
# Cookie Manager节点 - Playwright Persistent Context
# ============================================================

def cookie_manager_node(state: VideoProcessState) -> VideoProcessState:
    """
    Cookie Manager节点 - 使用Playwright Persistent Context
    
    从state读取配置，调用CookieManagerPersistent
    """
    import asyncio
    
    print(f"\n{'='*80}")
    print(f"🔥🔥🔥 [COOKIE MANAGER NODE] 开始执行 🔥🔥🔥")
    print(f"{'='*80}")
    
    # 从state获取配置
    config = state.get("config", {})
    print(f"[Cookie Manager Node] config 存在: {config is not None}")
    print(f"[Cookie Manager Node] config keys: {list(config.keys()) if config else 'None'}")
    
    # 准备Cookie Manager配置
    cookie_config = {
        "cookies_file": config.get("cookies_file", "./downloads/youtube_cookies.txt"),
        "user_data_dir": config.get("browser_user_data_dir", "./browser_data"),
        "cookie_implementation": config.get("cookie_implementation", "persistent_context")
    }
    print(f"[Cookie Manager Node] cookie_config: {cookie_config}")
    
    # 创建Cookie Manager实例
    cookie_manager = CookieManagerPersistent(config=cookie_config)
    print(f"[Cookie Manager Node] ✅ Cookie Manager 实例已创建")
    
    # 执行cookie获取（异步）
    # 使用nest_asyncio允许嵌套event loop（兼容LangGraph环境）
    import nest_asyncio
    nest_asyncio.apply()
    print(f"[Cookie Manager Node] 准备执行 cookie_manager.execute()")
    
    try:
        result = asyncio.run(cookie_manager.execute(state))
        print(f"[Cookie Manager Node] ✅ execute 完成")
        print(f"[Cookie Manager Node] result 中的 cookies_file: {result.get('cookies_file', 'NOT_FOUND')}")
        return result
    except Exception as e:
        print(f"[Cookie Manager Node] ❌ 执行失败: {e}")
        import traceback
        traceback.print_exc()
        # 返回原始 state，但确保 cookies_file 被设置
        state["cookies_file"] = cookie_config["cookies_file"]
        return state


# ============================================================
# Transcription占位节点（暂未实现）
# ============================================================

def transcription_placeholder(state: VideoProcessState) -> VideoProcessState:
    """
    Transcription Agent占位节点
    
    TODO: 后续实现Whisper转录功能
    """
    print("\n[Transcription Placeholder] ⚠️  Whisper转录功能暂未实现")
    state["logs"].append("[Transcription] 功能暂未实现，跳过")
    return state


# ============================================================
# 构建LangGraph Workflow
# ============================================================

def build_workflow() -> StateGraph:
    """
    构建Phase 1+2的LangGraph工作流
    
    流程图:
    
    ┌─────────────┐
    │ Orchestrator│
    └──────┬──────┘
           ▼
    ┌────────────────┐
    │YouTube Crawler │
    └──────┬─────────┘
           ▼
    ┌──────────────────┐
    │ Human Review 1   │ ← 第一个interrupt点
    └──────┬───────────┘
           ▼
      [条件路由] ────→ END (用户未选择)
           │
           ▼ (用户选择了视频)
    ┌──────────────────┐
    │ Cookie Manager   │ 🆕 使用MCP/Playwright获取Cookies
    └──────┬───────────┘
           ▼
    ┌─────────────┐
    │   Download  │ (使用cookies提高成功率)
    └──────┬──────┘
           ▼
      [条件路由]
      ┌────┴────┐
      │         │
  有字幕 ▼      ▼ 无字幕
    ┌─────┐  ┌──────────────┐
    │跳过 │  │Transcription │
    └──┬──┘  │  (Whisper)   │
       │     └──────┬───────┘
       └─────┬──────┘
             ▼
      ┌─────────────┐
      │ Translation │
      │ (DeepSeek)  │
      └──────┬──────┘
             ▼
          [更多...]
    
    Returns:
        编译后的工作流
    """
    # 创建状态图
    workflow = StateGraph(VideoProcessState)
    
    # ============================================================
    # Phase 1: 视频元数据获取
    # ============================================================
    
    # 添加节点
    workflow.add_node("orchestrator", orchestrator_agent)
    workflow.add_node("youtube_crawler", youtube_crawler_agent)
    workflow.add_node("human_review_1", human_review_1_node)
    
    # ============================================================
    # Phase 2: 视频下载与处理
    # ============================================================
    
    workflow.add_node("cookie_manager", cookie_manager_node)  # 🔥 Playwright Persistent Context
    workflow.add_node("download", download_agent)
    workflow.add_node("transcription", transcription_placeholder)  # 占位，暂未实现
    workflow.add_node("translation", translation_agent)
    
    # ============================================================
    # 定义边和条件路由
    # ============================================================
    
    # 设置入口点
    workflow.set_entry_point("orchestrator")
    
    # Phase 1流程
    workflow.add_edge("orchestrator", "youtube_crawler")
    workflow.add_edge("youtube_crawler", "human_review_1")
    
    # 条件路由1: Human Review后
    workflow.add_conditional_edges(
        "human_review_1",
        should_continue_after_human_review,
        {
            "download": "cookie_manager",  # 🆕 先获取Cookie
            "end": END
        }
    )
    
    # Cookie Manager后继续下载
    workflow.add_edge("cookie_manager", "download")
    
    # Phase 2流程
    # 条件路由2: Download后 - 有字幕vs无字幕
    workflow.add_conditional_edges(
        "download",
        should_skip_transcription,
        {
            "translate": "translation",      # 有字幕，直接翻译
            "transcribe": "transcription"    # 无字幕，先转录
        }
    )
    
    # Transcription后继续翻译
    workflow.add_edge("transcription", "translation")
    
    # Translation后结束（后续可以添加更多节点）
    workflow.add_edge("translation", END)
    
    # 编译工作流
    memory = MemorySaver()
    app = workflow.compile(
        checkpointer=memory,
        interrupt_before=["human_review_1"]  # 在Human Review前暂停
    )
    
    return app


# ============================================================
# 可视化工作流
# ============================================================

def visualize_workflow():
    """
    生成工作流的可视化图
    """
    app = build_workflow()
    
    # 生成Mermaid格式的流程图
    try:
        from IPython.display import display, Image
        display(Image(app.get_graph().draw_mermaid_png()))
    except:
        # 如果无法可视化，打印流程图
        print("\n工作流流程图 (Mermaid格式):")
        print(app.get_graph().draw_mermaid())


# ============================================================
# 主函数 - 运行工作流
# ============================================================

async def run_workflow():
    """
    运行完整的Phase 1+2工作流
    """
    import yaml
    
    print("\n" + "="*80)
    print("  LangGraph Workflow - Phase 1 + Phase 2")
    print("  体现条件路由和智能编排")
    print("="*80 + "\n")
    
    # 加载配置
    with open("config/config.yaml", "r") as f:
        config = yaml.safe_load(f)
    
    # 构建工作流
    app = build_workflow()
    
    # 准备初始状态
    initial_state = {
        "user_input": {
            "search_config": config["search_config"],
            "processing_config": config["processing_config"]
        },
        "logs": [],
        "error_messages": [],
        "session_id": "workflow_test_phase1_2"
    }
    
    # 配置
    thread_config = {"configurable": {"thread_id": "test_thread_1"}}
    
    print("🚀 启动工作流...")
    print("   配置关键词:", config["search_config"]["keywords"])
    print("   目标数量:", config["search_config"]["top_n"])
    
    # 运行工作流 - Phase 1部分（到Human Review暂停）
    print("\n" + "="*80)
    print("  Phase 1: 视频元数据获取")
    print("="*80)
    
    state = None
    for event in app.stream(initial_state, thread_config):
        for node_name, node_state in event.items():
            print(f"\n[Workflow] 节点 '{node_name}' 执行完成")
            state = node_state
    
    # 此时会在Human Review 1处暂停
    print("\n⏸️  工作流暂停在Human Review 1")
    print("   等待用户选择视频...")
    
    # 模拟用户输入（实际使用中会等待真实用户交互）
    # TODO: 实际部署时，这里会通过Web界面或命令行等待用户输入
    
    return app, state, thread_config


if __name__ == "__main__":
    import asyncio
    
    # 可视化工作流
    print("\n生成工作流可视化...")
    visualize_workflow()
    
    # 运行工作流
    # asyncio.run(run_workflow())

