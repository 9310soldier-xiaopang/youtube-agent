"""
Video Edit Agent - 视频剪辑Agent

使用FFmpeg和MoviePy进行视频剪辑、裁剪、添加字幕
"""

from typing import Dict, Any
import os
import logging

logger = logging.getLogger(__name__)


def video_edit_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Video Edit Agent: 视频剪辑
    
    功能:
    1. 去除片头片尾
    2. 裁剪到目标时长
    3. 调整画面比例（竖屏9:16）
    4. 添加中文字幕
    
    Args:
        state: 当前状态
        
    Returns:
        更新后的状态（添加edited_video_file）
    """
    logger.info("[Video Edit Agent] 开始视频剪辑...")
    
    selected_videos = state.get("selected_videos", [])
    target_duration = state.get("target_duration", 180)
    aspect_ratio = state.get("aspect_ratio", "9:16")
    
    if not selected_videos:
        logger.warning("[Video Edit Agent] 没有待处理的视频")
        return state
    
    # 导入MoviePy（延迟导入）
    try:
        from moviepy.editor import VideoFileClip, TextClip, CompositeVideoClip
        from moviepy.video.tools.subtitles import SubtitlesClip
    except ImportError:
        error_msg = "[Video Edit Agent] 错误: 请安装moviepy (pip install moviepy)"
        logger.error(error_msg)
        state["logs"].append(error_msg)
        if "error_messages" not in state:
            state["error_messages"] = []
        state["error_messages"].append(error_msg)
        return state
    
    # 创建输出目录
    output_dir = "edited"
    os.makedirs(output_dir, exist_ok=True)
    
    success_count = 0
    
    for i, video in enumerate(selected_videos, 1):
        title = video["title"][:40]
        video_file = video.get("video_file")
        subtitle_file = video.get("chinese_subtitle_file")
        
        if not video_file or not os.path.exists(video_file):
            logger.warning(f"[Video Edit Agent] 视频文件不存在: {title}")
            continue
        
        logger.info(f"[Video Edit Agent] [{i}/{len(selected_videos)}] 正在剪辑: {title}")
        print(f"\n[{i}/{len(selected_videos)}] 正在剪辑视频: {title}")
        
        try:
            # 加载视频
            clip = VideoFileClip(video_file)
            
            # 去片头片尾（前10秒，后20秒）
            if clip.duration > 30:
                clip = clip.subclip(10, clip.duration - 20)
            
            # 裁剪到目标时长
            if clip.duration > target_duration:
                clip = clip.subclip(0, target_duration)
            
            # 调整画面比例
            if aspect_ratio == "9:16":
                # 竖屏: 1080x1920
                target_width = 1080
                target_height = 1920
                
                # 计算裁剪区域（保持中心）
                if clip.w / clip.h > target_width / target_height:
                    # 视频更宽，裁剪宽度
                    new_width = int(clip.h * target_width / target_height)
                    clip = clip.crop(
                        x_center=clip.w / 2,
                        width=new_width,
                        height=clip.h
                    )
                else:
                    # 视频更高，裁剪高度
                    new_height = int(clip.w * target_height / target_width)
                    clip = clip.crop(
                        y_center=clip.h / 2,
                        width=clip.w,
                        height=new_height
                    )
                
                # 缩放到目标尺寸
                clip = clip.resize((target_width, target_height))
            
            # 添加中文字幕（如果有）
            if subtitle_file and os.path.exists(subtitle_file):
                try:
                    generator = lambda txt: TextClip(
                        txt,
                        font='Arial',
                        fontsize=40,
                        color='white',
                        stroke_color='black',
                        stroke_width=2,
                        method='caption',
                        size=(clip.w * 0.9, None)
                    )
                    
                    subtitles = SubtitlesClip(subtitle_file, generator)
                    subtitles = subtitles.set_position(('center', 'bottom'))
                    
                    clip = CompositeVideoClip([clip, subtitles])
                except Exception as e:
                    logger.warning(f"[Video Edit Agent] 添加字幕失败: {str(e)}")
            
            # 输出
            output_file = os.path.join(output_dir, f"{video['video_id']}_edited.mp4")
            clip.write_videofile(
                output_file,
                codec="libx264",
                audio_codec="aac",
                temp_audiofile=f"temp_audio_{video['video_id']}.m4a",
                remove_temp=True,
                verbose=False,
                logger=None
            )
            
            # 关闭资源
            clip.close()
            
            # 更新视频信息
            video["edited_video_file"] = output_file
            
            success_count += 1
            state["logs"].append(f"[Video Edit Agent] 剪辑成功: {title}")
            logger.info(f"[Video Edit Agent] 成功: {output_file}")
            
        except Exception as e:
            error_msg = f"[Video Edit Agent] 剪辑失败 ({title}): {str(e)}"
            state["logs"].append(error_msg)
            if "error_messages" not in state:
                state["error_messages"] = []
            state["error_messages"].append(error_msg)
            logger.error(error_msg)
    
    summary = f"[Video Edit Agent] 剪辑完成: 成功{success_count}个"
    state["logs"].append(summary)
    logger.info(summary)
    
    print(f"\n✅ {summary}")
    
    return state

