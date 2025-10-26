"""
LangGraph状态定义
定义整个视频处理流程的共享状态
"""

from typing import TypedDict, Annotated, Optional, List, Dict, Any
import operator


class VideoProcessState(TypedDict):
    """视频处理流程的完整状态"""
    
    # ========== 输入配置 ==========
    user_input: Dict[str, Any]  # 用户输入的完整配置
    
    # ========== Phase 1: 视频搜索 ==========
    search_strategy: str  # "by_keywords" or "by_channel"
    search_keywords: List[str]  # 搜索关键词
    target_channel: Optional[str]  # 目标频道名
    top_n: int  # 获取视频数量
    time_range: str  # 时间范围
    min_views: int  # 最低观看量
    video_list: List[Dict[str, Any]]  # YouTube Crawler返回的视频列表
    
    # ========== Phase 1.5: 人工审核1 ==========
    selected_videos: List[Dict[str, Any]]  # 用户选择的视频列表
    
    # ========== Phase 2: 视频处理 ==========
    target_duration: int  # 目标剪辑时长（秒）
    aspect_ratio: str  # 画面比例
    platforms: List[str]  # 发布平台
    
    # ========== Cookie Manager ==========
    cookies_file: Optional[str]  # 🔥 Cookies文件路径（用于yt-dlp下载）
    download_retry_count: int  # 🔥 下载重试次数（用于容错机制）
    
    # ========== 下载后的文件 ==========
    downloaded_videos: List[Dict[str, Any]]  # 已下载的视频文件信息
    translated_subtitles: List[Dict[str, Any]]  # 已翻译的字幕文件信息
    
    # ========== Phase 3.5: 人工审核2 ==========
    publish_approved: bool  # 是否批准发布
    
    # ========== 配置信息 ==========
    config: Dict[str, Any]  # 🔥 全局配置（传递给各个Agent）
    
    # ========== 控制流与日志 ==========
    current_phase: str  # 当前执行阶段
    logs: Annotated[List[str], operator.add]  # 日志记录
    error_messages: Annotated[List[str], operator.add]  # 错误信息
    session_id: str  # 会话ID
    errors: List[str]  # 错误列表（兼容旧代码）

