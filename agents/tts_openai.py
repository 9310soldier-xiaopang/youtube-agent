"""
OpenAI TTS Agent - 高质量AI配音

🎯 优势：
- 效果最好，接近真人
- 有情感、有抑扬顿挫
- 6种声音可选
- 成本可控：$15/1M字符

📊 声音选项：
- alloy: 中性
- echo: 男声（沉稳）
- fable: 男声（活泼）
- onyx: 男声（深沉）
- nova: 女声（自然、有活力）⭐ 推荐
- shimmer: 女声（温柔）
"""

import os
import asyncio
import logging
from typing import Dict, Any
from openai import OpenAI

logger = logging.getLogger(__name__)


class OpenAITTSAgent:
    """OpenAI TTS Agent - 高质量配音"""
    
    def __init__(
        self,
        voice: str = "nova",
        model: str = "tts-1-hd",
        speed: float = 1.0
    ):
        """
        初始化OpenAI TTS Agent
        
        Args:
            voice: 声音选项
                - nova: 女声（自然、有活力）⭐ 推荐
                - shimmer: 女声（温柔）
                - alloy: 中性
                - echo: 男声（沉稳）
                - fable: 男声（活泼）
                - onyx: 男声（深沉）
            model: 模型选项
                - tts-1-hd: 高清模型（推荐）
                - tts-1: 标准模型（更快）
            speed: 语速（0.25-4.0，默认1.0）
        """
        self.voice = voice
        self.model = model
        self.speed = speed
        self.client = OpenAI()  # 自动读取OPENAI_API_KEY
        logger.info(f"[OpenAI TTS] 初始化成功，声音: {voice}, 模型: {model}")
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行TTS配音
        
        Args:
            state: 当前状态
            
        Returns:
            更新后的状态
        """
        logger.info("[OpenAI TTS] 开始生成AI配音...")
        
        selected_videos = state.get("selected_videos", [])
        
        if not selected_videos:
            logger.warning("[OpenAI TTS] 没有选中的视频")
            state["logs"].append("[OpenAI TTS] 没有选中的视频，跳过配音")
            return state
        
        print(f"\n[OpenAI TTS] 准备生成 {len(selected_videos)} 个视频的配音...")
        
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
                error_msg = f"[OpenAI TTS] 缺少narration_script: {video_id}"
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
                logger.info(f"[OpenAI TTS] 配音成功: {video_id}")
                print(f"✅ 配音成功: {audio_file}")
                
            except Exception as e:
                failed_count += 1
                error_msg = f"[OpenAI TTS] 配音失败 ({video_id}): {str(e)}"
                logger.error(error_msg)
                print(f"❌ {error_msg}")
                
                if "error_messages" not in state:
                    state["error_messages"] = []
                state["error_messages"].append(error_msg)
        
        summary_text = f"[OpenAI TTS] 完成: 成功{success_count}个, 失败{failed_count}个"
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
        print("\n🎤 OpenAI TTS配音步骤:")
        
        # 1. 拼接完整文本
        print("1️⃣  拼接解说词文本...")
        full_text = self._build_full_text(narration_script)
        
        # 2. 调用OpenAI TTS
        print("2️⃣  调用OpenAI TTS生成高质量语音...")
        print(f"   模型: {self.model}")
        print(f"   声音: {self.voice}")
        print(f"   语速: {self.speed}x")
        
        output_file = os.path.join(video_dir, f"{video_id}_narration_openai.mp3")
        
        # 调用OpenAI API
        response = self.client.audio.speech.create(
            model=self.model,
            voice=self.voice,
            input=full_text,
            speed=self.speed
        )
        
        # 保存音频
        response.stream_to_file(output_file)
        
        # 3. 检查生成结果
        if os.path.exists(output_file):
            file_size = os.path.getsize(output_file) / 1024  # KB
            print(f"3️⃣  配音完成！")
            print(f"   文件大小: {file_size:.2f} KB")
            print(f"   ✅ 高质量、有情感、有抑扬顿挫")
            print(f"   已保存: {output_file}")
        else:
            raise Exception("音频文件生成失败")
        
        return output_file
    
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
        full_text = " ... ".join(parts)
        
        print(f"   解说词总字数: {len(full_text)} 字")
        print(f"   包含: 开场白 + {len(narration_script.get('main_content', []))}段主体 + 结束语")
        
        return full_text


def openai_tts_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    OpenAI TTS Agent入口函数（LangGraph节点）
    
    Args:
        state: 当前状态
        
    Returns:
        更新后的状态
    """
    # 创建Agent并执行
    agent = OpenAITTSAgent()
    
    # 运行异步任务
    result = asyncio.run(agent.execute(state))
    
    return result

