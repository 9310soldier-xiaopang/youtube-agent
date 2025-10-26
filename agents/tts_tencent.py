"""
腾讯云TTS Agent

🎯 优势：
- 商业级质量
- 多种音色选择
- 情感表达

📝 注册指引：
1. 访问腾讯云官网：https://cloud.tencent.com/
2. 注册/登录账号
3. 开通语音合成服务：https://cloud.tencent.com/product/tts
4. 获取API密钥：https://console.cloud.tencent.com/cam/capi
   - 获取 SecretId
   - 获取 SecretKey

💰 价格：
- 每月免费额度：100万字符
- 超出按量付费：0.0012元/千字符

🔧 使用方法：
需要在config/config.yaml中配置：
tencent_tts:
  secret_id: "你的SecretId"
  secret_key: "你的SecretKey"
"""

import os
import asyncio
import logging
from typing import Dict, Any
import yaml
import json
from tencentcloud.common import credential
from tencentcloud.common.exception.tencent_cloud_sdk_exception import TencentCloudSDKException
from tencentcloud.tts.v20190823 import tts_client, models

logger = logging.getLogger(__name__)


class TencentTTSAgent:
    """腾讯云TTS Agent"""
    
    def __init__(self, secret_id: str = None, secret_key: str = None):
        """
        初始化腾讯云TTS Agent
        
        Args:
            secret_id: 腾讯云SecretId
            secret_key: 腾讯云SecretKey
        """
        # 从配置文件读取
        if secret_id is None or secret_key is None:
            config_path = "config/config.yaml"
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f)
                    secret_id = config.get('tencent_tts', {}).get('secret_id')
                    secret_key = config.get('tencent_tts', {}).get('secret_key')
        
        if not secret_id or not secret_key:
            raise ValueError(
                "未配置腾讯云API密钥！\n"
                "请在 config/config.yaml 中添加：\n"
                "tencent_tts:\n"
                "  secret_id: \"你的SecretId\"\n"
                "  secret_key: \"你的SecretKey\"\n"
                "\n或注册获取：https://console.cloud.tencent.com/cam/capi"
            )
        
        self.secret_id = secret_id
        self.secret_key = secret_key
        logger.info("[腾讯云TTS] 初始化成功")
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行TTS配音
        
        Args:
            state: 当前状态
            
        Returns:
            更新后的状态
        """
        logger.info("[腾讯云TTS] 开始生成AI配音...")
        
        selected_videos = state.get("selected_videos", [])
        
        if not selected_videos:
            logger.warning("[腾讯云TTS] 没有选中的视频")
            state["logs"].append("[腾讯云TTS] 没有选中的视频，跳过配音")
            return state
        
        print(f"\n[腾讯云TTS] 准备生成 {len(selected_videos)} 个视频的配音...")
        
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
                error_msg = f"[腾讯云TTS] 缺少narration_script: {video_id}"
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
                logger.info(f"[腾讯云TTS] 配音成功: {video_id}")
                print(f"✅ 配音成功: {audio_file}")
                
            except Exception as e:
                failed_count += 1
                error_msg = f"[腾讯云TTS] 配音失败 ({video_id}): {str(e)}"
                logger.error(error_msg)
                print(f"❌ {error_msg}")
                
                if "error_messages" not in state:
                    state["error_messages"] = []
                state["error_messages"].append(error_msg)
        
        summary_text = f"[腾讯云TTS] 完成: 成功{success_count}个, 失败{failed_count}个"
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
        print("\n🎤 腾讯云TTS配音步骤:")
        
        # 1. 拼接完整文本
        print("1️⃣  拼接解说词文本...")
        full_text = self._build_full_text(narration_script)
        
        # 2. 调用腾讯云TTS API
        print("2️⃣  调用腾讯云TTS API...")
        print(f"   音色: 智侠（女声，温柔）")
        print(f"   采样率: 16000Hz")
        
        try:
            # 创建腾讯云客户端
            cred = credential.Credential(self.secret_id, self.secret_key)
            client = tts_client.TtsClient(cred, "ap-beijing")  # 尝试北京region
            
            # 🔧 使用长文本异步API（CreateTtsTask）
            print("   使用长文本异步API（支持大段文本）")
            
            # 1. 创建TTS任务
            req = models.CreateTtsTaskRequest()
            params = {
                "Text": full_text,
                "ModelType": 1,
                "VoiceType": 101001,  # 智侠（女声）
                "Codec": "mp3",
                "SampleRate": 16000,
                "Speed": 0,
                "Volume": 0,
            }
            req.from_json_string(json.dumps(params))
            
            resp = client.CreateTtsTask(req)
            task_id = resp.Data.TaskId
            
            print(f"   任务已创建，TaskId: {task_id}")
            print("   等待任务完成...")
            
            # 2. 轮询查询任务状态
            import time
            max_wait_time = 60  # 最多等待60秒
            check_interval = 2  # 每2秒查询一次
            waited_time = 0
            
            while waited_time < max_wait_time:
                # 查询任务状态
                status_req = models.DescribeTtsTaskStatusRequest()
                status_params = {"TaskId": task_id}
                status_req.from_json_string(json.dumps(status_params))
                
                status_resp = client.DescribeTtsTaskStatus(status_req)
                status = status_resp.Data.Status
                
                if status == 2:  # 2表示成功
                    print(f"   任务完成！耗时: {waited_time}秒")
                    
                    # 3. 下载音频文件
                    print("3️⃣  下载生成的音频...")
                    audio_url = status_resp.Data.ResultUrl
                    
                    import requests
                    audio_response = requests.get(audio_url)
                    
                    output_file = os.path.join(video_dir, f"{video_id}_narration_tencent.mp3")
                    with open(output_file, 'wb') as f:
                        f.write(audio_response.content)
                    
                    break
                elif status == 3:  # 3表示失败
                    raise Exception(f"任务失败: {status_resp.Data.ErrorMsg}")
                else:  # 0-初始化，1-处理中
                    print(f"   处理中... (已等待{waited_time}秒)")
                    time.sleep(check_interval)
                    waited_time += check_interval
            
            if waited_time >= max_wait_time:
                raise Exception("任务超时，请稍后重试")
            
            # 4. 检查生成结果
            if os.path.exists(output_file):
                file_size = os.path.getsize(output_file) / 1024  # KB
                print(f"4️⃣  配音完成！")
                print(f"   文件大小: {file_size:.2f} KB")
                print(f"   ✅ 商业级质量")
                print(f"   已保存: {output_file}")
            else:
                raise Exception("音频文件生成失败")
            
            return output_file
            
        except TencentCloudSDKException as err:
            logger.error(f"腾讯云API调用失败: {err}")
            raise Exception(f"腾讯云API错误: {err.message}")
    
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


def tencent_tts_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """腾讯云TTS Agent入口函数"""
    agent = TencentTTSAgent()
    result = asyncio.run(agent.execute(state))
    return result

