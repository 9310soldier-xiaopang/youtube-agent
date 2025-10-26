"""
Final Merge Agent - 视频音频合成Agent

🎯 核心功能：
1. 读取剪辑好的视频（有字幕，有原音轨）
2. 读取AI配音音频（.mp3）
3. 去掉原视频的音轨
4. 添加AI配音音轨
5. 输出最终视频

📊 输入：
- edited_video_file: 剪辑后的视频（带字幕）
- narration_audio_file: AI配音音频

📦 输出：
- final_video_file: 最终视频（画面+字幕+AI配音）

🔧 技术方案：
- FFmpeg音视频合成
- 视频流复制（无损）
- 音频编码为AAC
"""

import os
import subprocess
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)


class FinalMergeAgent:
    """Final Merge Agent - 视频音频合成"""
    
    def __init__(self):
        """初始化Final Merge Agent"""
        logger.info("[Final Merge Agent] 初始化成功")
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
            logger.info("[Final Merge Agent] FFmpeg已安装")
        except (subprocess.CalledProcessError, FileNotFoundError):
            logger.warning("[Final Merge Agent] FFmpeg未安装，部分功能可能受限")
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行视频音频合成
        
        Args:
            state: 当前状态
            
        Returns:
            更新后的状态
        """
        logger.info("[Final Merge Agent] 开始合成最终视频...")
        
        selected_videos = state.get("selected_videos", [])
        
        if not selected_videos:
            logger.warning("[Final Merge Agent] 没有选中的视频")
            state["logs"].append("[Final Merge Agent] 没有选中的视频，跳过合成")
            return state
        
        print(f"\n[Final Merge Agent] 准备合成 {len(selected_videos)} 个视频...")
        
        success_count = 0
        failed_count = 0
        
        for i, video in enumerate(selected_videos, 1):
            video_id = video["video_id"]
            title = video["title"]
            edited_video = video.get("edited_video_file")
            tts_audio = video.get("tts_audio_file")  # 🔥 改为tts_audio_file
            
            print(f"\n{'='*80}")
            print(f"[{i}/{len(selected_videos)}] 合成视频: {title[:60]}")
            print(f"视频ID: {video_id}")
            print(f"{'='*80}")
            
            # 检查必要数据
            if not edited_video or not os.path.exists(edited_video):
                failed_count += 1
                error_msg = f"[Final Merge Agent] 剪辑视频不存在: {edited_video}"
                logger.error(error_msg)
                print(f"❌ {error_msg}")
                continue
            
            if not tts_audio or not os.path.exists(tts_audio):
                failed_count += 1
                error_msg = f"[Final Merge Agent] TTS音频不存在: {tts_audio}"
                logger.error(error_msg)
                print(f"❌ {error_msg}")
                continue
            
            try:
                # 合成最终视频（字幕已嵌入edited_video）
                # 去掉原视频音频，替换为TTS音频
                final_video = await self._merge_video_audio(
                    video_file=edited_video,
                    audio_file=tts_audio,
                    video_id=video_id
                )
                
                # 更新state
                video["final_video_file"] = final_video
                
                success_count += 1
                logger.info(f"[Final Merge Agent] 合成成功: {video_id}")
                print(f"✅ 合成成功（含同步字幕）: {final_video}")
                
            except Exception as e:
                failed_count += 1
                error_msg = f"[Final Merge Agent] 合成失败 ({video_id}): {str(e)}"
                logger.error(error_msg)
                print(f"❌ {error_msg}")
                
                if "error_messages" not in state:
                    state["error_messages"] = []
                state["error_messages"].append(error_msg)
        
        summary_text = f"[Final Merge Agent] 完成: 成功{success_count}个, 失败{failed_count}个"
        state["logs"].append(summary_text)
        logger.info(summary_text)
        print(f"\n✅ {summary_text}")
        
        return state
    
    async def _merge_video_audio(
        self,
        video_file: str,
        audio_file: str,
        video_id: str
    ) -> str:
        """
        合成视频和音频
        
        Args:
            video_file: 视频文件（有字幕，有原音轨）
            audio_file: 音频文件（AI配音）
            video_id: 视频ID
            
        Returns:
            最终视频文件路径
        """
        print("\n🎬 合成步骤:")
        
        # 输出文件
        video_dir = os.path.dirname(video_file)
        output_file = os.path.join(video_dir, f"{video_id}_final.mp4")
        
        # 1. 合成视频和音频（去掉原音轨，添加AI配音）
        print("1️⃣  去掉原音轨，添加AI配音...")
        
        # FFmpeg命令：
        # -i video: 输入视频（有原音轨）
        # -i audio: 输入音频（AI配音）
        # -c:v copy: 视频流复制（无损）
        # -c:a aac: 音频编码为AAC
        # -map 0:v:0: 使用第一个输入的视频流
        # -map 1:a:0: 使用第二个输入的音频流（AI配音）
        # -shortest: 以最短的流为准（如果音频更短，视频会截断；如果音频更长，会截断）
        cmd = [
            'ffmpeg',
            '-i', video_file,      # 输入视频
            '-i', audio_file,      # 输入音频
            '-c:v', 'copy',        # 视频无损复制
            '-c:a', 'aac',         # 音频编码AAC
            '-b:a', '192k',        # 音频码率
            '-map', '0:v:0',       # 映射视频流
            '-map', '1:a:0',       # 映射音频流（AI配音）
            '-shortest',           # 以最短流为准
            '-y',                  # 覆盖输出文件
            output_file
        ]
        
        try:
            subprocess.run(cmd, check=True, capture_output=True)
            
            # 2. 获取输出文件信息
            print("2️⃣  合成完成！")
            
            # 文件大小
            file_size = os.path.getsize(output_file) / (1024 * 1024)  # MB
            print(f"   文件大小: {file_size:.2f} MB")
            
            # 视频时长
            result = subprocess.run(
                ['ffprobe', '-v', 'error', '-show_entries', 
                 'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1',
                 output_file],
                capture_output=True,
                text=True
            )
            duration = float(result.stdout.strip())
            print(f"   视频时长: {duration:.1f}秒 ({duration/60:.1f}分钟)")
            
            # 视频尺寸
            result = subprocess.run(
                ['ffprobe', '-v', 'error', '-select_streams', 'v:0',
                 '-show_entries', 'stream=width,height',
                 '-of', 'csv=p=0', output_file],
                capture_output=True,
                text=True
            )
            w, h = map(int, result.stdout.strip().split(','))
            print(f"   视频尺寸: {w}x{h}")
            print(f"   ✅ 已保存: {output_file}")
            
            return output_file
            
        except subprocess.CalledProcessError as e:
            logger.error(f"合成视频失败: {e.stderr.decode() if e.stderr else str(e)}")
            raise


def final_merge_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Final Merge Agent入口函数（LangGraph节点）
    
    Args:
        state: 当前状态
        
    Returns:
        更新后的状态
    """
    import asyncio
    
    # 创建Agent并执行
    agent = FinalMergeAgent()
    
    # 运行异步任务
    result = asyncio.run(agent.execute(state))
    
    return result

