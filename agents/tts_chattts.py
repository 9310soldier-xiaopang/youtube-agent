"""
ChatTTS Agent - 开源免费的高质量中文TTS

🎯 优势：
- 完全免费，无需API Key
- 中文效果极佳
- 专为对话设计，自然流畅
- 有情感、有抑扬顿挫

📦 安装：
pip install ChatTTS torch torchaudio

🔧 特点：
- 支持流式生成
- 可控制语速、音调
- 支持多种情感
"""

import os
import asyncio
import logging
from typing import Dict, Any
import torch
import ChatTTS

logger = logging.getLogger(__name__)


class ChatTTSAgent:
    """ChatTTS Agent - 开源免费的高质量中文配音"""
    
    def __init__(self):
        """初始化ChatTTS Agent"""
        self.chat = None
        logger.info("[ChatTTS] 初始化Agent...")
    
    def _load_model(self):
        """加载ChatTTS模型（延迟加载）"""
        if self.chat is None:
            print("🔄 首次使用，正在加载ChatTTS模型...")
            print("   （首次加载需要下载模型，约需1-2分钟）")
            
            self.chat = ChatTTS.Chat()
            self.chat.load(compile=False)  # 加载模型
            
            print("✅ ChatTTS模型加载完成！")
            logger.info("[ChatTTS] 模型加载成功")
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行TTS配音
        
        Args:
            state: 当前状态
            
        Returns:
            更新后的状态
        """
        logger.info("[ChatTTS] 开始生成AI配音...")
        
        selected_videos = state.get("selected_videos", [])
        
        if not selected_videos:
            logger.warning("[ChatTTS] 没有选中的视频")
            state["logs"].append("[ChatTTS] 没有选中的视频，跳过配音")
            return state
        
        print(f"\n[ChatTTS] 准备生成 {len(selected_videos)} 个视频的配音...")
        
        # 延迟加载模型
        self._load_model()
        
        success_count = 0
        failed_count = 0
        
        for i, video in enumerate(selected_videos, 1):
            video_id = video["video_id"]
            title = video["title"]
            summary = video.get("summary")
            
            print(f"\n{'='*80}")
            print(f"[{i}/{len(selected_videos)}] 生成配音: {title[:60]}")
            print(f"视频ID: {video_id}")
            print(f"{'='*80}")
            
            # 检查必要数据
            if not summary or "narration_script" not in summary:
                failed_count += 1
                error_msg = f"[ChatTTS] 缺少narration_script: {video_id}"
                logger.error(error_msg)
                print(f"❌ {error_msg}")
                continue
            
            try:
                # 生成配音
                audio_file = await self._generate_audio(
                    narration_script=summary["narration_script"],
                    video_id=video_id,
                    video_dir=os.path.dirname(video.get("video_file", "."))
                )
                
                # 更新state
                video["narration_audio_file"] = audio_file
                
                success_count += 1
                logger.info(f"[ChatTTS] 配音成功: {video_id}")
                print(f"✅ 配音成功: {audio_file}")
                
            except Exception as e:
                failed_count += 1
                error_msg = f"[ChatTTS] 配音失败 ({video_id}): {str(e)}"
                logger.error(error_msg)
                print(f"❌ {error_msg}")
                
                if "error_messages" not in state:
                    state["error_messages"] = []
                state["error_messages"].append(error_msg)
        
        summary_text = f"[ChatTTS] 完成: 成功{success_count}个, 失败{failed_count}个"
        state["logs"].append(summary_text)
        logger.info(summary_text)
        print(f"\n✅ {summary_text}")
        
        return state
    
    async def _generate_audio(
        self,
        narration_script: Dict[str, Any],
        video_id: str,
        video_dir: str
    ) -> str:
        """
        生成配音音频
        
        Args:
            narration_script: 解说词脚本
            video_id: 视频ID
            video_dir: 视频目录
            
        Returns:
            音频文件路径
        """
        print("\n🎤 ChatTTS配音步骤:")
        
        # 1. 拼接完整文本
        print("1️⃣  拼接解说词文本...")
        full_text = self._build_full_text(narration_script)
        
        # 2. 生成语音（分段处理，避免文本过长）
        print("2️⃣  调用ChatTTS生成自然语音...")
        print(f"   文本长度: {len(full_text)} 字")
        
        # 如果文本太长，分段处理（每段最多200字）
        max_length = 200
        text_segments = []
        
        if len(full_text) > max_length:
            print(f"   文本较长，分段处理...")
            # 按句号分割
            sentences = full_text.split('。')
            current_segment = ""
            
            for sentence in sentences:
                if len(current_segment) + len(sentence) <= max_length:
                    current_segment += sentence + '。'
                else:
                    if current_segment:
                        text_segments.append(current_segment.strip('。'))
                    current_segment = sentence + '。'
            
            if current_segment:
                text_segments.append(current_segment.strip('。'))
            
            print(f"   分为{len(text_segments)}段处理")
        else:
            text_segments = [full_text]
        
        # 逐段生成音频
        all_wavs = []
        for i, segment in enumerate(text_segments, 1):
            if len(text_segments) > 1:
                print(f"   生成第{i}/{len(text_segments)}段...")
            
            wavs = self.chat.infer([segment])
            all_wavs.extend(wavs)
        
        # 3. 保存音频
        print("3️⃣  保存音频文件...")
        output_file = os.path.join(video_dir, f"{video_id}_narration_chattts.wav")
        
        # ChatTTS返回的是numpy数组，需要转换为WAV
        import torchaudio
        audio_data = torch.from_numpy(wavs[0]).unsqueeze(0)
        torchaudio.save(output_file, audio_data, 24000)  # 24kHz采样率
        
        # 转换为MP3（更小）
        mp3_file = output_file.replace('.wav', '.mp3')
        self._convert_to_mp3(output_file, mp3_file)
        
        # 删除WAV文件
        if os.path.exists(mp3_file):
            os.remove(output_file)
            output_file = mp3_file
        
        # 4. 检查生成结果
        if os.path.exists(output_file):
            file_size = os.path.getsize(output_file) / 1024  # KB
            print(f"4️⃣  配音完成！")
            print(f"   文件大小: {file_size:.2f} KB")
            print(f"   ✅ 自然流畅、有情感、有停顿")
            print(f"   已保存: {output_file}")
        else:
            raise Exception("音频文件生成失败")
        
        return output_file
    
    def _convert_to_mp3(self, wav_file: str, mp3_file: str):
        """将WAV转换为MP3（使用ffmpeg）"""
        try:
            import subprocess
            cmd = [
                'ffmpeg',
                '-i', wav_file,
                '-codec:a', 'libmp3lame',
                '-qscale:a', '2',  # 高质量
                '-y',  # 覆盖输出文件
                mp3_file
            ]
            subprocess.run(cmd, check=True, capture_output=True)
        except Exception as e:
            logger.warning(f"转换MP3失败，保留WAV格式: {e}")
    
    def _build_full_text(self, narration_script: Dict[str, Any]) -> str:
        """
        拼接完整的解说词文本
        
        Args:
            narration_script: 解说词脚本
            
        Returns:
            完整文本
        """
        parts = []
        
        # 开场白
        if "opening" in narration_script:
            parts.append(narration_script["opening"])
        
        # 主体内容
        if "main_content" in narration_script:
            for item in narration_script["main_content"]:
                if "narration" in item:
                    parts.append(item["narration"])
        
        # 结束语
        if "closing" in narration_script:
            parts.append(narration_script["closing"])
        
        # 拼接（自然停顿）
        full_text = "。".join(parts)  # 用句号连接，ChatTTS会自动处理停顿
        
        # 🔧 关键修复：替换中文标点符号为英文（ChatTTS不支持中文标点）
        full_text = full_text.replace('：', ':')
        full_text = full_text.replace('；', ';')
        full_text = full_text.replace('！', '!')
        full_text = full_text.replace('？', '?')
        full_text = full_text.replace('，', ',')
        full_text = full_text.replace('"', '"')
        full_text = full_text.replace('"', '"')
        full_text = full_text.replace(''', "'")
        full_text = full_text.replace(''', "'")
        full_text = full_text.replace('（', '(')
        full_text = full_text.replace('）', ')')
        
        print(f"   解说词总字数: {len(full_text)} 字")
        print(f"   包含: 开场白 + {len(narration_script.get('main_content', []))}段主体 + 结束语")
        print(f"   已处理中文标点符号")
        
        return full_text


def chattts_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    ChatTTS Agent入口函数（LangGraph节点）
    
    Args:
        state: 当前状态
        
    Returns:
        更新后的状态
    """
    # 创建Agent并执行
    agent = ChatTTSAgent()
    
    # 运行异步任务
    result = asyncio.run(agent.execute(state))
    
    return result

