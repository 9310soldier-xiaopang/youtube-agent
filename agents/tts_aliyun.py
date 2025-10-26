"""
阿里云通义TTS Agent

🎯 优势：
- 中文效果极佳
- 支持方言（北京话、上海话、四川话等）
- 低延迟

📝 注册指引：
1. 访问阿里云官网：https://www.aliyun.com/
2. 注册/登录账号
3. 开通DashScope服务：https://dashscope.aliyuncs.com/
4. 获取API Key：https://dashscope.console.aliyun.com/apiKey
   - 点击"创建新的API-KEY"
   - 复制API Key

💰 价格：
- 新用户免费额度：500万tokens
- 按量付费：根据使用量

🔧 使用方法：
需要在config/config.yaml中配置：
aliyun_tts:
  api_key: "你的DashScope API Key"
"""

import os
import asyncio
import logging
from typing import Dict, Any
import yaml
import dashscope
from dashscope.audio.tts import SpeechSynthesizer

logger = logging.getLogger(__name__)


class AliyunTTSAgent:
    """阿里云通义TTS Agent"""
    
    def __init__(self, api_key: str = None):
        """
        初始化阿里云TTS Agent
        
        Args:
            api_key: 阿里云DashScope API Key
        """
        # 从配置文件读取
        if api_key is None:
            config_path = "config/config.yaml"
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f)
                    api_key = config.get('aliyun_tts', {}).get('api_key')
        
        if not api_key:
            raise ValueError(
                "未配置阿里云API密钥！\n"
                "请在 config/config.yaml 中添加：\n"
                "aliyun_tts:\n"
                "  api_key: \"你的DashScope API Key\"\n"
                "\n或注册获取：https://dashscope.console.aliyun.com/apiKey"
            )
        
        self.api_key = api_key
        dashscope.api_key = api_key
        logger.info("[阿里云TTS] 初始化成功")
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行TTS配音
        
        Args:
            state: 当前状态
            
        Returns:
            更新后的状态
        """
        logger.info("[阿里云TTS] 开始生成AI配音...")
        
        selected_videos = state.get("selected_videos", [])
        
        if not selected_videos:
            logger.warning("[阿里云TTS] 没有选中的视频")
            state["logs"].append("[阿里云TTS] 没有选中的视频，跳过配音")
            return state
        
        print(f"\n[阿里云TTS] 准备生成 {len(selected_videos)} 个视频的配音...")
        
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
                error_msg = f"[阿里云TTS] 缺少narration_script: {video_id}"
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
                logger.info(f"[阿里云TTS] 配音成功: {video_id}")
                print(f"✅ 配音成功: {audio_file}")
                
            except Exception as e:
                failed_count += 1
                error_msg = f"[阿里云TTS] 配音失败 ({video_id}): {str(e)}"
                logger.error(error_msg)
                print(f"❌ {error_msg}")
                
                if "error_messages" not in state:
                    state["error_messages"] = []
                state["error_messages"].append(error_msg)
        
        summary_text = f"[阿里云TTS] 完成: 成功{success_count}个, 失败{failed_count}个"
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
        print("\n🎤 阿里云TTS配音步骤:")
        
        # 1. 拼接完整文本
        print("1️⃣  拼接解说词文本...")
        full_text = self._build_full_text(narration_script)
        
        # 2. 调用阿里云TTS API
        print("2️⃣  调用阿里云DashScope TTS API...")
        print(f"   模型: cosyvoice-v1")
        print(f"   音色: 中文女声（自然）")
        
        output_file = os.path.join(video_dir, f"{video_id}_narration_aliyun.mp3")
        
        try:
            # 调用SpeechSynthesizer
            result = SpeechSynthesizer.call(
                model='cosyvoice-v1',
                text=full_text,
                sample_rate=22050,
                format='mp3',
            )
            
            # 3. 保存音频
            print("3️⃣  保存音频文件...")
            
            if result.get_audio_data() is not None:
                with open(output_file, 'wb') as f:
                    f.write(result.get_audio_data())
                
                # 4. 检查生成结果
                if os.path.exists(output_file):
                    file_size = os.path.getsize(output_file) / 1024  # KB
                    print(f"4️⃣  配音完成！")
                    print(f"   文件大小: {file_size:.2f} KB")
                    print(f"   ✅ 中文效果极佳")
                    print(f"   已保存: {output_file}")
                else:
                    raise Exception("音频文件保存失败")
            else:
                raise Exception(f"API调用失败: {result.get_response()}")
            
            return output_file
            
        except Exception as err:
            logger.error(f"阿里云API调用失败: {err}")
            raise Exception(f"阿里云API错误: {err}")
    
    def _build_full_text(self, narration_script: Dict[str, Any]) -> str:
        """拼接完整的解说词文本"""
        parts = []
        
        if "opening" in narration_script:
            parts.append(narration_script["opening"])
        
        if "main_content" in narration_script:
            for item in narration_script["main_content"]:
                if "narration" in item:
                    parts.append(item["narration"])
        
        if "closing" in narration_script:
            parts.append(narration_script["closing"])
        
        full_text = "。".join(parts)
        
        print(f"   解说词总字数: {len(full_text)} 字")
        print(f"   包含: 开场白 + {len(narration_script.get('main_content', []))}段主体 + 结束语")
        
        return full_text


def aliyun_tts_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """阿里云TTS Agent入口函数"""
    agent = AliyunTTSAgent()
    result = asyncio.run(agent.execute(state))
    return result

