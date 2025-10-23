"""
Transcription Agent - 语音识别Agent

使用OpenAI Whisper进行语音转文字
仅在视频没有字幕时执行
"""

from typing import Dict, Any
import os
import logging

logger = logging.getLogger(__name__)


def transcription_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Transcription Agent: 语音转文字
    
    使用Whisper模型识别视频中的语音，生成字幕
    
    Args:
        state: 当前状态
        
    Returns:
        更新后的状态（添加subtitle_file和transcript）
    """
    logger.info("[Transcription Agent] 开始语音识别...")
    
    selected_videos = state.get("selected_videos", [])
    
    if not selected_videos:
        logger.warning("[Transcription Agent] 没有待处理的视频")
        return state
    
    # 导入Whisper（延迟导入，避免未安装时出错）
    try:
        import whisper
    except ImportError:
        error_msg = "[Transcription Agent] 错误: 请安装openai-whisper (pip install openai-whisper)"
        logger.error(error_msg)
        state["logs"].append(error_msg)
        if "error_messages" not in state:
            state["error_messages"] = []
        state["error_messages"].append(error_msg)
        return state
    
    # 加载Whisper模型
    try:
        model_name = "large-v3"  # 可以从配置文件读取
        logger.info(f"[Transcription Agent] 加载Whisper模型: {model_name}")
        model = whisper.load_model(model_name)
    except Exception as e:
        error_msg = f"[Transcription Agent] 模型加载失败: {str(e)}"
        logger.error(error_msg)
        state["logs"].append(error_msg)
        if "error_messages" not in state:
            state["error_messages"] = []
        state["error_messages"].append(error_msg)
        return state
    
    transcribe_count = 0
    
    for i, video in enumerate(selected_videos, 1):
        title = video["title"][:40]
        
        # 检查是否已有字幕
        if video.get("subtitle_file") and os.path.exists(video["subtitle_file"]):
            logger.info(f"[Transcription Agent] [{i}/{len(selected_videos)}] 跳过（已有字幕）: {title}")
            continue
        
        video_file = video.get("video_file")
        if not video_file or not os.path.exists(video_file):
            logger.warning(f"[Transcription Agent] 视频文件不存在: {title}")
            continue
        
        logger.info(f"[Transcription Agent] [{i}/{len(selected_videos)}] 正在识别语音: {title}")
        print(f"\n[{i}/{len(selected_videos)}] 正在识别语音: {title} (这可能需要几分钟...)")
        
        try:
            # 执行语音识别
            result = model.transcribe(
                video_file,
                language="en",
                verbose=False
            )
            
            # 保存字幕
            subtitle_file = video_file.replace(".mp4", ".srt")
            _save_as_srt(result["segments"], subtitle_file)
            
            # 更新视频信息
            video["subtitle_file"] = subtitle_file
            video["transcript"] = result["text"]
            
            transcribe_count += 1
            state["logs"].append(f"[Transcription Agent] 识别成功: {title}")
            logger.info(f"[Transcription Agent] 成功: {subtitle_file}")
            
        except Exception as e:
            error_msg = f"[Transcription Agent] 识别失败 ({title}): {str(e)}"
            state["logs"].append(error_msg)
            if "error_messages" not in state:
                state["error_messages"] = []
            state["error_messages"].append(error_msg)
            logger.error(error_msg)
    
    summary = f"[Transcription Agent] 语音识别完成: 共处理{transcribe_count}个视频"
    state["logs"].append(summary)
    logger.info(summary)
    
    if transcribe_count > 0:
        print(f"\n✅ {summary}")
    
    return state


def _save_as_srt(segments: list, output_file: str):
    """
    将Whisper识别结果保存为SRT格式
    
    Args:
        segments: Whisper返回的segments列表
        output_file: 输出文件路径
    """
    with open(output_file, 'w', encoding='utf-8') as f:
        for i, segment in enumerate(segments, 1):
            # 序号
            f.write(f"{i}\n")
            
            # 时间轴
            start_time = _format_timestamp(segment['start'])
            end_time = _format_timestamp(segment['end'])
            f.write(f"{start_time} --> {end_time}\n")
            
            # 文本
            text = segment['text'].strip()
            f.write(f"{text}\n\n")


def _format_timestamp(seconds: float) -> str:
    """
    将秒数转换为SRT时间格式
    
    Args:
        seconds: 秒数
        
    Returns:
        SRT格式的时间字符串 (HH:MM:SS,mmm)
    """
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

