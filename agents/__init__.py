"""
Agent模块初始化
"""

from .orchestrator import orchestrator_agent
from .youtube_crawler import YouTubeCrawlerAgent, youtube_crawler_agent
from .download import download_agent
from .transcription import transcription_agent
from .translation import translation_agent
from .video_edit_simple import video_edit_agent
from .summary import summary_agent
from .tts_tencent_ssml import tts_agent  # 腾讯云TTS（SSML版，带智能停顿，可调语速）
from .final_merge import final_merge_agent
from .script_generation import script_generation_agent
from .thumbnail import thumbnail_agent
from .social_copy import social_copy_agent
from .human_review import human_review_1_node, human_review_2_node
from .publishers import douyin_publisher_agent, xiaohongshu_publisher_agent

__all__ = [
    "orchestrator_agent",
    "YouTubeCrawlerAgent",
    "youtube_crawler_agent",
    "download_agent",
    "transcription_agent",
    "translation_agent",
    "video_edit_agent",
    "summary_agent",
    "script_generation_agent",
    "thumbnail_agent",
    "social_copy_agent",
    "human_review_1_node",
    "human_review_2_node",
    "douyin_publisher_agent",
    "xiaohongshu_publisher_agent",
]

