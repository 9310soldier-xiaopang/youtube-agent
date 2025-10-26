"""
LangGraph Workflow - 视频处理完整工作流

构建包含所有Agent的完整处理流程
"""

from langgraph.graph import StateGraph, END
from langgraph.types import Send
try:
    from langgraph.checkpoint.sqlite import SqliteSaver
except ImportError:
    # 兼容不同版本的langgraph
    try:
        from langgraph.checkpoint.memory import MemorySaver as SqliteSaver
    except ImportError:
        SqliteSaver = None

from state import VideoProcessState
from agents import (
    orchestrator_agent,
    youtube_crawler_agent,
    human_review_1_node,
    cookie_manager_agent,  # 🔥 Cookie管理与刷新
    download_agent,
    transcription_agent,
    translation_agent,
    video_edit_agent,
    summary_agent,
    tts_text_optimizer_agent,  # 🆕 DeepSeek语义切分
    tts_aligned_agent,  # 🆕 超自然大模型音色TTS
    final_merge_agent,  # 🆕 视频音频合成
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
    
    # Phase 2: 视频处理（🔥 带Cookie管理与容错）
    workflow.add_node("cookie_manager", cookie_manager_agent)  # Cookie刷新
    workflow.add_node("download", download_agent)
    workflow.add_node("transcription", transcription_agent)
    workflow.add_node("translation", translation_agent)
    workflow.add_node("summary", summary_agent)  # 选择关键片段
    workflow.add_node("video_edit", video_edit_agent)  # 剪辑视频，生成remapped_subtitles
    
    # Phase 2.5: TTS处理（🆕 新增核心流程）
    workflow.add_node("tts_optimizer", tts_text_optimizer_agent)  # DeepSeek语义切分
    workflow.add_node("tts_aligned", tts_aligned_agent)  # 生成TTS音频
    workflow.add_node("final_merge", final_merge_agent)  # 合成视频和音频
    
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
    
    # 🔥 YouTube Crawler → Human Review 1 (条件判断：是否搜到视频)
    def route_after_crawler(state):
        """验证：是否搜索到视频？"""
        video_list = state.get("video_list", [])
        
        if len(video_list) > 0:
            logger.info(f"[Workflow] ✅ YouTube Crawler成功：搜索到 {len(video_list)} 个视频")
            return "human_review_1"
        else:
            logger.error(f"[Workflow] ❌ YouTube Crawler失败：未搜索到符合条件的视频")
            logger.error(f"[Workflow] 💡 容错建议：调整搜索条件（关键词、时间范围、最低观看量等）")
            return END
    
    workflow.add_conditional_edges(
        "youtube_crawler",
        route_after_crawler,
        {
            "human_review_1": "human_review_1",
            END: END
        }
    )
    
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
    
    # Phase 2: 串行处理流程（🔥 带容错与重试）
    
    # 🔥 下载后的条件路由：成功 | Cookie错误 | 致命错误
    def route_after_download(state):
        """
        下载后的智能路由：
        1. 检查下载是否成功
        2. Cookie错误 → 刷新Cookie并重试
        3. 其他错误 → 记录但继续（部分失败不影响整体）
        4. 多次重试失败 → 终止
        """
        selected_videos = state.get("selected_videos", [])
        retry_count = state.get("download_retry_count", 0)
        max_retries = 3
        
        # 检查是否有视频成功下载
        has_success = False
        has_cookie_error = False
        all_failed = True
        
        for video in selected_videos:
            if video.get("video_file"):
                has_success = True
                all_failed = False
            elif "cookie" in str(video.get("download_error", "")).lower():
                has_cookie_error = True
        
        # 决策逻辑
        if has_success:
            # 至少有一个成功 → 继续
            logger.info(f"[Workflow] ✅ 下载成功，继续流程")
            return "transcription"
        
        if has_cookie_error and retry_count < max_retries:
            # Cookie错误且未超过重试次数 → 刷新Cookie
            logger.warning(f"[Workflow] 🍪 检测到Cookie错误，刷新Cookie并重试 ({retry_count+1}/{max_retries})")
            state["download_retry_count"] = retry_count + 1
            return "cookie_manager"
        
        if all_failed and retry_count >= max_retries:
            # 全部失败且超过重试次数 → 终止
            logger.error(f"[Workflow] ❌ 下载失败且重试{max_retries}次后仍失败，终止流程")
            return END
        
        # 部分成功或其他错误 → 继续但记录
        logger.warning(f"[Workflow] ⚠️  部分下载失败，继续流程")
        return "transcription"
    
    workflow.add_conditional_edges(
        "download",
        route_after_download,
        {
            "transcription": "transcription",
            "cookie_manager": "cookie_manager",
            END: END
        }
    )
    
    # 🔥 Cookie Manager 刷新后 → 重试下载
    workflow.add_edge("cookie_manager", "download")
    
    # 🔥 Transcription后的条件路由
    def route_after_transcription(state):
        """
        检查transcription是否成功：
        1. 至少有一个视频有transcript或subtitle → 继续
        2. 全部失败 → 终止
        """
        selected_videos = state.get("selected_videos", [])
        
        has_valid_content = any(
            video.get("subtitle_file") or video.get("transcript")
            for video in selected_videos
        )
        
        if has_valid_content:
            logger.info(f"[Workflow] ✅ Transcription成功，继续到Translation")
            return "translation"
        else:
            logger.error(f"[Workflow] ❌ 所有视频的Transcription都失败，终止流程")
            return END
    
    workflow.add_conditional_edges(
        "transcription",
        route_after_transcription,
        {
            "translation": "translation",
            END: END
        }
    )
    
    # 🔥 Translation后的条件路由
    def route_after_translation(state):
        """
        检查translation是否成功：
        1. 至少有一个视频有translated_subtitles → 继续
        2. 全部失败 → 终止
        """
        selected_videos = state.get("selected_videos", [])
        
        has_translation = any(
            video.get("translated_subtitles")
            for video in selected_videos
        )
        
        if has_translation:
            logger.info(f"[Workflow] ✅ Translation成功，继续到Summary")
            return "summary"
        else:
            logger.error(f"[Workflow] ❌ 所有视频的Translation都失败，终止流程")
            return END
    
    workflow.add_conditional_edges(
        "translation",
        route_after_translation,
        {
            "summary": "summary",
            END: END
        }
    )
    
    # 🔥 Summary后的条件路由（启动并行处理）
    def route_after_summary(state):
        """
        检查summary是否成功：
        1. 至少有一个视频有key_segments → 启动并行处理
        2. 全部失败 → 终止
        """
        selected_videos = state.get("selected_videos", [])
        
        success_videos = [
            v for v in selected_videos 
            if v.get("key_segments") and len(v.get("key_segments", [])) > 0
        ]
        
        if len(success_videos) > 0:
            logger.info(f"[Workflow] ✅ Summary成功：{len(success_videos)}/{len(selected_videos)} 个视频提取到关键片段")
            logger.info(f"[Workflow] 🚀 启动并行处理：Video Edit & TTS Optimizer")
            # 🔥 使用Send启动并行处理
            return [
                Send("video_edit", state),
                Send("tts_optimizer", state)
            ]
        else:
            logger.error(f"[Workflow] ❌ Summary失败：所有视频都无法提取关键片段")
            logger.error(f"[Workflow] 💡 容错建议：检查DeepSeek API或调整prompt")
            return END
    
    workflow.add_conditional_edges(
        "summary",
        route_after_summary
    )
    
    # 🔥 Video Edit后的条件路由（指向check_merge_ready）
    def route_after_video_edit(state):
        """
        检查video_edit是否成功：
        1. 至少有一个视频有edited_video_file → check_merge_ready
        2. 全部失败 → 终止
        """
        selected_videos = state.get("selected_videos", [])
        
        success_videos = [
            v for v in selected_videos 
            if v.get("edited_video_file")
        ]
        
        if len(success_videos) > 0:
            logger.info(f"[Workflow] ✅ Video Edit成功：{len(success_videos)}/{len(selected_videos)} 个视频剪辑成功")
            return "check_merge_ready"
        else:
            logger.error(f"[Workflow] ❌ Video Edit失败：所有视频剪辑失败")
            logger.error(f"[Workflow] 💡 容错建议：检查FFmpeg/MoviePy安装")
            return END
    
    workflow.add_conditional_edges(
        "video_edit",
        route_after_video_edit,
        {
            "check_merge_ready": "check_merge_ready",
            END: END
        }
    )
    
    # Phase 2.5: TTS处理流程（🆕 核心流程，带条件检查）
    # 🔥 TTS Optimizer → TTS Aligned (添加条件判断，不再无条件)
    def route_after_tts_optimizer(state):
        """
        🔥 验证：DeepSeek语义切分是否成功？
        """
        selected_videos = state.get("selected_videos", [])
        
        success_videos = []
        for video in selected_videos:
            optimized_segments = video.get("tts_optimized_segments", {})
            
            # 验证：是否有优化后的segments
            if not optimized_segments:
                continue
            
            # 验证：segments是否有数据
            all_segments = []
            for segment_id, segments_list in optimized_segments.items():
                if isinstance(segments_list, list):
                    all_segments.extend(segments_list)
            
            if len(all_segments) > 0:
                success_videos.append(video)
        
        if len(success_videos) > 0:
            logger.info(f"[Workflow] ✅ TTS Optimizer成功：{len(success_videos)}/{len(selected_videos)} 个视频语义切分成功")
            return "tts_aligned"
        else:
            logger.error(f"[Workflow] ❌ TTS Optimizer失败：所有视频语义切分失败")
            logger.error(f"[Workflow] 💡 容错建议：检查DeepSeek API或prompt设计")
            return END
    
    workflow.add_conditional_edges(
        "tts_optimizer",
        route_after_tts_optimizer,
        {
            "tts_aligned": "tts_aligned",
            END: END
        }
    )
    
    # 🔥 TTS Aligned后的条件路由（指向check_merge_ready）
    def route_after_tts(state):
        """
        检查TTS是否成功：
        1. 至少有一个视频有tts_audio_file → check_merge_ready
        2. 全部失败 → 终止
        """
        selected_videos = state.get("selected_videos", [])
        
        success_videos = [
            v for v in selected_videos 
            if v.get("tts_audio_file")
        ]
        
        if len(success_videos) > 0:
            logger.info(f"[Workflow] ✅ TTS Aligned成功：{len(success_videos)}/{len(selected_videos)} 个视频TTS生成成功")
            return "check_merge_ready"
        else:
            logger.error(f"[Workflow] ❌ TTS Aligned失败：所有视频TTS生成失败")
            logger.error(f"[Workflow] 💡 容错建议：检查腾讯云TTS API配额")
            return END
    
    workflow.add_conditional_edges(
        "tts_aligned",
        route_after_tts,
        {
            "check_merge_ready": "check_merge_ready",
            END: END
        }
    )
    
    # 🔥 并行汇总节点：check_merge_ready
    workflow.add_node("check_merge_ready", lambda state: state)  # 占位节点
    
    def route_check_merge_ready(state):
        """
        🔥 并行汇总：检查Video Edit和TTS Aligned是否都成功
        """
        selected_videos = state.get("selected_videos", [])
        
        # 找出同时有edited_video_file和tts_audio_file的视频
        ready_videos = [
            v for v in selected_videos
            if v.get("edited_video_file") and v.get("tts_audio_file")
        ]
        
        if len(ready_videos) > 0:
            logger.info(f"[Workflow] ✅ 并行任务完成：{len(ready_videos)} 个视频ready for Final Merge")
            return "final_merge"
        else:
            videos_with_edited = [v for v in selected_videos if v.get("edited_video_file")]
            videos_with_tts = [v for v in selected_videos if v.get("tts_audio_file")]
            
            logger.error(f"[Workflow] ❌ 并行任务失败：无视频可以进行Final Merge")
            if len(videos_with_edited) == 0:
                logger.error(f"   ❌ Video Edit全部失败")
            if len(videos_with_tts) == 0:
                logger.error(f"   ❌ TTS全部失败")
            return END
    
    workflow.add_conditional_edges(
        "check_merge_ready",
        route_check_merge_ready,
        {
            "final_merge": "final_merge",
            END: END
        }
    )
    
    # 🔥 Final Merge后的条件路由
    def route_after_final_merge(state):
        """
        检查final_merge是否成功：
        1. 至少有一个视频有final_video_file → 继续
        2. 全部失败 → 终止
        """
        selected_videos = state.get("selected_videos", [])
        
        has_final_video = any(
            video.get("final_video_file")
            for video in selected_videos
        )
        
        if has_final_video:
            logger.info(f"[Workflow] ✅ Final Merge成功，继续到Script Gen")
            return "script_gen"
        else:
            logger.error(f"[Workflow] ❌ 所有视频的Final Merge都失败，终止流程")
            return END
    
    workflow.add_conditional_edges(
        "final_merge",
        route_after_final_merge,
        {
            "script_gen": "script_gen",
            END: END
        }
    )
    
    # Phase 3: 内容生成（串行，未来可改为并行）
    # ⚠️  注意：final_merge → script_gen 已经由条件边处理
    
    # 🔥 Script Gen → Thumbnail (条件判断)
    def route_after_script_gen(state):
        """验证：是否生成了发布文案？"""
        selected_videos = state.get("selected_videos", [])
        
        success_videos = [
            v for v in selected_videos 
            if v.get("script") and len(v.get("script", "").strip()) > 0
        ]
        
        if len(success_videos) > 0:
            logger.info(f"[Workflow] ✅ Script Gen成功：{len(success_videos)}/{len(selected_videos)} 个视频生成文案")
            return "thumbnail"
        else:
            logger.error(f"[Workflow] ❌ Script Gen失败：所有视频文案生成失败")
            logger.error(f"[Workflow] 💡 容错建议：检查LLM API")
            return END
    
    workflow.add_conditional_edges(
        "script_gen",
        route_after_script_gen,
        {
            "thumbnail": "thumbnail",
            END: END
        }
    )
    
    # 🔥 Thumbnail → Social Copy (条件判断)
    def route_after_thumbnail(state):
        """验证：是否生成了封面？"""
        selected_videos = state.get("selected_videos", [])
        
        success_videos = [
            v for v in selected_videos 
            if v.get("thumbnail_file")
        ]
        
        if len(success_videos) > 0:
            logger.info(f"[Workflow] ✅ Thumbnail成功：{len(success_videos)}/{len(selected_videos)} 个视频生成封面")
            return "social_copy"
        else:
            logger.error(f"[Workflow] ❌ Thumbnail失败：所有视频封面生成失败")
            logger.error(f"[Workflow] 💡 容错建议：检查视频关键帧提取")
            return END
    
    workflow.add_conditional_edges(
        "thumbnail",
        route_after_thumbnail,
        {
            "social_copy": "social_copy",
            END: END
        }
    )
    
    # 🔥 Social Copy → Human Review 2 (条件判断)
    def route_after_social_copy(state):
        """验证：是否生成了社交媒体文案？"""
        selected_videos = state.get("selected_videos", [])
        
        success_videos = [
            v for v in selected_videos 
            if v.get("social_copy")
        ]
        
        if len(success_videos) > 0:
            logger.info(f"[Workflow] ✅ Social Copy成功：{len(success_videos)}/{len(selected_videos)} 个视频生成社交文案")
            return "human_review_2"
        else:
            logger.error(f"[Workflow] ❌ Social Copy失败：所有视频社交文案生成失败")
            logger.error(f"[Workflow] 💡 容错建议：检查LLM API")
            return END
    
    workflow.add_conditional_edges(
        "social_copy",
        route_after_social_copy,
        {
            "human_review_2": "human_review_2",
            END: END
        }
    )
    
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
    if SqliteSaver is not None:
        try:
            checkpointer = SqliteSaver.from_conn_string("video_processing.db")
        except:
            checkpointer = SqliteSaver()  # 使用内存版本
    else:
        checkpointer = None
        logger.warning("未找到LangGraph checkpointer，状态持久化功能不可用")
    
    # 编译工作流
    if checkpointer:
        app = workflow.compile(
        checkpointer=checkpointer,
        interrupt_before=["human_review_1", "human_review_2"]  # 在两个审核点暂停
    )
    else:
        app = workflow.compile()  # 无状态持久化
    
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

