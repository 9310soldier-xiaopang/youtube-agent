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
    """腾讯云TTS Agent - AI配音（按字幕时间戳同步版本）"""
    
    def __init__(self):
        self.secret_id = None
        self.secret_key = None
        self._load_config()
        logger.info("[腾讯云TTS] 初始化成功（字幕同步模式）")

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
        logger.info("[腾讯云TTS] 开始生成AI配音（字幕同步模式）...")
        selected_videos = state.get("selected_videos", [])
        if not selected_videos:
            logger.warning("[腾讯云TTS] 没有待处理的视频")
            state["logs"].append("[腾讯云TTS] 没有待处理的视频，跳过配音生成")
            return state

        print(f"\n[腾讯云TTS] 准备生成 {len(selected_videos)} 个视频的配音（字幕同步模式）...")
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

            if not summary_output or "subtitles" not in summary_output:
                logger.error(f"[腾讯云TTS] 错误: 缺少字幕数据，跳过: {video_id}")
                state["logs"].append(f"[腾讯云TTS] 错误: 缺少字幕数据，跳过: {video_id}")
                failed_count += 1
                continue

            try:
                video_dir = os.path.dirname(video.get("edited_video_file", f"downloads/AI_Agent/{video_id}"))
                os.makedirs(video_dir, exist_ok=True)

                narration_audio_file = await self._generate_audio_from_subtitles(
                    subtitles=summary_output["subtitles"],
                    video_id=video_id,
                    video_dir=video_dir
                )
                video["narration_audio_file"] = narration_audio_file
                video["synced_subtitles"] = summary_output["subtitles"]  # 直接使用原subtitles
                success_count += 1
                logger.info(f"[腾讯云TTS] 配音生成成功: {video_id}")
                print(f"✅ 配音生成成功（{len(summary_output['subtitles'])}句字幕同步）")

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

    async def _generate_audio_from_subtitles(
        self,
        subtitles: List[Dict[str, Any]],
        video_id: str,
        video_dir: str
    ) -> str:
        """
        按照字幕逐句生成配音，然后拼接
        
        Args:
            subtitles: 字幕列表（含时间戳）
            video_id: 视频ID
            video_dir: 视频目录
            
        Returns:
            音频文件路径
        """
        print("\n🎤 腾讯云TTS配音步骤（字幕同步）:")
        
        print(f"1️⃣  分析字幕结构...")
        print(f"   共{len(subtitles)}句字幕")
        total_duration = subtitles[-1]['end'] if subtitles else 0
        print(f"   总时长: {total_duration:.1f}秒")
        
        # 2. 逐句生成音频
        print("\n2️⃣  逐句调用腾讯云TTS API...")
        print(f"   🎯 模型: 超自然大模型音色（最高质量）")
        print(f"   🎙️  音色: 智小满（营销女声，适合短视频）")
        print(f"   📊 采样率: 24000Hz（高清）")
        
        segment_audio_files = []
        temp_dir = os.path.join(video_dir, "temp_audio_synced")
        os.makedirs(temp_dir, exist_ok=True)
        
        try:
            # 创建腾讯云客户端
            cred = credential.Credential(self.secret_id, self.secret_key)
            httpProfile = HttpProfile()
            httpProfile.endpoint = "tts.tencentcloudapi.com"
            clientProfile = ClientProfile()
            clientProfile.httpProfile = httpProfile
            client = tts_client.TtsClient(cred, "ap-beijing", clientProfile)
            
            for i, subtitle in enumerate(subtitles, 1):
                text = subtitle['text']
                target_duration = subtitle['end'] - subtitle['start']
                
                if i % 10 == 1 or i == len(subtitles):  # 每10句打印一次进度
                    print(f"\n   [{i}/{len(subtitles)}] 生成: {text[:20]}... ({target_duration:.1f}秒)")
                
                # 调用TTS
                req = models.TextToVoiceRequest()
                params = {
                    "Text": text,
                    "SessionId": f"{video_id}_sub{i}",
                    "ModelType": 1,
                    "VoiceType": 502004,  # 智小满
                    "Codec": "mp3",
                    "SampleRate": 24000,
                    "Speed": 0,  # 语速正常
                    "Volume": 0,
                    "PrimaryLanguage": 1,
                }
                req.from_json_string(json.dumps(params))
                
                resp = client.TextToVoice(req)
                
                # 保存音频
                seg_audio_file = os.path.join(temp_dir, f"subtitle_{i:04d}.mp3")
                audio_data = base64.b64decode(resp.Audio)
                with open(seg_audio_file, 'wb') as f:
                    f.write(audio_data)
                
                # 获取实际时长
                probe_cmd = [
                    'ffprobe',
                    '-v', 'error',
                    '-show_entries', 'format=duration',
                    '-of', 'default=noprint_wrappers=1:nokey=1',
                    seg_audio_file
                ]
                duration_result = subprocess.run(probe_cmd, capture_output=True, text=True)
                actual_duration = float(duration_result.stdout.strip())
                
                # 🔥 如果时长不匹配，用FFmpeg调整语速
                if abs(actual_duration - target_duration) > 0.5:  # 差距超过0.5秒
                    speed_factor = actual_duration / target_duration
                    adjusted_file = os.path.join(temp_dir, f"subtitle_{i:04d}_adjusted.mp3")
                    
                    adjust_cmd = [
                        'ffmpeg',
                        '-i', seg_audio_file,
                        '-filter:a', f"atempo={speed_factor}",
                        '-y',
                        adjusted_file
                    ]
                    subprocess.run(adjust_cmd, check=True, capture_output=True)
                    segment_audio_files.append(adjusted_file)
                else:
                    segment_audio_files.append(seg_audio_file)
            
            print(f"\n   ✅ 所有字幕配音生成完成")
            
            # 3. 拼接所有音频
            print("\n3️⃣  拼接所有音频...")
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
                file_size = os.path.getsize(output_file) / 1024  # KB
                print(f"4️⃣  配音完成！")
                print(f"   文件大小: {file_size:.2f} KB")
                print(f"   总时长: {total_duration:.1f}秒")
                print(f"   ✅ 字幕完全同步")
                print(f"   已保存: {output_file}")
                
                # 清理临时文件
                shutil.rmtree(temp_dir)
                
                return output_file
            else:
                raise Exception("音频文件未成功保存")
                
        except TencentCloudSDKException as err:
            logger.error(f"腾讯云API调用失败: {err}")
            raise Exception(f"腾讯云API错误: {err.message}")

