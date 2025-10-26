"""
TTS Agent - AI配音Agent

🎯 核心功能：
1. 读取Summary的解说词（narration_script）
2. 使用Edge-TTS（微软Azure）生成中文配音
3. 输出音频文件（.mp3）

📊 输入：
- summary.narration_script: 解说词文本（开场+主体+结束语）

📦 输出：
- narration_audio_file: 配音音频文件（.mp3）

🔧 技术方案：
- Edge-TTS（微软Azure TTS）
- 免费、高质量、中文效果好
- 声音：zh-CN-XiaoxiaoNeural（女声，自然）
"""

import os
import asyncio
import logging
from typing import Dict, Any
from gtts import gTTS

logger = logging.getLogger(__name__)


class TTSAgent:
    """TTS Agent - AI配音（使用Google TTS）"""
    
    def __init__(self, lang: str = "zh-CN", slow: bool = False):
        """
        初始化TTS Agent
        
        Args:
            lang: 语言代码（zh-CN: 简体中文，zh-TW: 繁体中文）
            slow: 是否慢速朗读
        """
        self.lang = lang
        self.slow = slow
        logger.info(f"[TTS Agent] 初始化成功，使用gTTS，语言: {lang}")
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行TTS配音
        
        Args:
            state: 当前状态
            
        Returns:
            更新后的状态
        """
        logger.info("[TTS Agent] 开始生成AI配音...")
        
        selected_videos = state.get("selected_videos", [])
        
        if not selected_videos:
            logger.warning("[TTS Agent] 没有选中的视频")
            state["logs"].append("[TTS Agent] 没有选中的视频，跳过配音")
            return state
        
        print(f"\n[TTS Agent] 准备生成 {len(selected_videos)} 个视频的配音...")
        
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
                error_msg = f"[TTS Agent] 缺少narration_script: {video_id}"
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
                logger.info(f"[TTS Agent] 配音成功: {video_id}")
                print(f"✅ 配音成功: {audio_file}")
                
            except Exception as e:
                failed_count += 1
                error_msg = f"[TTS Agent] 配音失败 ({video_id}): {str(e)}"
                logger.error(error_msg)
                print(f"❌ {error_msg}")
                
                if "error_messages" not in state:
                    state["error_messages"] = []
                state["error_messages"].append(error_msg)
        
        summary_text = f"[TTS Agent] 完成: 成功{success_count}个, 失败{failed_count}个"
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
        print("\n🎤 配音步骤:")
        
        # 1. 拼接完整文本
        print("1️⃣  拼接解说词文本...")
        full_text = self._build_full_text(narration_script)
        
        # 2. 生成音频
        print("2️⃣  调用gTTS生成语音...")
        output_file = os.path.join(video_dir, f"{video_id}_narration.mp3")
        
        # 使用gTTS生成
        tts = gTTS(text=full_text, lang=self.lang, slow=self.slow)
        tts.save(output_file)
        
        # 3. 检查生成结果
        if os.path.exists(output_file):
            file_size = os.path.getsize(output_file) / 1024  # KB
            print(f"3️⃣  配音完成！")
            print(f"   文件大小: {file_size:.2f} KB")
            print(f"   已保存: {output_file}")
        else:
            raise Exception("音频文件生成失败")
        
        return output_file
    
    def _build_full_text(self, narration_script: Dict[str, Any]) -> str:
        """
        拼接完整的解说词文本
        
        Args:
            narration_script: 解说词脚本
                {
                    "opening": "开场白",
                    "main_content": [
                        {"narration": "主体内容1"},
                        {"narration": "主体内容2"}
                    ],
                    "closing": "结束语"
                }
            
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
        
        # 拼接（每部分之间加短暂停顿）
        full_text = " ... ".join(parts)
        
        print(f"   解说词总字数: {len(full_text)} 字")
        print(f"   包含: 开场白 + {len(narration_script.get('main_content', []))}段主体 + 结束语")
        
        return full_text


def tts_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    TTS Agent入口函数（LangGraph节点）
    
    Args:
        state: 当前状态
        
    Returns:
        更新后的状态
    """
    # 创建Agent并执行
    agent = TTSAgent()
    
    # 运行异步任务
    result = asyncio.run(agent.execute(state))
    
    return result

