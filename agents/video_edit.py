"""
Video Edit Agent - 视频剪辑Agent

🎯 核心职责：
1. 根据Summary的关键片段时间戳提取视频片段
2. 拼接成完整短视频（3-5分钟）
3. 调整为竖屏比例（9:16）
4. 嵌入中文字幕（来自Summary）

📊 输入：
- video_file: 原始视频文件（.mp4）
- summary.key_segments: 关键片段列表（带时间戳）
- summary.subtitles: 字幕列表（带时间戳）

📦 输出：
- edited_video_file: 剪辑后的短视频（竖屏，带字幕，无配音）

🔧 技术方案：
- FFmpeg: 视频提取、拼接、裁剪
- MoviePy: 字幕嵌入（可选）
- 或纯FFmpeg实现所有功能
"""

import os
import json
import subprocess
import logging
import tempfile
from typing import Dict, Any, List

logger = logging.getLogger(__name__)


class VideoEditAgent:
    """视频剪辑Agent"""
    
    def __init__(self):
        """初始化Video Edit Agent"""
        logger.info("[Video Edit Agent] 初始化成功")
        
        # 检查FFmpeg是否安装
        self._check_ffmpeg()
    
    def _check_ffmpeg(self):
        """检查FFmpeg是否安装"""
        try:
            result = subprocess.run(
                ['ffmpeg', '-version'],
                capture_output=True,
                text=True,
                check=True
            )
            logger.info("[Video Edit Agent] FFmpeg已安装")
        except (subprocess.CalledProcessError, FileNotFoundError):
            logger.warning("[Video Edit Agent] FFmpeg未安装，部分功能可能受限")
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行视频剪辑
    
    Args:
        state: 当前状态
        
    Returns:
            更新后的状态（包含edited_video_file）
    """
        logger.info("[Video Edit Agent] 开始剪辑视频...")
    
    selected_videos = state.get("selected_videos", [])
    
    if not selected_videos:
            logger.warning("[Video Edit Agent] 没有选中的视频")
            state["logs"].append("[Video Edit Agent] 没有选中的视频，跳过剪辑")
        return state
    
        print(f"\n[Video Edit Agent] 准备剪辑 {len(selected_videos)} 个视频...")
        
        success_count = 0
        failed_count = 0
        
        for i, video in enumerate(selected_videos, 1):
            video_id = video["video_id"]
            title = video["title"]
            video_file = video.get("video_file")
            summary = video.get("summary")
            
            print(f"\n{'='*80}")
            print(f"[{i}/{len(selected_videos)}] 剪辑视频: {title[:60]}")
            print(f"视频ID: {video_id}")
            print(f"{'='*80}")
            
            # 检查必要数据
            if not video_file or not os.path.exists(video_file):
                failed_count += 1
                error_msg = f"[Video Edit Agent] 视频文件不存在: {video_file}"
                logger.error(error_msg)
                print(f"❌ {error_msg}")
                continue
            
            if not summary or "content_analysis" not in summary:
                failed_count += 1
                error_msg = f"[Video Edit Agent] 缺少summary数据: {video_id}"
                logger.error(error_msg)
                print(f"❌ {error_msg}")
                continue
            
            if "key_segments" not in summary["content_analysis"]:
                failed_count += 1
                error_msg = f"[Video Edit Agent] summary中缺少key_segments: {video_id}"
                logger.error(error_msg)
                print(f"❌ {error_msg}")
                continue
            
            try:
                # 剪辑视频
                edited_file = await self._edit_video(
                    video_file=video_file,
                    key_segments=summary["content_analysis"]["key_segments"],
                    subtitles=summary["subtitles"],
                    video_id=video_id
                )
                
                # 更新state
                video["edited_video_file"] = edited_file
                
                success_count += 1
                logger.info(f"[Video Edit Agent] 剪辑成功: {video_id}")
                print(f"✅ 剪辑成功: {edited_file}")
                
            except Exception as e:
                failed_count += 1
                error_msg = f"[Video Edit Agent] 剪辑失败 ({video_id}): {str(e)}"
        logger.error(error_msg)
                print(f"❌ {error_msg}")
                
        if "error_messages" not in state:
            state["error_messages"] = []
        state["error_messages"].append(error_msg)
        
        summary_text = f"[Video Edit Agent] 完成: 成功{success_count}个, 失败{failed_count}个"
        state["logs"].append(summary_text)
        logger.info(summary_text)
        print(f"\n✅ {summary_text}")
        
        return state
    
    async def _edit_video(
        self,
        video_file: str,
        key_segments: List[Dict[str, Any]],
        subtitles: List[Dict[str, Any]],
        video_id: str
    ) -> str:
        """
        剪辑视频的核心逻辑（使用FFmpeg）
        
        Args:
            video_file: 原始视频文件
            key_segments: 关键片段列表
            subtitles: 字幕列表
            video_id: 视频ID
            
        Returns:
            剪辑后的视频文件路径
        """
        print("\n📊 剪辑步骤:")
        
        video_dir = os.path.dirname(video_file)
        output_file = os.path.join(video_dir, f"{video_id}_edited.mp4")
        
        # 创建临时目录
        temp_dir = tempfile.mkdtemp(prefix="video_edit_")
        
        try:
            # 1. 提取关键片段
            print("1️⃣  提取关键片段...")
            segment_files = self._extract_segments_ffmpeg(video_file, key_segments, temp_dir)
            
            # 2. 拼接成完整视频
            print("2️⃣  拼接视频片段...")
            concatenated_file = self._concatenate_segments_ffmpeg(segment_files, temp_dir)
            
            # 3. 嵌入字幕（保持原视频尺寸）
            print("3️⃣  嵌入中文字幕...")
            subtitle_file = self._create_srt_file(subtitles, temp_dir)
            final_file = self._add_subtitles_ffmpeg(concatenated_file, subtitle_file, output_file)
            
            print("4️⃣  视频剪辑完成！")
            print(f"   ✅ 保持原视频尺寸，未改变分辨率")
            
            return final_file
            
        finally:
            # 清理临时文件
            print("5️⃣  清理临时资源...")
            import shutil
            try:
                shutil.rmtree(temp_dir)
            except:
                pass
    
    def _extract_segments_ffmpeg(
        self,
        video_file: str,
        key_segments: List[Dict[str, Any]],
        temp_dir: str
    ) -> List[str]:
        """
        使用FFmpeg提取关键片段
        
        Args:
            video_file: 原始视频文件
            key_segments: 关键片段列表
            temp_dir: 临时目录
            
        Returns:
            片段文件路径列表
        """
        segment_files = []
        
        for i, segment in enumerate(key_segments, 1):
            start_time = segment["start_time"]
            end_time = segment["end_time"]
            duration = segment["duration_seconds"]
            
            # 输出文件
            segment_file = os.path.join(temp_dir, f"segment_{i:02d}.mp4")
            
            # FFmpeg命令：提取片段
            cmd = [
                'ffmpeg',
                '-i', video_file,
                '-ss', start_time,  # 开始时间
                '-to', end_time,    # 结束时间
                '-c', 'copy',       # 复制流（快速）
                '-y',               # 覆盖输出文件
                segment_file
            ]
            
            try:
                subprocess.run(cmd, check=True, capture_output=True)
                segment_files.append(segment_file)
                print(f"   片段{i}: {segment['topic']} ({duration}秒) ✅")
            except subprocess.CalledProcessError as e:
                logger.error(f"提取片段{i}失败: {e.stderr.decode()}")
                raise
        
        return segment_files
    
    def _concatenate_segments_ffmpeg(
        self,
        segment_files: List[str],
        temp_dir: str
    ) -> str:
        """
        使用FFmpeg拼接视频片段
        
        Args:
            segment_files: 片段文件列表
            temp_dir: 临时目录
            
        Returns:
            拼接后的视频文件路径
        """
        # 创建文件列表
        file_list_path = os.path.join(temp_dir, "filelist.txt")
        with open(file_list_path, 'w') as f:
            for segment_file in segment_files:
                f.write(f"file '{segment_file}'\n")
        
        # 输出文件
        concatenated_file = os.path.join(temp_dir, "concatenated.mp4")
        
        # FFmpeg命令：拼接视频
        cmd = [
            'ffmpeg',
            '-f', 'concat',
            '-safe', '0',
            '-i', file_list_path,
            '-c', 'copy',       # 复制流（快速）
            '-y',
            concatenated_file
        ]
        
        try:
            subprocess.run(cmd, check=True, capture_output=True)
            
            # 计算总时长
            result = subprocess.run(
                ['ffprobe', '-v', 'error', '-show_entries', 
                 'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1',
                 concatenated_file],
                capture_output=True,
                text=True
            )
            total_duration = float(result.stdout.strip())
            print(f"   总时长: {total_duration:.1f}秒 ({total_duration/60:.1f}分钟)")
            
            return concatenated_file
        except subprocess.CalledProcessError as e:
            logger.error(f"拼接视频失败: {e.stderr.decode()}")
            raise
    
    def _convert_to_vertical_ffmpeg(
        self,
        input_file: str,
        temp_dir: str
    ) -> str:
        """
        使用FFmpeg调整为竖屏比例（9:16）
        
        Args:
            input_file: 输入视频文件
            temp_dir: 临时目录
            
        Returns:
            竖屏视频文件路径
        """
        # 获取原视频尺寸
        result = subprocess.run(
            ['ffprobe', '-v', 'error', '-select_streams', 'v:0',
             '-show_entries', 'stream=width,height',
             '-of', 'csv=p=0', input_file],
            capture_output=True,
            text=True
        )
        w, h = map(int, result.stdout.strip().split(','))
        
        # 计算竖屏尺寸（9:16）
        target_ratio = 9 / 16
        current_ratio = w / h
        
        # 输出文件
        vertical_file = os.path.join(temp_dir, "vertical.mp4")
        
        if current_ratio > target_ratio:
            # 原视频太宽，裁剪左右
            new_w = int(h * target_ratio)
            crop_filter = f"crop={new_w}:{h}"
        else:
            # 原视频太高，裁剪上下
            new_h = int(w / target_ratio)
            crop_filter = f"crop={w}:{new_h}"
        
        # FFmpeg命令：裁剪视频
        cmd = [
            'ffmpeg',
            '-i', input_file,
            '-vf', crop_filter,
            '-c:v', 'libx264',  # 重新编码
            '-preset', 'medium',
            '-crf', '23',
            '-c:a', 'copy',      # 音频复制
            '-y',
            vertical_file
        ]
        
        try:
            subprocess.run(cmd, check=True, capture_output=True)
            
            # 获取输出尺寸
            result = subprocess.run(
                ['ffprobe', '-v', 'error', '-select_streams', 'v:0',
                 '-show_entries', 'stream=width,height',
                 '-of', 'csv=p=0', vertical_file],
                capture_output=True,
                text=True
            )
            new_w, new_h = map(int, result.stdout.strip().split(','))
            print(f"   原尺寸: {w}x{h} → 竖屏尺寸: {new_w}x{new_h}")
            
            return vertical_file
        except subprocess.CalledProcessError as e:
            logger.error(f"转换竖屏失败: {e.stderr.decode()}")
            raise
    
    def _create_srt_file(
        self,
        subtitles: List[Dict[str, Any]],
        temp_dir: str
    ) -> str:
        """
        创建SRT字幕文件
        
        Args:
            subtitles: 字幕列表
            temp_dir: 临时目录
            
        Returns:
            SRT文件路径
        """
        srt_file = os.path.join(temp_dir, "subtitles.srt")
        
        with open(srt_file, 'w', encoding='utf-8') as f:
            for i, subtitle in enumerate(subtitles, 1):
                start = subtitle["start"]
                end = subtitle["end"]
                text = subtitle["text"]
                
                # SRT格式
                f.write(f"{i}\n")
                f.write(f"{self._seconds_to_srt_time(start)} --> {self._seconds_to_srt_time(end)}\n")
                f.write(f"{text}\n\n")
        
        print(f"   生成了 {len(subtitles)} 条字幕")
        
        return srt_file
    
    def _add_subtitles_ffmpeg(
        self,
        input_file: str,
        subtitle_file: str,
        output_file: str
    ) -> str:
        """
        使用FFmpeg嵌入字幕
        
        Args:
            input_file: 输入视频文件
            subtitle_file: 字幕文件（SRT）
            output_file: 输出视频文件
            
        Returns:
            输出文件路径
        """
        # FFmpeg命令：嵌入字幕
        cmd = [
            'ffmpeg',
            '-i', input_file,
            '-vf', f"subtitles={subtitle_file}:force_style='FontSize=24,PrimaryColour=&HFFFFFF,OutlineColour=&H000000,Outline=2'",
            '-c:v', 'libx264',
            '-preset', 'medium',
            '-crf', '23',
            '-c:a', 'copy',
            '-y',
            output_file
        ]
        
        try:
            subprocess.run(cmd, check=True, capture_output=True)
            print(f"   已保存: {output_file}")
            return output_file
        except subprocess.CalledProcessError as e:
            logger.error(f"嵌入字幕失败: {e.stderr.decode()}")
            raise
    
    def _seconds_to_srt_time(self, seconds: float) -> str:
        """
        将秒数转换为SRT时间格式
        
        Args:
            seconds: 秒数
            
        Returns:
            SRT时间格式字符串（HH:MM:SS,mmm）
        """
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)
        
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"
    
    def _time_to_seconds(self, time_str: str) -> float:
        """
        将时间字符串转换为秒数
        
        Args:
            time_str: 时间字符串（格式：HH:MM:SS.mmm 或 HH:MM:SS）
            
        Returns:
            秒数
        """
        # 移除可能的毫秒部分
        if '.' in time_str:
            time_str, ms = time_str.split('.')
            ms = float(f"0.{ms}")
        else:
            ms = 0
        
        # 分割时分秒
        parts = time_str.split(':')
        
        if len(parts) == 3:
            h, m, s = parts
            seconds = int(h) * 3600 + int(m) * 60 + int(s) + ms
        elif len(parts) == 2:
            m, s = parts
            seconds = int(m) * 60 + int(s) + ms
        else:
            seconds = int(parts[0]) + ms
        
        return seconds


def video_edit_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Video Edit Agent入口函数（LangGraph节点）
    
    Args:
        state: 当前状态
        
    Returns:
        更新后的状态
    """
    import asyncio
    
    # 创建Agent并执行
    agent = VideoEditAgent()
    
    # 运行异步任务
    result = asyncio.run(agent.execute(state))
    
    return result
