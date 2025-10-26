"""
Video Edit Agent - 简化版（只做片段合成，不改变尺寸）

🎯 核心功能：
1. 提取关键片段（按Summary的时间戳）
2. 拼接成完整视频（无损，使用-c copy）
3. 嵌入中文字幕

❌ 不做的事情：
- 不调整尺寸（保持原视频分辨率）
- 不旋转
- 不裁剪画面
- 不改变比例

📊 输入：
- video_file: 原始视频文件
- summary.key_segments: 关键片段（带时间戳）
- summary.subtitles: 字幕列表

📦 输出：
- edited_video_file: 剪辑后的视频（原尺寸，带字幕）
"""

import os
import subprocess
import logging
import tempfile
import shutil
from typing import Dict, Any, List

logger = logging.getLogger(__name__)


class VideoEditAgent:
    """视频剪辑Agent - 简化版"""
    
    def __init__(self):
        """初始化Video Edit Agent"""
        logger.info("[Video Edit Agent] 初始化成功")
        self._check_ffmpeg()
    
    def _check_ffmpeg(self):
        """检查FFmpeg是否安装"""
        try:
            subprocess.run(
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
            更新后的状态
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
            
            # 🔥 读取中文VTT文件（包含时间戳和翻译后的文本）
            chinese_vtt_file = video.get("chinese_subtitle_file")
            if not chinese_vtt_file or not os.path.exists(chinese_vtt_file):
                failed_count += 1
                error_msg = f"[Video Edit Agent] 中文VTT文件不存在: {chinese_vtt_file}"
                logger.error(error_msg)
                print(f"❌ {error_msg}")
                continue
            
            try:
                # 剪辑视频（传入中文VTT文件，不再使用summary["subtitles"]）
                edited_file, remapped_subtitles = await self._edit_video(
                    video_file=video_file,
                    key_segments=summary["content_analysis"]["key_segments"],
                    chinese_vtt_file=chinese_vtt_file,
                    video_id=video_id
                )
                
                # 更新state（保存重映射后的字幕，供TTS使用）
                video["edited_video_file"] = edited_file
                video["remapped_subtitles"] = remapped_subtitles  # 🔥 新增：保存字幕供TTS使用
                
                success_count += 1
                logger.info(f"[Video Edit Agent] 剪辑成功: {video_id}")
                print(f"✅ 剪辑成功: {edited_file}")
                print(f"   字幕数量: {len(remapped_subtitles)} 条（已保存到state）")
                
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
        chinese_vtt_file: str,
        video_id: str
    ) -> tuple[str, List[Dict[str, Any]]]:
        """
        🔥 新版：剪辑视频并从中文VTT裁剪+重映射字幕
        
        核心策略：
        1. 根据key_segments裁剪视频
        2. 从中文VTT裁剪对应时间段的字幕
        3. 重新计算字幕时间戳（映射到拼接后的视频）
        4. 嵌入重映射后的字幕
        
        Args:
            video_file: 原始视频文件
            key_segments: 关键片段列表（包含原视频时间戳）
            chinese_vtt_file: 中文VTT文件（包含时间戳+翻译后文本）
            video_id: 视频ID
            
        Returns:
            (剪辑后的视频文件路径, 重映射后的字幕列表)
        """
        print("\n📊 剪辑步骤（时间戳对齐模式）:")
        
        video_dir = os.path.dirname(video_file)
        output_file = os.path.join(video_dir, f"{video_id}_edited.mp4")
        
        # 创建临时目录
        temp_dir = tempfile.mkdtemp(prefix="video_edit_")
        
        try:
            # 1. 提取关键片段
            print("1️⃣  提取关键片段（基于原视频时间戳）...")
            segment_files = self._extract_segments(video_file, key_segments, temp_dir)
            
            # 2. 从中文VTT裁剪字幕并重映射时间戳
            print("2️⃣  从中文VTT裁剪字幕并重映射时间戳...")
            remapped_subtitles = self._extract_and_remap_subtitles(
                chinese_vtt_file=chinese_vtt_file,
                key_segments=key_segments
            )
            print(f"   ✅ 字幕时间戳已重映射：{len(remapped_subtitles)} 条")
            
            # 3. 拼接成完整视频
            print("3️⃣  拼接视频片段...")
            concatenated_file = self._concatenate_segments(segment_files, temp_dir)
            
            # 4. 嵌入字幕（保持原尺寸）
            print("4️⃣  嵌入重映射后的中文字幕...")
            subtitle_file = self._create_srt_file(remapped_subtitles, temp_dir)
            final_file = self._add_subtitles(concatenated_file, subtitle_file, output_file)
            
            print("5️⃣  视频剪辑完成！")
            print(f"   ✅ 保持原视频尺寸，未改变分辨率")
            print(f"   ✅ 视频画面和字幕时间戳严丝合缝对齐")
            
            return final_file, remapped_subtitles  # 🔥 返回字幕供TTS使用
            
        finally:
            # 清理临时文件
            print("6️⃣  清理临时资源...")
            try:
                shutil.rmtree(temp_dir)
            except:
                pass
    
    def _extract_and_remap_subtitles(
        self,
        chinese_vtt_file: str,
        key_segments: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        🔥 核心算法：从中文VTT裁剪字幕并重映射时间戳
        
        策略：
        1. 解析中文VTT，提取所有字幕（带时间戳）
        2. 遍历key_segments，筛选每个segment内的字幕
        3. 重新计算时间戳：original_time - segment_start + offset
        
        Args:
            chinese_vtt_file: 中文VTT文件路径
            key_segments: 关键片段列表
            
        Returns:
            重映射后的字幕列表 [{start, end, text}, ...]
        """
        # 1. 解析中文VTT
        all_subtitles = self._parse_vtt(chinese_vtt_file)
        print(f"   📖 中文VTT共有 {len(all_subtitles)} 条字幕")
        
        # 2. 逐个segment裁剪并重映射
        remapped_subtitles = []
        current_offset = 0.0  # 当前拼接后的视频时间偏移
        
        for i, segment in enumerate(key_segments, 1):
            # 解析segment时间
            seg_start = self._parse_time(segment['start_time'])
            seg_end = self._parse_time(segment['end_time'])
            
            print(f"   Segment {i}: [{segment['start_time']} - {segment['end_time']}]")
            print(f"      原视频时间: {seg_start:.2f}s - {seg_end:.2f}s")
            print(f"      拼接后偏移: {current_offset:.2f}s")
            
            # 筛选segment内的字幕
            segment_subtitles = [
                sub for sub in all_subtitles
                if seg_start <= sub['start_seconds'] < seg_end or
                   seg_start < sub['end_seconds'] <= seg_end or
                   (sub['start_seconds'] <= seg_start and sub['end_seconds'] >= seg_end)
            ]
            
            print(f"      裁剪字幕: {len(segment_subtitles)} 条")
            
            # 重映射时间戳
            for sub in segment_subtitles:
                # 计算新时间戳：相对于segment开始的时间 + 拼接后的偏移
                new_start = (sub['start_seconds'] - seg_start) + current_offset
                new_end = (sub['end_seconds'] - seg_start) + current_offset
                
                # 确保字幕在segment范围内
                new_start = max(new_start, current_offset)
                new_end = min(new_end, current_offset + (seg_end - seg_start))
                
                remapped_subtitles.append({
                    'start': new_start,
                    'end': new_end,
                    'text': sub['text']
                })
            
            # 更新偏移量（下一个segment的起始时间）
            current_offset += (seg_end - seg_start)
        
        return remapped_subtitles
    
    def _parse_vtt(self, vtt_file: str) -> List[Dict[str, Any]]:
        """
        解析VTT文件，提取时间戳和文本
        
        Args:
            vtt_file: VTT文件路径
            
        Returns:
            字幕列表 [{start_time, end_time, start_seconds, end_seconds, text}, ...]
        """
        with open(vtt_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        import re
        
        entries = []
        lines = content.split('\n')
        i = 0
        
        while i < len(lines):
            line = lines[i].strip()
            
            # 查找时间轴行（包含 -->）
            if '-->' in line:
                # 提取时间戳
                time_parts = line.split('-->')
                start_time_str = time_parts[0].strip()
                end_time_str = time_parts[1].strip()
                
                # 转换为秒数
                start_seconds = self._vtt_time_to_seconds(start_time_str)
                end_seconds = self._vtt_time_to_seconds(end_time_str)
                
                # 提取文本（下一行）
                i += 1
                text_lines = []
                while i < len(lines) and lines[i].strip():
                    text = lines[i].strip()
                    if text:
                        text_lines.append(text)
                    i += 1
                
                if text_lines:
                    entries.append({
                        'start_time': start_time_str,
                        'end_time': end_time_str,
                        'start_seconds': start_seconds,
                        'end_seconds': end_seconds,
                        'text': ' '.join(text_lines)
                    })
            
            i += 1
        
        return entries
    
    def _vtt_time_to_seconds(self, time_str: str) -> float:
        """
        将VTT时间格式转换为秒数
        
        Args:
            time_str: VTT时间字符串 (HH:MM:SS.mmm 或 MM:SS.mmm)
            
        Returns:
            秒数
        """
        # 去除可能的位置信息（如 "align:start position:0%"）
        time_str = time_str.split()[0]
        
        parts = time_str.split(':')
        if len(parts) == 3:
            # HH:MM:SS.mmm
            hours, minutes, seconds = parts
            return int(hours) * 3600 + int(minutes) * 60 + float(seconds)
        elif len(parts) == 2:
            # MM:SS.mmm
            minutes, seconds = parts
            return int(minutes) * 60 + float(seconds)
        else:
            return float(time_str)
    
    def _parse_time(self, time_str: str) -> float:
        """
        解析时间字符串为秒数（兼容多种格式）
        
        Args:
            time_str: 时间字符串 (HH:MM:SS.mmm 或 HH:MM:SS)
            
        Returns:
            秒数
        """
        return self._vtt_time_to_seconds(time_str)
    
    def _extract_segments(
        self,
        video_file: str,
        key_segments: List[Dict[str, Any]],
        temp_dir: str
    ) -> List[str]:
        """
        使用FFmpeg提取关键片段（无损）
        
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
            
            # FFmpeg命令：提取片段（无损）
            cmd = [
                'ffmpeg',
                '-i', video_file,
                '-ss', start_time,  # 开始时间
                '-to', end_time,    # 结束时间
                '-c', 'copy',       # 复制流（无损，快速）
                '-avoid_negative_ts', 'make_zero',  # 避免时间戳问题
                '-y',               # 覆盖输出文件
                segment_file
            ]
            
            try:
                subprocess.run(cmd, check=True, capture_output=True)
                segment_files.append(segment_file)
                print(f"   片段{i}: {segment['topic']} ({duration}秒) ✅")
            except subprocess.CalledProcessError as e:
                logger.error(f"提取片段{i}失败: {e.stderr.decode() if e.stderr else str(e)}")
                raise
        
        return segment_files
    
    def _concatenate_segments(
        self,
        segment_files: List[str],
        temp_dir: str
    ) -> str:
        """
        使用FFmpeg拼接视频片段（无损）
        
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
        
        # FFmpeg命令：拼接视频（无损）
        cmd = [
            'ffmpeg',
            '-f', 'concat',
            '-safe', '0',
            '-i', file_list_path,
            '-c', 'copy',       # 复制流（无损）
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
            
            # 获取视频尺寸
            result = subprocess.run(
                ['ffprobe', '-v', 'error', '-select_streams', 'v:0',
                 '-show_entries', 'stream=width,height',
                 '-of', 'csv=p=0', concatenated_file],
                capture_output=True,
                text=True
            )
            w, h = map(int, result.stdout.strip().split(','))
            print(f"   视频尺寸: {w}x{h} (保持原尺寸)")
            
            return concatenated_file
        except subprocess.CalledProcessError as e:
            logger.error(f"拼接视频失败: {e.stderr.decode()}")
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
    
    def _add_subtitles(
        self,
        input_file: str,
        subtitle_file: str,
        output_file: str
    ) -> str:
        """
        使用FFmpeg嵌入字幕（硬字幕）
        
        Args:
            input_file: 输入视频文件
            subtitle_file: 字幕文件（SRT）
            output_file: 输出视频文件
            
        Returns:
            输出文件路径
        """
        # FFmpeg命令：嵌入字幕（需要重新编码）
        cmd = [
            'ffmpeg',
            '-i', input_file,
            '-vf', f"subtitles={subtitle_file}:force_style='FontSize=24,PrimaryColour=&HFFFFFF,OutlineColour=&H000000,Outline=2,Bold=1'",
            '-c:v', 'libx264',
            '-preset', 'medium',
            '-crf', '23',      # 高质量
            '-c:a', 'copy',    # 音频无损
            '-y',
            output_file
        ]
        
        try:
            subprocess.run(cmd, check=True, capture_output=True)
            
            # 获取输出文件大小
            file_size = os.path.getsize(output_file) / (1024 * 1024)  # MB
            print(f"   文件大小: {file_size:.2f} MB")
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

