"""
Agent模块初始化
"""

from .orchestrator import orchestrator_agent
from .youtube_crawler import YouTubeCrawlerAgent, youtube_crawler_agent
from .cookie_manager_final import cookie_manager_agent  # 🔥 Cookie管理与刷新
from .download import download_agent
from .transcription import transcription_agent
from .translation import translation_agent
from .video_edit_simple import video_edit_agent
from .summary import summary_agent
from .tts_text_optimizer import tts_text_optimizer_agent  # 🆕 DeepSeek语义切分
from .tts_aligned import tts_aligned_agent  # 🆕 超自然大模型音色TTS
from .final_merge import final_merge_agent  # 🆕 视频音频合成
from .script_generation import script_generation_agent
from .thumbnail import thumbnail_agent
from .social_copy import social_copy_agent
from .human_review import human_review_1_node, human_review_2_node
from .publishers import douyin_publisher_agent, xiaohongshu_publisher_agent

__all__ = [
    "orchestrator_agent",
    "YouTubeCrawlerAgent",
    "youtube_crawler_agent",
    "cookie_manager_agent",  # 🔥
    "download_agent",
    "transcription_agent",
    "translation_agent",
    "video_edit_agent",
    "summary_agent",
    "tts_text_optimizer_agent",  # 🆕
    "tts_aligned_agent",  # 🆕
    "final_merge_agent",  # 🆕
    "script_generation_agent",
    "thumbnail_agent",
    "social_copy_agent",
    "human_review_1_node",
    "human_review_2_node",
    "douyin_publisher_agent",
    "xiaohongshu_publisher_agent",
]

