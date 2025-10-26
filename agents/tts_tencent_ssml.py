import os
import logging
from typing import Dict, Any, List
from tencentcloud.common import credential
from tencentcloud.common.profile.client_profile import ClientProfile
from tencentcloud.common.profile.http_profile import HttpProfile
from tencentcloud.common.exception.tencent_cloud_sdk_exception import TencentCloudSDKException
from tencentcloud.tts.v20190823 import tts_client, models
import base64
import yaml
import json
import subprocess
import shutil

logger = logging.getLogger(__name__)

class TencentTTSAgent:
    """腾讯云TTS Agent - AI配音（SSML增强版：智能停顿）"""
    
    def __init__(self):
        self.secret_id = None
        self.secret_key = None
        self._load_config()
        logger.info("[腾讯云TTS] 初始化成功（SSML智能停顿模式）")

    def _load_config(self):
        """从config.yaml加载API密钥"""
        config_path = os.path.join(os.path.dirname(__file__), '../config/config.yaml')
        if not os.path.exists(config_path):
            raise FileNotFoundError(f"配置文件未找到: {config_path}")
        
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        tencent_config = config.get('tencent_tts', {})
        self.secret_id = tencent_config.get('secret_id')
        self.secret_key = tencent_config.get('secret_key')

        if not self.secret_id or not self.secret_key:
            raise ValueError("腾讯云TTS的SecretId或SecretKey未在config.yaml中配置。")

    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        logger.info("[腾讯云TTS] 开始生成AI配音（SSML智能停顿）...")
        selected_videos = state.get("selected_videos", [])
        if not selected_videos:
            logger.warning("[腾讯云TTS] 没有待处理的视频")
            state["logs"].append("[腾讯云TTS] 没有待处理的视频，跳过配音生成")
            return state

        print(f"\n[腾讯云TTS] 准备生成 {len(selected_videos)} 个视频的配音（SSML智能停顿）...")
        success_count = 0
        failed_count = 0

        for i, video in enumerate(selected_videos, 1):
            video_id = video["video_id"]
            title = video["title"]
            summary_output = video.get("summary_output")
            
            print(f"\n{'='*80}")
            print(f"[{i}/{len(selected_videos)}] 生成配音: {title[:60]}")
            print(f"视频ID: {video_id}")
            print(f"{'='*80}")

            if not summary_output or "narration_script" not in summary_output or "subtitles" not in summary_output:
                logger.error(f"[腾讯云TTS] 错误: 缺少必要数据，跳过: {video_id}")
                state["logs"].append(f"[腾讯云TTS] 错误: 缺少必要数据，跳过: {video_id}")
                failed_count += 1
                continue

            try:
                video_dir = os.path.dirname(video.get("edited_video_file", f"downloads/AI_Agent/{video_id}"))
                os.makedirs(video_dir, exist_ok=True)

                narration_audio_file = await self._generate_audio_with_ssml(
                    narration_script=summary_output["narration_script"],
                    subtitles=summary_output["subtitles"],
                    video_id=video_id,
                    video_dir=video_dir
                )
                video["narration_audio_file"] = narration_audio_file
                video["synced_subtitles"] = summary_output["subtitles"]
                success_count += 1
                logger.info(f"[腾讯云TTS] 配音生成成功: {video_id}")
                print(f"✅ 配音生成成功（SSML智能停顿）")

            except Exception as e:
                failed_count += 1
                error_msg = f"[腾讯云TTS] 配音失败 ({video_id}): {str(e)}"
                logger.error(error_msg)
                state["logs"].append(error_msg)
                if "error_messages" not in state:
                    state["error_messages"] = []
                state["error_messages"].append(error_msg)
                print(f"❌ {error_msg}")

        summary_text = f"[腾讯云TTS] 完成: 成功{success_count}个, 失败{failed_count}个"
        state["logs"].append(summary_text)
        logger.info(summary_text)
        print(f"\n✅ {summary_text}")
        return state

    def _build_ssml_text(
        self,
        narration_text: str,
        related_subtitles: List[Dict[str, Any]]
    ) -> str:
        """
        构建SSML文本，根据标点符号智能插入停顿标记
        
        Args:
            narration_text: 原始解说词文本
            related_subtitles: 相关的字幕列表（含时间戳）
            
        Returns:
            带SSML标记的文本（<speak>包裹）
        """
        # 🔧 如果没有匹配到字幕，返回基础SSML
        if not related_subtitles:
            return f"<speak>{narration_text}</speak>"
        
        # 🔥 根据标点符号决定停顿时长
        def get_pause_duration(text: str) -> int:
            """根据句子结尾的标点符号决定停顿时长（毫秒）"""
            text = text.strip()
            if not text:
                return 200
            
            last_char = text[-1]
            
            # 句号、感叹号、问号 → 长停顿
            if last_char in ['。', '！', '？', '.', '!', '?']:
                return 800  # 句号停顿更明显
            # 逗号、分号、冒号 → 中等停顿
            elif last_char in ['，', '、', '；', '：', ',', ';', ':']:
                return 300
            # 其他 → 短停顿
            else:
                return 200
        
        # 构建SSML文本（用<speak>包裹）
        ssml_parts = ['<speak>']
        
        for i, subtitle in enumerate(related_subtitles):
            text = subtitle['text']
            
            # 添加文本
            ssml_parts.append(text)
            
            # 🔥 在句子之间插入智能停顿（基于标点符号）
            if i < len(related_subtitles) - 1:
                pause_ms = get_pause_duration(text)
                ssml_parts.append(f'<break time="{pause_ms}ms"/>')
        
        ssml_parts.append('</speak>')
        
        return "".join(ssml_parts)

    async def _generate_audio_with_ssml(
        self,
        narration_script: Dict[str, Any],
        subtitles: List[Dict[str, Any]],
        video_id: str,
        video_dir: str
    ) -> str:
        """
        按段落生成配音，每段内使用SSML控制停顿节奏
        
        Args:
            narration_script: 解说词脚本
            subtitles: 字幕列表
            video_id: 视频ID
            video_dir: 视频目录
            
        Returns:
            音频文件路径
        """
        print("\n🎤 腾讯云TTS配音步骤（SSML智能停顿）:")
        
        # 1. 按段落组织字幕
        print("1️⃣  分析段落与字幕对应关系...")
        
        segments = []
        current_subtitle_idx = 0
        
        # 开场白
        if "opening" in narration_script and narration_script["opening"]:
            opening_text = narration_script["opening"]
            # 找到开场白对应的字幕
            opening_subtitles = []
            opening_length = len(opening_text)
            matched_length = 0
            
            while current_subtitle_idx < len(subtitles) and matched_length < opening_length:
                opening_subtitles.append(subtitles[current_subtitle_idx])
                matched_length += len(subtitles[current_subtitle_idx]['text'])
                current_subtitle_idx += 1
            
            segments.append({
                'name': '开场白',
                'text': opening_text,
                'subtitles': opening_subtitles
            })
        
        # 主体段落
        if "main_content" in narration_script:
            for i, item in enumerate(narration_script["main_content"], 1):
                if "narration" in item and item["narration"]:
                    segment_text = item["narration"]
                    segment_subtitles = []
                    segment_length = len(segment_text)
                    matched_length = 0
                    
                    while current_subtitle_idx < len(subtitles) and matched_length < segment_length:
                        segment_subtitles.append(subtitles[current_subtitle_idx])
                        matched_length += len(subtitles[current_subtitle_idx]['text'])
                        current_subtitle_idx += 1
                    
                    segments.append({
                        'name': f'段落{i}',
                        'text': segment_text,
                        'subtitles': segment_subtitles
                    })
        
        # 结束语
        if "closing" in narration_script and narration_script["closing"]:
            closing_text = narration_script["closing"]
            closing_subtitles = subtitles[current_subtitle_idx:]  # 剩余的所有字幕
            
            segments.append({
                'name': '结束语',
                'text': closing_text,
                'subtitles': closing_subtitles
            })
        
        print(f"   共{len(segments)}段: {', '.join([s['name'] for s in segments])}")
        
        # 2. 逐段生成音频（使用SSML）
        print("\n2️⃣  逐段调用腾讯云TTS API（含SSML停顿标记）...")
        print(f"   🎯 模型: 超自然大模型音色")
        print(f"   🎙️  音色: 智小满（营销女声）")
        print(f"   📊 采样率: 24000Hz")
        print(f"   ✨ SSML: 智能停顿控制")
        
        segment_audio_files = []
        temp_dir = os.path.join(video_dir, "temp_audio_ssml")
        os.makedirs(temp_dir, exist_ok=True)
        
        try:
            # 创建腾讯云客户端
            cred = credential.Credential(self.secret_id, self.secret_key)
            httpProfile = HttpProfile()
            httpProfile.endpoint = "tts.tencentcloudapi.com"
            clientProfile = ClientProfile()
            clientProfile.httpProfile = httpProfile
            client = tts_client.TtsClient(cred, "ap-beijing", clientProfile)
            
            for i, segment in enumerate(segments, 1):
                seg_name = segment['name']
                seg_subtitles = segment['subtitles']
                
                print(f"\n   [{i}/{len(segments)}] 生成{seg_name}...")
                print(f"       文本长度: {len(segment['text'])}字")
                print(f"       包含字幕: {len(seg_subtitles)}句")
                
                # 🔥 构建SSML文本
                ssml_text = self._build_ssml_text(segment['text'], seg_subtitles)
                
                # ⚠️ 检查SSML文本长度（腾讯云实时API限制约300字符）
                if len(ssml_text) > 300:
                    print(f"       ⚠️  SSML文本过长({len(ssml_text)}字符)，使用纯文本...")
                    # 如果SSML太长，回退到纯文本（不含停顿标记）
                    actual_text = segment['text']
                else:
                    actual_text = ssml_text
                    print(f"       ✨ SSML文本({len(ssml_text)}字符，含停顿标记)")
                
                # 调用TTS
                req = models.TextToVoiceRequest()
                params = {
                    "Text": actual_text,
                    "SessionId": f"{video_id}_seg{i}",
                    "ModelType": 1,
                    "VoiceType": 502004,
                    "Codec": "mp3",
                    "SampleRate": 24000,
                    "Speed": -0.5,  # ⚡ 语速稍微慢一点（支持浮点数，-2到6）
                    "Volume": 0,
                    "PrimaryLanguage": 1,
                    "EnableSubtitle": True,  # 🔥 启用字幕输出
                }
                req.from_json_string(json.dumps(params))
                
                resp = client.TextToVoice(req)
                
                # 保存音频
                seg_audio_file = os.path.join(temp_dir, f"segment_{i:02d}.mp3")
                audio_data = base64.b64decode(resp.Audio)
                with open(seg_audio_file, 'wb') as f:
                    f.write(audio_data)
                
                # 获取时长
                probe_cmd = [
                    'ffprobe',
                    '-v', 'error',
                    '-show_entries', 'format=duration',
                    '-of', 'default=noprint_wrappers=1:nokey=1',
                    seg_audio_file
                ]
                duration_result = subprocess.run(probe_cmd, capture_output=True, text=True)
                seg_duration = float(duration_result.stdout.strip())
                
                segment_audio_files.append(seg_audio_file)
                seg_size = os.path.getsize(seg_audio_file) / 1024
                print(f"       ✅ 已生成（{seg_size:.1f}KB，{seg_duration:.1f}秒）")
            
            # 3. 拼接所有段落音频
            print("\n3️⃣  拼接所有音频段...")
            output_file = os.path.join(video_dir, f"{video_id}_narration_tencent.mp3")
            
            # 创建concat文件
            concat_file = os.path.join(temp_dir, "concat_list.txt")
            with open(concat_file, 'w', encoding='utf-8') as f:
                for seg_file in segment_audio_files:
                    f.write(f"file '{os.path.abspath(seg_file)}'\n")
            
            # FFmpeg拼接
            cmd = [
                'ffmpeg',
                '-f', 'concat',
                '-safe', '0',
                '-i', concat_file,
                '-c', 'copy',
                '-y',
                output_file
            ]
            
            subprocess.run(cmd, check=True, capture_output=True)
            
            # 4. 检查结果
            if os.path.exists(output_file):
                file_size = os.path.getsize(output_file) / 1024
                print(f"4️⃣  配音完成！")
                print(f"   文件大小: {file_size:.2f} KB")
                print(f"   ✅ SSML智能停顿，自然流畅")
                print(f"   已保存: {output_file}")
                
                # 清理临时文件
                shutil.rmtree(temp_dir)
                
                return output_file
            else:
                raise Exception("音频文件未成功保存")
                
        except TencentCloudSDKException as err:
            logger.error(f"腾讯云API调用失败: {err}")
            raise Exception(f"腾讯云API错误: {err.message}")


# 创建Agent实例
tts_agent = TencentTTSAgent()

