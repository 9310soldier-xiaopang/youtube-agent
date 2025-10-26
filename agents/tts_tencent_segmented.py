import os
import logging
from typing import Dict, Any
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
    """腾讯云TTS Agent - AI配音（分段生成版本）"""
    
    def __init__(self):
        self.secret_id = None
        self.secret_key = None
        self._load_config()
        logger.info("[腾讯云TTS] 初始化成功（分段模式）")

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
        logger.info("[腾讯云TTS] 开始生成AI配音...")
        selected_videos = state.get("selected_videos", [])
        if not selected_videos:
            logger.warning("[腾讯云TTS] 没有待处理的视频")
            state["logs"].append("[腾讯云TTS] 没有待处理的视频，跳过配音生成")
            return state

        print(f"\n[腾讯云TTS] 准备生成 {len(selected_videos)} 个视频的配音...")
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

            if not summary_output or "narration_script" not in summary_output:
                logger.error(f"[腾讯云TTS] 错误: 缺少解说词脚本，跳过: {video_id}")
                state["logs"].append(f"[腾讯云TTS] 错误: 缺少解说词脚本，跳过: {video_id}")
                failed_count += 1
                continue

            try:
                video_dir = os.path.dirname(video.get("edited_video_file", f"downloads/AI_Agent/{video_id}"))
                os.makedirs(video_dir, exist_ok=True)

                narration_audio_file, subtitle_timing = await self._generate_audio_segmented(
                    narration_script=summary_output["narration_script"],
                    video_id=video_id,
                    video_dir=video_dir
                )
                video["narration_audio_file"] = narration_audio_file
                video["synced_subtitles"] = subtitle_timing  # 🔥 保存同步的字幕时间戳
                success_count += 1
                logger.info(f"[腾讯云TTS] 配音生成成功: {video_id}")
                print(f"✅ 配音生成成功（含{len(subtitle_timing)}段同步字幕）")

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

    async def _generate_audio_segmented(
        self,
        narration_script: Dict[str, Any],
        video_id: str,
        video_dir: str
    ) -> tuple:
        """
        分段生成配音音频，然后拼接，并返回字幕时间戳
        
        Args:
            narration_script: 解说词脚本
            video_id: 视频ID
            video_dir: 视频目录
            
        Returns:
            (音频文件路径, 字幕时间戳列表)
        """
        print("\n🎤 腾讯云TTS配音步骤（分段生成）:")
        
        # 1. 提取各段文本
        print("1️⃣  提取解说词各段...")
        segments = []
        
        # 开场白
        if "opening" in narration_script and narration_script["opening"]:
            segments.append(("开场白", narration_script["opening"]))
        
        # 主体段落
        if "main_content" in narration_script:
            for i, item in enumerate(narration_script["main_content"], 1):
                if "narration" in item and item["narration"]:
                    segments.append((f"段落{i}", item["narration"]))
        
        # 结束语
        if "closing" in narration_script and narration_script["closing"]:
            segments.append(("结束语", narration_script["closing"]))
        
        print(f"   共{len(segments)}段: {', '.join([s[0] for s in segments])}")
        for seg_name, seg_text in segments:
            print(f"   - {seg_name}: {len(seg_text)}字")
        
        # 2. 逐段生成音频（使用实时API + 超自然大模型音色）
        print("\n2️⃣  逐段调用腾讯云实时TTS API...")
        print(f"   🎯 模型: 超自然大模型音色（最高质量）")
        print(f"   🎙️  音色: 智小满（营销女声，适合短视频）")
        print(f"   📊 采样率: 24000Hz（高清）")
        
        segment_audio_files = []
        temp_dir = os.path.join(video_dir, "temp_audio")
        os.makedirs(temp_dir, exist_ok=True)
        
        try:
            # 创建腾讯云客户端
            cred = credential.Credential(self.secret_id, self.secret_key)
            httpProfile = HttpProfile()
            httpProfile.endpoint = "tts.tencentcloudapi.com"
            clientProfile = ClientProfile()
            clientProfile.httpProfile = httpProfile
            client = tts_client.TtsClient(cred, "ap-beijing", clientProfile)
            
            for i, (seg_name, seg_text) in enumerate(segments, 1):
                print(f"\n   [{i}/{len(segments)}] 生成{seg_name}（{len(seg_text)}字）...")
                
                # 调用实时API（TextToVoice）- 使用超自然大模型音色
                req = models.TextToVoiceRequest()
                params = {
                    "Text": seg_text,
                    "SessionId": f"{video_id}_seg{i}",
                    "ModelType": 1,  # 🔥 大模型
                    "VoiceType": 502004,  # 🔥 智小满（营销女声，超自然音色）
                    "Codec": "mp3",
                    "SampleRate": 24000,  # 🔥 24kHz高清采样率
                    "Speed": 0,  # 语速（-2到2，0为正常）
                    "Volume": 0,  # 音量（-10到10，0为正常）
                    "PrimaryLanguage": 1,  # 中文
                }
                req.from_json_string(json.dumps(params))
                
                resp = client.TextToVoice(req)
                
                # 保存该段音频
                seg_audio_file = os.path.join(temp_dir, f"segment_{i:02d}.mp3")
                audio_data = base64.b64decode(resp.Audio)
                with open(seg_audio_file, 'wb') as f:
                    f.write(audio_data)
                
                # 🔥 获取该段音频的实际时长
                import subprocess
                probe_cmd = [
                    'ffprobe',
                    '-v', 'error',
                    '-show_entries', 'format=duration',
                    '-of', 'default=noprint_wrappers=1:nokey=1',
                    seg_audio_file
                ]
                duration_result = subprocess.run(probe_cmd, capture_output=True, text=True)
                seg_duration = float(duration_result.stdout.strip())
                
                segment_audio_files.append({
                    'file': seg_audio_file,
                    'segment_name': seg_name,
                    'duration': seg_duration,
                    'text': seg_text
                })
                
                seg_size = os.path.getsize(seg_audio_file) / 1024
                print(f"       ✅ 已生成（{seg_size:.1f}KB，{seg_duration:.1f}秒）")
            
            # 3. 用FFmpeg拼接所有段落音频 + 生成字幕时间戳
            print("\n3️⃣  拼接所有音频段并计算字幕时间戳...")
            output_file = os.path.join(video_dir, f"{video_id}_narration_tencent.mp3")
            
            # 创建FFmpeg concat文件
            concat_file = os.path.join(temp_dir, "concat_list.txt")
            with open(concat_file, 'w', encoding='utf-8') as f:
                for seg_info in segment_audio_files:
                    f.write(f"file '{os.path.abspath(seg_info['file'])}'\n")
            
            # 🔥 计算字幕时间戳（基于音频实际时长）
            subtitle_timing = []
            cumulative_time = 0.0
            for seg_info in segment_audio_files:
                start_time = cumulative_time
                end_time = cumulative_time + seg_info['duration']
                subtitle_timing.append({
                    'segment_name': seg_info['segment_name'],
                    'text': seg_info['text'],
                    'start': start_time,
                    'end': end_time,
                    'duration': seg_info['duration']
                })
                cumulative_time = end_time
            
            print(f"   ✅ 生成了 {len(subtitle_timing)} 段字幕时间戳")
            
            # FFmpeg拼接命令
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
            
            # 4. 检查生成结果
            if os.path.exists(output_file):
                file_size = os.path.getsize(output_file) / 1024  # KB
                total_duration = sum([s['duration'] for s in subtitle_timing])
                print(f"4️⃣  配音完成！")
                print(f"   文件大小: {file_size:.2f} KB")
                print(f"   总时长: {total_duration:.1f}秒")
                print(f"   已保存: {output_file}")
                
                # 清理临时文件
                shutil.rmtree(temp_dir)
                
                return output_file, subtitle_timing
            else:
                raise Exception("音频文件未成功保存")
                
        except TencentCloudSDKException as err:
            logger.error(f"腾讯云API调用失败: {err}")
            raise Exception(f"腾讯云API错误: {err.message}")

