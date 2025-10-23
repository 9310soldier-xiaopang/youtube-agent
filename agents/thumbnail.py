"""
Thumbnail Agent - 封面图生成Agent

从视频中提取帧并添加标题文字
"""

from typing import Dict, Any
import os
import logging

logger = logging.getLogger(__name__)


def thumbnail_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Thumbnail Agent: 生成视频封面图
    
    从视频中提取中间帧，添加标题文字
    
    Args:
        state: 当前状态
        
    Returns:
        更新后的状态（添加thumbnail_file）
    """
    logger.info("[Thumbnail Agent] 开始生成封面...")
    
    selected_videos = state.get("selected_videos", [])
    
    if not selected_videos:
        logger.warning("[Thumbnail Agent] 没有待处理的视频")
        return state
    
    # 导入依赖
    try:
        from PIL import Image, ImageDraw, ImageFont
        from moviepy.editor import VideoFileClip
    except ImportError:
        error_msg = "[Thumbnail Agent] 错误: 请安装PIL和moviepy"
        logger.error(error_msg)
        state["logs"].append(error_msg)
        return state
    
    # 创建输出目录
    output_dir = "thumbnails"
    os.makedirs(output_dir, exist_ok=True)
    
    success_count = 0
    
    for i, video in enumerate(selected_videos, 1):
        title = video["title"]
        video_file = video.get("edited_video_file") or video.get("video_file")
        
        if not video_file or not os.path.exists(video_file):
            logger.warning(f"[Thumbnail Agent] 视频文件不存在: {title[:40]}")
            continue
        
        logger.info(f"[Thumbnail Agent] [{i}/{len(selected_videos)}] 正在生成封面: {title[:40]}")
        print(f"\n[{i}/{len(selected_videos)}] 正在生成封面: {title[:40]}")
        
        try:
            # 提取视频中间帧
            clip = VideoFileClip(video_file)
            middle_time = clip.duration / 2
            frame = clip.get_frame(middle_time)
            clip.close()
            
            # 转换为PIL Image
            img = Image.fromarray(frame)
            
            # 在图片上添加标题
            draw = ImageDraw.Draw(img)
            
            # 尝试加载字体
            try:
                font = ImageFont.truetype("/System/Library/Fonts/PingFang.ttc", 80)
            except:
                try:
                    font = ImageFont.truetype("Arial.ttf", 80)
                except:
                    font = ImageFont.load_default()
            
            # 处理标题（截断到合适长度）
            title_text = title[:20]
            if len(title) > 20:
                title_text += "..."
            
            # 绘制文字（黑色描边+白色填充）
            x, y = 100, 100
            
            # 描边
            for offset_x in [-3, 0, 3]:
                for offset_y in [-3, 0, 3]:
                    draw.text(
                        (x + offset_x, y + offset_y),
                        title_text,
                        font=font,
                        fill="black"
                    )
            
            # 填充
            draw.text((x, y), title_text, font=font, fill="white")
            
            # 保存
            thumbnail_file = os.path.join(output_dir, f"{video['video_id']}_thumbnail.jpg")
            img.save(thumbnail_file, "JPEG", quality=95)
            
            video["thumbnail_file"] = thumbnail_file
            
            success_count += 1
            state["logs"].append(f"[Thumbnail Agent] 封面生成成功: {title[:40]}")
            logger.info(f"[Thumbnail Agent] 成功: {thumbnail_file}")
            
        except Exception as e:
            error_msg = f"[Thumbnail Agent] 生成失败 ({title[:40]}): {str(e)}"
            state["logs"].append(error_msg)
            if "error_messages" not in state:
                state["error_messages"] = []
            state["error_messages"].append(error_msg)
            logger.error(error_msg)
    
    summary_text = f"[Thumbnail Agent] 封面生成完成: 成功{success_count}个"
    state["logs"].append(summary_text)
    logger.info(summary_text)
    
    print(f"\n✅ {summary_text}")
    
    return state

