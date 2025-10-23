"""
LangGraph Workflow - 视频处理完整工作流

构建包含所有Agent的完整处理流程
"""

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.sqlite import SqliteSaver
from state import VideoProcessState
from agents import (
    orchestrator_agent,
    youtube_crawler_agent,
    human_review_1_node,
    download_agent,
    transcription_agent,
    translation_agent,
    video_edit_agent,
    summary_agent,
    script_generation_agent,
    thumbnail_agent,
    social_copy_agent,
    human_review_2_node,
    douyin_publisher_agent,
    xiaohongshu_publisher_agent,
)
import logging

logger = logging.getLogger(__name__)


def build_video_processing_workflow():
    """
    构建完整的视频处理Workflow
    
    流程:
    Phase 1: 视频元数据获取
    Phase 1.5: Human Review 1（视频选择）
    Phase 2: 视频下载与处理
    Phase 3: 内容生成
    Phase 3.5: Human Review 2（发布审核）
    Phase 4: 发布
    
    Returns:
        编译后的LangGraph应用
    """
    logger.info("[Workflow] 开始构建工作流...")
    
    # 创建StateGraph
    workflow = StateGraph(VideoProcessState)
    
    # ========== 添加所有节点 ==========
    
    # Phase 1: 视频搜索
    workflow.add_node("orchestrator", orchestrator_agent)
    workflow.add_node("youtube_crawler", youtube_crawler_agent)
    
    # Phase 1.5: 第一次人工审核（视频选择）
    workflow.add_node("human_review_1", human_review_1_node)
    
    # Phase 2: 视频处理
    workflow.add_node("download", download_agent)
    workflow.add_node("transcription", transcription_agent)
    workflow.add_node("translation", translation_agent)
    workflow.add_node("video_edit", video_edit_agent)
    workflow.add_node("summary", summary_agent)
    
    # Phase 3: 内容生成
    workflow.add_node("script_gen", script_generation_agent)
    workflow.add_node("thumbnail", thumbnail_agent)
    workflow.add_node("social_copy", social_copy_agent)
    
    # Phase 3.5: 第二次人工审核（发布审核）
    workflow.add_node("human_review_2", human_review_2_node)
    
    # Phase 4: 发布
    workflow.add_node("douyin_publish", douyin_publisher_agent)
    workflow.add_node("xiaohongshu_publish", xiaohongshu_publisher_agent)
    
    # ========== 定义流程边 ==========
    
    # 入口: Orchestrator
    workflow.set_entry_point("orchestrator")
    
    # Orchestrator → YouTube Crawler
    workflow.add_edge("orchestrator", "youtube_crawler")
    
    # YouTube Crawler → Human Review 1
    workflow.add_edge("youtube_crawler", "human_review_1")
    
    # 条件分支: Human Review 1 → Download or END
    def route_after_review_1(state):
        """根据用户选择决定是否继续"""
        selected_videos = state.get("selected_videos", [])
        if selected_videos:
            return "download"
        else:
            return END
    
    workflow.add_conditional_edges(
        "human_review_1",
        route_after_review_1,
        {
            "download": "download",
            END: END
        }
    )
    
    # Phase 2: 串行处理流程
    workflow.add_edge("download", "transcription")
    workflow.add_edge("transcription", "translation")
    workflow.add_edge("translation", "video_edit")
    workflow.add_edge("video_edit", "summary")
    
    # Phase 3: 内容生成（串行，未来可改为并行）
    workflow.add_edge("summary", "script_gen")
    workflow.add_edge("script_gen", "thumbnail")
    workflow.add_edge("thumbnail", "social_copy")
    
    # Social Copy → Human Review 2
    workflow.add_edge("social_copy", "human_review_2")
    
    # 条件分支: Human Review 2 → Publish or END
    def route_after_review_2(state):
        """根据用户审核决定是否发布"""
        publish_approved = state.get("publish_approved", False)
        if publish_approved:
            return "douyin_publish"
        else:
            return END
    
    workflow.add_conditional_edges(
        "human_review_2",
        route_after_review_2,
        {
            "douyin_publish": "douyin_publish",
            END: END
        }
    )
    
    # Phase 4: 发布流程
    workflow.add_edge("douyin_publish", "xiaohongshu_publish")
    workflow.add_edge("xiaohongshu_publish", END)
    
    # ========== 编译工作流 ==========
    
    # 创建Checkpointer（状态持久化）
    checkpointer = SqliteSaver.from_conn_string("video_processing.db")
    
    # 编译工作流
    app = workflow.compile(
        checkpointer=checkpointer,
        interrupt_before=["human_review_1", "human_review_2"]  # 在两个审核点暂停
    )
    
    logger.info("[Workflow] 工作流构建完成")
    
    return app


def visualize_workflow(app, output_file="workflow_graph.png"):
    """
    可视化工作流（可选）
    
    Args:
        app: 编译后的LangGraph应用
        output_file: 输出文件路径
    """
    try:
        from IPython.display import Image, display
        
        # 生成Mermaid图
        graph_image = app.get_graph().draw_mermaid_png()
        
        with open(output_file, 'wb') as f:
            f.write(graph_image)
        
        logger.info(f"[Workflow] 工作流图已保存到: {output_file}")
        
    except Exception as e:
        logger.warning(f"[Workflow] 可视化失败: {str(e)}")


if __name__ == "__main__":
    # 测试构建工作流
    logging.basicConfig(level=logging.INFO)
    
    app = build_video_processing_workflow()
    print("✅ 工作流构建成功")
    
    # 尝试可视化
    try:
        visualize_workflow(app)
    except:
        print("⚠️  工作流可视化需要额外依赖")

