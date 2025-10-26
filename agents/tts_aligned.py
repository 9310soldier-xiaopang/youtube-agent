"""
TTS Agent for Aligned Subtitles
基于Video Edit Agent输出的重映射字幕生成同步音频
"""

import os
import logging
from typing import Dict, Any, List
from tencentcloud.common import credential
from tencentcloud.common.exception.tencent_cloud_sdk_exception import TencentCloudSDKException
from tencentcloud.tts.v20190823 import tts_client, models
import yaml
import time
import subprocess
import tempfile
import shutil

logger = logging.getLogger(__name__)


class TTSAlignedAgent:
    """
    为重映射后的字幕生成TTS音频
    
    策略：
    1. 读取remapped_subtitles（已重映射时间戳）
    2. 为每条字幕生成TTS音频
    3. 根据字幕时长调整音频速度
    4. 拼接所有音频片段
    """
    
    def __init__(self):
        """初始化TTS Agent"""
        # 加载配置
        config_file = "config/config.yaml"
        with open(config_file, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        # 腾讯云TTS配置
        tencent_config = config.get('tencent_tts', {})
        secret_id = tencent_config.get('secret_id')
        secret_key = tencent_config.get('secret_key')
        
        if not secret_id or not secret_key:
            raise ValueError("腾讯云TTS配置不完整，请检查config/config.yaml")
        
        # 初始化腾讯云客户端
        cred = credential.Credential(secret_id, secret_key)
        self.client = tts_client.TtsClient(cred, "ap-beijing")
        
        # 🔥 安全限额配置（防止资源被恶意消耗）
        self.quota_config = {
            # 单次请求限制（包含SSML标签）
            'max_text_length': 2500,      # 🔥 单次最大2500字符（含SSML标签）
            'max_audio_duration': 600,    # 单次最大音频时长（10分钟）
            
            # 每日限额（硬限制）
            'daily_max_calls': 500,       # 每天最多500次调用
            'daily_max_chars': 100000,    # 每天最多10万字符
            
            # 告警阈值（软限制）
            'warning_calls': 400,         # 400次时告警
            'warning_chars': 80000,       # 8万字符时告警
        }
        
        # 初始化使用量追踪
        self._init_usage_tracker()
        
        logger.info("[TTS Aligned Agent] 初始化完成")
        logger.info(f"🛡️  安全限额: 每日最多{self.quota_config['daily_max_calls']}次调用, {self.quota_config['daily_max_chars']}字符")
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        为剪辑后的视频生成TTS音频
        
        Args:
            state: 当前状态（需要包含remapped_subtitles）
            
        Returns:
            更新后的状态（添加tts_audio_file）
        """
        logger.info("[TTS Aligned Agent] 开始生成TTS音频...")
        
        selected_videos = state.get("selected_videos", [])
        
        if not selected_videos:
            logger.warning("[TTS Aligned Agent] 没有选中的视频")
            return state
        
        print(f"\n[TTS Aligned Agent] 准备为 {len(selected_videos)} 个视频生成TTS...")
        
        success_count = 0
        failed_count = 0
        
        for i, video in enumerate(selected_videos, 1):
            video_id = video["video_id"]
            title = video["title"]
            
            print(f"\n{'='*80}")
            print(f"[{i}/{len(selected_videos)}] 生成TTS: {title[:60]}")
            print(f"视频ID: {video_id}")
            print(f"{'='*80}")
            
            # 检查必要数据
            remapped_subtitles = video.get("remapped_subtitles")
            edited_video_file = video.get("edited_video_file")
            summary_output = video.get("summary_output")  # 🔥 关键片段信息
            
            if not remapped_subtitles:
                failed_count += 1
                error_msg = f"[TTS Aligned Agent] 缺少remapped_subtitles: {video_id}"
                logger.error(error_msg)
                print(f"❌ {error_msg}")
                continue
            
            if not edited_video_file:
                failed_count += 1
                error_msg = f"[TTS Aligned Agent] 缺少edited_video_file: {video_id}"
                logger.error(error_msg)
                print(f"❌ {error_msg}")
                continue
            
            if not summary_output or "content_analysis" not in summary_output:
                failed_count += 1
                error_msg = f"[TTS Aligned Agent] 缺少summary_output: {video_id}"
                logger.error(error_msg)
                print(f"❌ {error_msg}")
                continue
            
            # 🔥 获取关键片段（用于分段生成TTS）
            key_segments = summary_output["content_analysis"]["key_segments"]
            print(f"🎯 关键片段数量: {len(key_segments)}个")
            
            # 🔥 获取TTS Text Optimizer的优化切分结果（如果有）
            tts_optimized_segments = video.get("tts_optimized_segments", [])
            if tts_optimized_segments:
                print(f"🎯 使用TTS Optimizer优化切分结果")
            else:
                print(f"⚠️  未找到TTS Optimizer结果，将使用规则切分")
            
            try:
                # 🔥 按关键片段分段生成TTS音频
                audio_file = await self._generate_audio_by_segments(
                    remapped_subtitles=remapped_subtitles,
                    key_segments=key_segments,
                    video_id=video_id,
                    video_dir=os.path.dirname(edited_video_file),
                    tts_optimized_segments=tts_optimized_segments  # 传递优化结果
                )
                
                # 更新state
                video["tts_audio_file"] = audio_file
                
                success_count += 1
                logger.info(f"[TTS Aligned Agent] 成功: {video_id}")
                print(f"✅ TTS生成成功: {audio_file}")
                
            except Exception as e:
                failed_count += 1
                error_msg = f"[TTS Aligned Agent] 生成失败 ({video_id}): {str(e)}"
                logger.error(error_msg)
                print(f"❌ {error_msg}")
                import traceback
                traceback.print_exc()
        
        summary_text = f"[TTS Aligned Agent] 完成: 成功{success_count}个, 失败{failed_count}个"
        state["logs"].append(summary_text)
        logger.info(summary_text)
        print(f"\n✅ {summary_text}")
        
        return state
    
    async def _generate_audio_by_segments(
        self,
        remapped_subtitles: List[Dict[str, Any]],
        key_segments: List[Dict[str, Any]],
        video_id: str,
        video_dir: str,
        tts_optimized_segments: List[Dict[str, Any]] = None
    ) -> str:
        """
        按关键片段分段生成TTS音频（每个片段独立生成，避免超长文本）
        
        🔥 新增（2025-10-26）：支持TTS Text Optimizer Agent的切分结果
        
        Args:
            remapped_subtitles: 重映射后的所有字幕
            key_segments: Summary Agent识别的关键片段
            video_id: 视频ID
            video_dir: 视频目录
            tts_optimized_segments: TTS Optimizer的优化切分结果（可选）
            
        Returns:
            最终拼接的音频文件路径
        """
        print(f"\n🎙️  按{len(key_segments)}个关键片段分段生成TTS...")
        
        # 创建临时目录
        temp_dir = tempfile.mkdtemp(prefix="tts_segments_")
        segment_audio_files = []
        
        try:
            for seg_idx, segment in enumerate(key_segments, 1):
                start_time = segment['start_time']
                end_time = segment['end_time']
                
                # 转换时间为秒
                start_sec = self._time_to_seconds(start_time)
                end_sec = self._time_to_seconds(end_time)
                
                print(f"\n片段{seg_idx}/{len(key_segments)}: {start_sec:.1f}s - {end_sec:.1f}s")
                
                # 🔥 提取该片段对应的字幕
                segment_subtitles = [
                    sub for sub in remapped_subtitles
                    if sub['start'] >= start_sec and sub['end'] <= end_sec
                ]
                
                if not segment_subtitles:
                    print(f"  ⚠️  片段{seg_idx}无字幕，跳过")
                    continue
                
                print(f"  📝 提取字幕: {len(segment_subtitles)}条")
                
                # 🔥 查找该segment的优化切分结果
                optimized_groups = None
                if tts_optimized_segments:
                    for opt_seg in tts_optimized_segments:
                        if opt_seg.get("segment_idx") == seg_idx:
                            optimized_groups = opt_seg.get("optimized_groups")
                            # 🔥 验证切分数据
                            logger.info(f"  ✅ 找到片段{seg_idx}的优化切分：{len(optimized_groups)}组")
                            for i, g in enumerate(optimized_groups, 1):
                                logger.info(f"    组{i}: {len(g)}字符 - {g[:40]}...")
                            break
                    
                    if not optimized_groups:
                        logger.warning(f"  ⚠️ 未找到片段{seg_idx}的优化切分，将使用规则切分")
                
                # 🔥 为该片段生成TTS音频
                segment_audio = self._generate_audio_for_segment(
                    subtitles=segment_subtitles,
                    segment_idx=seg_idx,
                    temp_dir=temp_dir,
                    optimized_groups=optimized_groups  # 传递优化结果
                )
                
                segment_audio_files.append(segment_audio)
            
            # 拼接所有片段音频
            print(f"\n🔗 拼接 {len(segment_audio_files)} 个片段音频...")
            final_audio_file = os.path.join(video_dir, f"{video_id}_tts_audio.mp3")
            self._concatenate_audio_files(segment_audio_files, final_audio_file)
            
            print(f"✅ TTS音频已保存: {final_audio_file}")
            return final_audio_file
            
        finally:
            # 清理临时文件
            shutil.rmtree(temp_dir)
    
    def _time_to_seconds(self, time_str):
        """将时间字符串转换为秒"""
        if isinstance(time_str, (int, float)):
            return float(time_str)
        
        parts = str(time_str).split(':')
        if len(parts) == 3:
            h, m, s = parts
            return int(h) * 3600 + int(m) * 60 + float(s)
        elif len(parts) == 2:
            m, s = parts
            return int(m) * 60 + float(s)
        else:
            return float(time_str)
    
    def _segment_text_by_sentences(self, text: str, min_len: int = 100, max_len: int = 200) -> List[str]:
        """
        智能分组文本：保持句子完整性，合并为合适长度的组
        
        策略：
        1. 按照句子结束符（。！？）切分为完整句子
        2. 合并连续的短句子，直到达到min_len或超过max_len
        3. 严格保持原始句子顺序（不跨句子重排）
        4. 确保语义完整性
        
        Args:
            text: 原始文本
            min_len: 每组最小字符数（建议100）
            max_len: 每组最大字符数（建议200）
            
        Returns:
            分组后的文本列表
        
        示例：
            输入: "AI技术发展迅速。机器学习是核心。未来可期。深度学习很重要。"
            输出: ["AI技术发展迅速。机器学习是核心。", "未来可期。深度学习很重要。"]
        """
        import re
        
        # 🔥 按句子结束符切分
        # 匹配：任意字符 + 句子结束符（。！？） + 可选的引号/括号
        # 使用split保留分隔符，然后手动重组
        sentences = []
        current_sentence = ""
        
        for char in text:
            current_sentence += char
            # 遇到句子结束符，保存这个句子
            if char in ['。', '！', '？']:
                sentences.append(current_sentence)
                current_sentence = ""
        
        # 如果还有剩余文本，也添加进去
        if current_sentence.strip():
            sentences.append(current_sentence)
        
        # 如果没有切分成功，直接返回原文本（按max_len切分）
        if not sentences:
            if len(text) <= max_len:
                return [text]
            else:
                # 简单按max_len切分
                return [text[i:i+max_len] for i in range(0, len(text), max_len)]
        
        # 🔥 智能合并：保持句子顺序，合并到合适长度
        groups = []
        current_group = ""
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            # 尝试将当前句子加入当前组
            test_group = current_group + sentence
            
            # 🔥 决策逻辑
            if len(current_group) == 0:
                # 当前组为空，直接加入
                current_group = sentence
            elif len(test_group) <= max_len:
                # 合并后不超过max_len，可以加入
                current_group = test_group
            elif len(current_group) >= min_len:
                # 当前组已达到min_len，且加入会超过max_len
                # 保存当前组，开始新组
                groups.append(current_group)
                current_group = sentence
            else:
                # 当前组未达到min_len，但加入会超过max_len
                # 权衡：如果sentence特别长，单独成组；否则继续合并
                if len(sentence) > max_len * 0.7:
                    # sentence本身就很长，当前组和sentence分别成组
                    if current_group:
                        groups.append(current_group)
                    groups.append(sentence)
                    current_group = ""
                else:
                    # sentence不是特别长，强行合并（允许略微超过max_len）
                    current_group = test_group
        
        # 🔥 添加最后一组
        if current_group:
            groups.append(current_group)
        
        # 如果没有分组成功，返回原文本
        if not groups:
            groups = [text]
        
        return groups
    
    def _generate_audio_for_segment(
        self,
        subtitles: List[Dict[str, Any]],
        segment_idx: int,
        temp_dir: str,
        optimized_groups: List[str] = None
    ) -> str:
        """
        为单个segment的字幕生成TTS音频
        
        🔥 新策略（2025-10-26优化）：
        - 优先使用TTS Text Optimizer Agent的语义切分结果
        - 降级方案：使用规则切分（智能分组 + 物理静音插入）
        - 每组独立生成TTS音频
        - 组间插入600ms静音，模拟自然停顿
        
        Args:
            subtitles: 该segment的字幕列表
            segment_idx: segment索引
            temp_dir: 临时目录
            optimized_groups: TTS Optimizer切分的结果（优先使用）
        """
        # 🔥 优先使用TTS Text Optimizer Agent的切分结果
        if optimized_groups:
            groups = optimized_groups
            print(f"  🎯 使用TTS Optimizer切分结果: {len(groups)}组")
        else:
            # 降级方案：使用规则切分
            text = ' '.join([sub['text'] for sub in subtitles])
            print(f"  💬 原文: {len(text)}字符")
            
            # 🔥 使用短文本超自然大模型API（效果更好！）
            # 策略：更细粒度分割（50-150字/组）+ 超自然音色
            groups = self._segment_text_by_sentences(text, min_len=50, max_len=150)
            print(f"  🧩 使用规则切分: {len(groups)}组（短文本超自然大模型）")
        
        # 🔥 使用多线程并行生成（短文本API是同步的）
        print(f"  ⚡ 并行生成{len(groups)}个TTS音频...")
        
        import concurrent.futures
        import threading
        
        # Step 1: 多线程并行生成所有TTS音频
        group_audios = [None] * len(groups)
        lock = threading.Lock()
        
        def generate_single_tts(i, group):
            """单个TTS生成任务（带重试机制）"""
            max_retries = 3
            retry_delay = 1.0
            
            for attempt in range(max_retries):
                try:
                    print(f"    [{i+1}/{len(groups)}] 生成TTS: {len(group)}字符")
                    audio_file = self._synthesize_text(group, temp_dir, f"{segment_idx}_{i+1}")
                    with lock:
                        group_audios[i] = audio_file
                    print(f"      ✅ 完成: 第{i+1}组")
                    break  # 成功，跳出重试循环
                    
                except Exception as e:
                    error_msg = str(e)
                    # 检查是否是限频错误
                    if "LimitExceeded" in error_msg or "AccessLimit" in error_msg:
                        if attempt < max_retries - 1:
                            wait_time = retry_delay * (attempt + 1)  # 指数退避：1s, 2s, 3s
                            logger.warning(f"      ⚠️ 第{i+1}组限频错误，{wait_time}秒后重试 ({attempt+1}/{max_retries})")
                            time.sleep(wait_time)
                        else:
                            logger.error(f"      ❌ 第{i+1}组重试{max_retries}次后仍失败")
                            with lock:
                                group_audios[i] = None
                    else:
                        # 其他类型错误，不重试，直接失败
                        logger.error(f"      ❌ 第{i+1}组生成失败: {e}")
                        with lock:
                            group_audios[i] = None
                        break
        
        # 使用线程池执行（超自然大模型音色不支持并发，max_workers=1）
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
            futures = [executor.submit(generate_single_tts, i, group) 
                      for i, group in enumerate(groups)]
            concurrent.futures.wait(futures)
        
        # 过滤失败的任务
        group_audios = [audio for audio in group_audios if audio is not None]
        
        # 🔥 详细统计TTS生成成功率
        success_count = len(group_audios)
        total_count = len(groups)
        failed_count = total_count - success_count
        
        if failed_count > 0:
            logger.error(f"❌ 片段{segment_idx}：{total_count}组中{failed_count}组失败，成功率{success_count/total_count*100:.1f}%")
            print(f"\n  ❌ {failed_count}个任务失败！成功{success_count}/{total_count}")
        else:
            logger.info(f"✅ 片段{segment_idx}：全部{total_count}组TTS生成成功，成功率100%")
            print(f"\n  ✅ 全部完成！共{success_count}个音频片段（无失败）")
        
        # Step 2: 插入静音并拼接
        print(f"\n  🔗 插入静音并拼接音频...")
        audio_files = []
        
        for i, audio in enumerate(group_audios, 1):
            audio_files.append(audio)
            
            # 🔥 组间插入600ms静音（更自然的停顿）
            if i < len(group_audios):
                silence_file = os.path.join(temp_dir, f"silence_{segment_idx}_{i}.mp3")
                self._create_silence(0.6, silence_file)  # 600ms停顿（更自然）
                audio_files.append(silence_file)
        
        # 拼接所有音频片段（TTS音频 + 静音）
        final_audio = os.path.join(temp_dir, f"segment_{segment_idx}_final.mp3")
        self._concatenate_audio_files(audio_files, final_audio)
        
        print(f"  ✅ 片段{segment_idx}音频已生成（{len(groups)}组 + {len(groups)-1}次停顿）")
        return final_audio
    
    async def _generate_audio_for_subtitles(
        self,
        subtitles: List[Dict[str, Any]],
        video_id: str,
        video_dir: str
    ) -> str:
        """
        为字幕列表生成TTS音频
        
        🔥 核心逻辑：按照完整句子切分，而不是按照字幕条目切分
        - 合并连续字幕，直到遇到句子结束标点（。！？）
        - 一句话即使跨越多条字幕，也连贯播报
        - 只在句子结束处自然停顿
        
        Args:
            subtitles: 重映射后的字幕列表 [{start, end, text}, ...]
            video_id: 视频ID
            video_dir: 视频目录
            
        Returns:
            生成的音频文件路径
        """
        print(f"\n🎙️  为 {len(subtitles)} 条字幕生成TTS音频...")
        print(f"   📝 按照完整句子切分（。！？），保持语义连贯")
        
        # 🔥 第一步：合并字幕为完整句子
        sentences = self._merge_subtitles_into_sentences(subtitles)
        print(f"   ✅ 合并为 {len(sentences)} 个完整句子")
        
        # 创建临时目录
        temp_dir = tempfile.mkdtemp(prefix="tts_")
        audio_files = []
        
        try:
            last_end_time = 0.0  # 🔥 记录上一个句子的结束时间
            
            for i, sentence in enumerate(sentences, 1):
                start_time = sentence['start']
                end_time = sentence['end']
                text = sentence['text']
                duration = end_time - start_time
                
                # 🔥 计算需要插入的静音时长（句子之间的间隔）
                silence_duration = start_time - last_end_time
                
                if i <= 5 or i > len(sentences) - 5:
                    if silence_duration > 0.1:
                        print(f"   {i}/{len(sentences)}: [静音{silence_duration:.1f}s] + [{start_time:.1f}s-{end_time:.1f}s] ({duration:.1f}s) {text[:40]}...")
                    else:
                        print(f"   {i}/{len(sentences)}: [{start_time:.1f}s-{end_time:.1f}s] ({duration:.1f}s) {text[:40]}...")
                elif i == 6:
                    print(f"   ...")
                
                try:
                    # 🔥 如果需要，先插入静音（句子之间的停顿）
                    if silence_duration > 0.1:  # 超过0.1秒才插入静音
                        silence_file = os.path.join(temp_dir, f"silence_before_{i}.mp3")
                        self._create_silence(silence_duration, silence_file)
                        audio_files.append(silence_file)
                    
                    # 🔥 生成完整句子的TTS音频（使用SSML在逗号处插入轻微停顿）
                    audio_file = self._synthesize_sentence_with_ssml(text, temp_dir, i)
                    audio_files.append(audio_file)
                    
                    # 更新last_end_time
                    last_end_time = end_time
                    
                except Exception as e:
                    logger.warning(f"字幕{i}生成失败，跳过: {e}")
                    continue
            
            # 拼接所有音频片段
            print(f"\n🔗 拼接 {len(audio_files)} 个音频片段...")
            output_file = os.path.join(video_dir, f"{video_id}_tts_audio.mp3")
            self._concatenate_audio_files(audio_files, output_file)
            
            # 获取音频时长
            duration = self._get_audio_duration(output_file)
            
            print(f"✅ TTS音频已保存: {output_file}")
            print(f"   总时长: {duration:.1f}秒")
            
            return output_file
            
        finally:
            # 清理临时文件
            import shutil
            try:
                shutil.rmtree(temp_dir)
            except:
                pass
    
    def _synthesize_text(self, text: str, temp_dir: str, index: int) -> str:
        """
        合成单条文本的音频（使用TTS原生参数，不用FFmpeg调速）
        
        Args:
            text: 文本内容
            temp_dir: 临时目录
            index: 索引
            
        Returns:
            音频文件路径
        """
        try:
            # 调用腾讯云TTS
            req = models.TextToVoiceRequest()
            req.Text = text
            req.SessionId = f"session_{int(time.time()*1000)}_{index}"
            req.ModelType = 1  # 🔥 超自然大模型
            req.VoiceType = 502004  # 智小满（营销女声）
            req.Speed = 0  # 🔥 语速稍慢（-2到6，支持浮点数）
            req.SampleRate = 24000
            req.Codec = "mp3"
            req.Volume = 0  # 正常音量
            req.PrimaryLanguage = 1  # 中文
            req.EnableSubtitle = False
            
            resp = self.client.TextToVoice(req)
            
            # 将Base64音频数据解码并保存
            import base64
            audio_data = base64.b64decode(resp.Audio)
            
            temp_audio_file = os.path.join(temp_dir, f"tts_{index}.mp3")
            with open(temp_audio_file, 'wb') as f:
                f.write(audio_data)
            
            # 🔥 直接返回TTS原生音频，绝不使用FFmpeg调速！
            return temp_audio_file
            
        except TencentCloudSDKException as e:
            logger.error(f"腾讯云TTS错误: {e}")
            raise
    
    def _get_audio_duration(self, audio_file: str) -> float:
        """获取音频时长"""
        cmd = [
            'ffprobe', '-v', 'error',
            '-show_entries', 'format=duration',
            '-of', 'default=noprint_wrappers=1:nokey=1',
            audio_file
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        return float(result.stdout.strip())
    
    def _create_silence(self, duration: float, output_file: str):
        """创建静音音频（用于对齐时间轴）"""
        cmd = [
            'ffmpeg', '-y', '-f', 'lavfi',
            '-i', f'anullsrc=r=24000:cl=mono',
            '-t', str(duration),
            '-c:a', 'libmp3lame',
            output_file
        ]
        subprocess.run(cmd, capture_output=True, check=True)
    
    def _concatenate_audio_files(self, audio_files: List[str], output_file: str):
        """拼接音频文件"""
        # 创建文件列表
        concat_list_file = output_file + '.txt'
        with open(concat_list_file, 'w') as f:
            for audio_file in audio_files:
                f.write(f"file '{audio_file}'\n")
        
        # 使用FFmpeg拼接
        cmd = [
            'ffmpeg', '-y', '-f', 'concat',
            '-safe', '0', '-i', concat_list_file,
            '-c', 'copy', output_file
        ]
        subprocess.run(cmd, capture_output=True, check=True)
        
        # 删除临时文件列表
        os.remove(concat_list_file)
    
    def _merge_subtitles_into_sentences(self, subtitles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        将字幕合并为完整语义句子
        
        🔥 核心逻辑：
        1. 只在句号、感叹号、问号处结束句子
        2. 逗号、顿号、分号等都不结束句子（在SSML中处理停顿）
        3. 一句话即使跨越多条字幕，也保持完整
        
        例如：
        字幕1: "在本视频中，我将通过快速教程"
        字幕2: "向大家展示如何创建聊天机器人。"
        → 合并为1句："在本视频中，我将通过快速教程向大家展示如何创建聊天机器人。"
           （逗号处用SSML插入停顿，但不断开句子）
        
        Args:
            subtitles: 原始字幕列表 [{start, end, text}, ...]
            
        Returns:
            句子列表 [{start, end, text}, ...]
        """
        if not subtitles:
            return []
        
        sentences = []
        current_sentence = {
            'start': subtitles[0]['start'],
            'end': subtitles[0]['end'],
            'text': subtitles[0]['text']
        }
        
        # 🔥 只有这些标点才结束句子
        sentence_end_punctuation = ['。', '！', '？', '.', '!', '?']
        
        for i in range(1, len(subtitles)):
            subtitle = subtitles[i]
            
            # 检查当前累积的句子是否以结束标点结尾
            if any(current_sentence['text'].rstrip().endswith(p) for p in sentence_end_punctuation):
                # 🔥 句子结束，保存
                sentences.append(current_sentence)
                
                # 开始新句子
                current_sentence = {
                    'start': subtitle['start'],
                    'end': subtitle['end'],
                    'text': subtitle['text']
                }
            else:
                # 🔥 继续累积当前句子（即使跨越多条字幕）
                current_sentence['end'] = subtitle['end']
                # 直接拼接，不添加空格
                current_sentence['text'] += subtitle['text']
        
        # 最后一个句子
        if current_sentence['text']:
            sentences.append(current_sentence)
        
        # ✅ 保持自然句子完整，不强行拆分
        # 对于超长句子，使用长文本API处理
        return sentences
    
    def _split_long_sentence(self, sentence: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        拆分过长的句子
        
        在分号、冒号等次要停顿处拆分，保持语义相对完整
        
        Args:
            sentence: 长句子 {start, end, text}
            
        Returns:
            拆分后的句子列表
        """
        text = sentence['text']
        start_time = sentence['start']
        end_time = sentence['end']
        total_duration = end_time - start_time
        
        # 🔥 在分号、冒号处拆分
        split_punctuation = ['；', '：', ';', ':']
        
        # 找到所有分号/冒号的位置
        split_points = []
        for i, char in enumerate(text):
            if char in split_punctuation:
                split_points.append(i + 1)  # 在标点后拆分
        
        if not split_points:
            # 没有分号/冒号，只能按长度硬切
            return [sentence]
        
        # 按split_points拆分文本
        sub_sentences = []
        prev_pos = 0
        for i, pos in enumerate(split_points):
            sub_text = text[prev_pos:pos]
            if sub_text:
                # 按比例分配时间
                char_ratio_start = prev_pos / len(text)
                char_ratio_end = pos / len(text)
                sub_start = start_time + total_duration * char_ratio_start
                sub_end = start_time + total_duration * char_ratio_end
                
                sub_sentences.append({
                    'start': sub_start,
                    'end': sub_end,
                    'text': sub_text
                })
            prev_pos = pos
        
        # 最后一段
        if prev_pos < len(text):
            sub_text = text[prev_pos:]
            char_ratio_start = prev_pos / len(text)
            sub_start = start_time + total_duration * char_ratio_start
            
            sub_sentences.append({
                'start': sub_start,
                'end': end_time,
                'text': sub_text
            })
        
        return sub_sentences if sub_sentences else [sentence]
    
    def _synthesize_sentence_with_ssml(self, text: str, temp_dir: str, index: int) -> str:
        """
        为完整句子生成TTS音频
        
        🔥 核心逻辑（按用户要求）：
        1. 保持句子完整，不强行拆分
        2. 短文本（<300字符）→ 使用短文本API（实时）+ SSML停顿
        3. 长文本（>=300字符）→ 使用长文本API（异步）+ 普通文本
        
        Args:
            text: 完整句子文本
            temp_dir: 临时目录
            index: 索引
            
        Returns:
            生成的音频文件路径
        """
        # 🔥 根据文本长度选择API
        if len(text) < 300:
            # 使用短文本API + SSML
            return self._synthesize_short_text(text, temp_dir, index)
        else:
            # 使用长文本API（异步）
            logger.info(f"句子{index}长度{len(text)}字符，使用长文本API")
            return self._synthesize_long_text(text, temp_dir, index)
    
    def _synthesize_short_text(self, text: str, temp_dir: str, index: int) -> str:
        """使用短文本API（实时）生成音频"""
        import time
        start_time = time.time()
        
        # 🔥 暂时不使用SSML（用户反馈：SSML后效果太机械，原始更自然）
        # ssml_text = self._build_sentence_ssml(text)
        # self._check_quota(ssml_text, is_long_text=False)
        
        # 🔥 直接使用原始文本
        self._check_quota(text, is_long_text=False)        
        try:
            from tencentcloud.tts.v20190823 import models
            
            req = models.TextToVoiceRequest()
            req.Text = text  # 直接用原始文本
            req.SessionId = f"sentence_{index}"
            req.ModelType = 1  # 超自然大模型
            req.VoiceType = 502004  # 智小满（营销女声）
            req.Speed = 0  # 语速稍慢
            req.SampleRate = 24000
            req.Codec = "mp3"
            req.Volume = 0  # 正常音量
            req.PrimaryLanguage = 1  # 中文
            req.EnableSubtitle = False
            
            resp = self.client.TextToVoice(req)
            
            # 保存音频
            import base64
            audio_data = base64.b64decode(resp.Audio)
            
            temp_audio_file = os.path.join(temp_dir, f"sentence_{index}.mp3")
            with open(temp_audio_file, 'wb') as f:
                f.write(audio_data)
            
            # 🔥 记录使用量（成功）
            duration = time.time() - start_time
            self._record_usage(text, is_long_text=False, success=True, duration=duration)
            
            return temp_audio_file
            
        except Exception as e:
            # 🔥 记录使用量（失败）
            duration = time.time() - start_time
            self._record_usage(text, is_long_text=False, success=False, duration=duration)
            
            logger.error(f"短文本TTS生成失败: {e}")
            raise
    
    def _submit_tts_task_only(self, text: str) -> str:
        """
        只提交TTS任务，立即返回task_id（不等待完成）
        用于并行提交多个任务
        """
        from tencentcloud.tts.v20190823 import models
        
        # 检查限额
        self._check_quota(text, is_long_text=True)
        
        # 创建长文本TTS任务
        req = models.CreateTtsTaskRequest()
        req.Text = text
        req.VoiceType = 601003
        req.Codec = "mp3"
        req.Volume = 0
        req.Speed = 0
        req.ModelType = 1
        req.SampleRate = 16000
        req.PrimaryLanguage = 1
        req.ProjectId = 0
        req.EnableSubtitle = False
        
        # 提交任务
        resp = self.client.CreateTtsTask(req)
        task_id = resp.Data.TaskId
        
        logger.info(f"✅ TTS任务已提交: {task_id} ({len(text)}字符)")
        return task_id
    
    def _poll_multiple_tasks_parallel(self, task_infos: List[tuple], temp_dir: str) -> List[str]:
        """
        并行轮询多个TTS任务，直到全部完成
        
        Args:
            task_infos: [(task_id, text, index), ...]
            temp_dir: 临时目录
            
        Returns:
            按原顺序返回的音频文件路径列表
        """
        import time
        import requests
        from tencentcloud.tts.v20190823 import models
        
        # 任务状态跟踪
        pending_tasks = {task_id: {"text": text, "index": index, "audio_file": None} 
                        for task_id, text, index in task_infos}
        
        max_wait = 600  # 最长10分钟
        check_interval = 2  # 每2秒检查一次（并行轮询可以更频繁）
        elapsed = 0
        start_time = time.time()
        
        print(f"    开始并行轮询 {len(pending_tasks)} 个任务...")
        
        while pending_tasks and elapsed < max_wait:
            time.sleep(check_interval)
            elapsed = time.time() - start_time
            
            # 并行检查所有未完成的任务
            for task_id in list(pending_tasks.keys()):
                try:
                    status_req = models.DescribeTtsTaskStatusRequest()
                    status_req.TaskId = task_id
                    status_resp = self.client.DescribeTtsTaskStatus(status_req)
                    status = status_resp.Data.Status
                    
                    if status == 2:  # 成功
                        # 下载音频
                        audio_url = status_resp.Data.ResultUrl
                        audio_response = requests.get(audio_url, timeout=30)
                        audio_response.raise_for_status()
                        
                        index = pending_tasks[task_id]["index"]
                        audio_file = os.path.join(temp_dir, f"sentence_{index}_long.mp3")
                        with open(audio_file, 'wb') as f:
                            f.write(audio_response.content)
                        
                        pending_tasks[task_id]["audio_file"] = audio_file
                        
                        print(f"    ✅ [{len([t for t in pending_tasks.values() if t['audio_file']])}/{len(task_infos)}] 任务完成: {task_id[:16]}... ({elapsed:.0f}s)")
                        
                        # 记录使用量
                        text = pending_tasks[task_id]["text"]
                        self._record_usage(text, is_long_text=True, success=True, duration=elapsed)
                        
                        # 从待处理列表中移除
                        del pending_tasks[task_id]
                        
                    elif status == 3:  # 失败
                        logger.error(f"❌ 任务失败: {task_id}")
                        # 记录失败
                        text = pending_tasks[task_id]["text"]
                        self._record_usage(text, is_long_text=True, success=False, duration=elapsed)
                        del pending_tasks[task_id]
                        
                except Exception as e:
                    logger.warning(f"查询任务状态失败: {task_id} - {e}")
                    continue
            
            # 每10秒打印一次进度
            if int(elapsed) % 10 == 0 and elapsed > 0:
                completed = len(task_infos) - len(pending_tasks)
                print(f"    ⏳ 进度: {completed}/{len(task_infos)} 已完成 ({elapsed:.0f}s)")
        
        # 超时检查
        if pending_tasks:
            logger.error(f"❌ 超时：{len(pending_tasks)}个任务未完成")
            raise TimeoutError(f"{len(pending_tasks)}个TTS任务超时")
        
        # 按原顺序返回音频文件
        result_dict = {}
        for task_id, text, index in task_infos:
            result_dict[index] = None
        
        for task_id, text, index in task_infos:
            result_dict[index] = os.path.join(temp_dir, f"sentence_{index}_long.mp3")
        
        print(f"    🎉 全部完成！总耗时: {elapsed:.0f}秒")
        return list(result_dict.values())
    
    def _synthesize_long_text(self, text: str, temp_dir: str, index: int) -> str:
        """使用长文本API（异步）生成音频"""
        import time
        start_time = time.time()
        
        try:
            from tencentcloud.tts.v20190823 import models
            
            # 🔥 暂时不使用SSML（用户反馈：SSML后效果太机械，原始更自然）
            # ssml_text = self._build_sentence_ssml(text)
            # self._check_quota(ssml_text, is_long_text=True)
            
            # 🔥 直接使用原始文本（更自然、更有语气）
            self._check_quota(text, is_long_text=True)
            
            # 🔥 创建长文本TTS任务（严格按照官方文档：https://cloud.tencent.com/document/api/1073/57373）
            req = models.CreateTtsTaskRequest()
            req.Text = text  # 直接用原始文本（不加SSML标签）
            
            # 基础参数（按官方文档示例）
            # 🔥 关键：长文本API必须使用"长文本语音合成音色列表"中的音色
            # 参考：https://cloud.tencent.com/document/product/1073/92668
            req.VoiceType = 601003  # 爱小荷（阅读女声，大模型音色，支持长文本）
            req.Codec = "mp3"  # 音频格式：mp3/wav/pcm
            req.Volume = 0  # 音量：[-10, 10]，0为正常
            req.Speed = 0  # 语速：[-2, 6]，0为正常（1.0倍速）
            
            # 高级参数（官方文档支持）
            req.ModelType = 1  # 模型类型：1-默认模型
            req.SampleRate = 16000  # 采样率：16000(16k) 或 8000(8k)
            req.PrimaryLanguage = 1  # 主语言：1-中文，2-英文，3-日文
            req.ProjectId = 0  # 项目ID（默认0）
            req.EnableSubtitle = False  # 不需要TTS时间戳（我们已有原视频字幕时间戳）
            
            logger.info(f"长文本TTS: 原文{len(text)}字符（不使用SSML）")
            logger.info(f"  参数: VoiceType=601003, ModelType=1, Speed=0, SampleRate=16000, PrimaryLanguage=1")
            
            # 提交任务
            resp = self.client.CreateTtsTask(req)
            task_id = resp.Data.TaskId
            
            # 🔥 根据文本长度动态计算超时时间
            # 基础时间: 120秒
            # 每100字符增加: 10秒
            # 最小: 120秒, 最大: 600秒（10分钟）
            base_timeout = 120
            text_length_timeout = (len(text) // 100) * 10
            max_wait = min(base_timeout + text_length_timeout, 600)
            
            check_interval = 3  # 每3秒检查一次（降低轮询频率）
            elapsed = 0
            
            logger.info(f"✅ 长文本TTS任务已提交: {task_id}")
            logger.info(f"   文本长度: {len(text)}字符")
            logger.info(f"   预计等待: {max_wait}秒（最长）")
            logger.info(f"   轮询间隔: {check_interval}秒")
            print(f"   ⏳ 异步任务处理中，请耐心等待...")
            
            # 🔥 异步轮询任务状态（阻塞等待直到成功或超时）
            check_count = 0
            while elapsed < max_wait:
                time.sleep(check_interval)
                elapsed += check_interval
                check_count += 1
                
                try:
                    status_req = models.DescribeTtsTaskStatusRequest()
                    status_req.TaskId = task_id
                    
                    status_resp = self.client.DescribeTtsTaskStatus(status_req)
                    status = status_resp.Data.Status
                    
                    # 状态码说明：
                    # 0: 任务等待
                    # 1: 任务执行中
                    # 2: 任务成功
                    # 3: 任务失败
                    
                    if status == 2:  # ✅ 成功
                        # 下载音频
                        import requests
                        audio_url = status_resp.Data.ResultUrl
                        logger.info(f"   ✅ 任务完成，下载音频: {audio_url}")
                        
                        # 下载音频文件
                        audio_response = requests.get(audio_url, timeout=30)
                        audio_response.raise_for_status()
                        
                        temp_audio_file = os.path.join(temp_dir, f"sentence_{index}_long.mp3")
                        with open(temp_audio_file, 'wb') as f:
                            f.write(audio_response.content)
                        
                        logger.info(f"   ✅ 长文本TTS完成: {task_id} (耗时{elapsed}秒)")
                        print(f"   ✅ 完成！耗时{elapsed}秒")
                        
                        # 🔥 记录使用量（成功）
                        duration = time.time() - start_time
                        self._record_usage(text, is_long_text=True, success=True, duration=duration)
                        
                        return temp_audio_file
                        
                    elif status == 3:  # ❌ 失败
                        error_msg = status_resp.Data.ErrorMsg if hasattr(status_resp.Data, 'ErrorMsg') else '未知错误'
                        raise Exception(f"长文本TTS任务失败: {error_msg}")
                    
                    else:  # ⏳ 等待中或执行中
                        status_text = {0: '等待', 1: '执行中'}.get(status, f'未知状态{status}')
                        if check_count % 5 == 0:  # 每15秒打印一次进度
                            logger.info(f"   ⏳ 任务状态: {status_text} (已等待{elapsed}秒/{max_wait}秒)")
                            print(f"   ⏳ {status_text}... ({elapsed}s/{max_wait}s)")
                    
                except Exception as poll_error:
                    logger.warning(f"   ⚠️  轮询失败（第{check_count}次）: {poll_error}")
                    # 继续轮询，不要因为单次失败就中断
                    continue
            
            # ⏱️ 超时
            raise Exception(f"长文本TTS任务超时（{max_wait}秒）: {task_id}")
            
        except Exception as e:
            # 🔥 记录使用量（失败）
            duration = time.time() - start_time
            self._record_usage(text, is_long_text=True, success=False, duration=duration)
            
            logger.error(f"长文本TTS生成失败: {e}")
            raise
    
    def _build_sentence_ssml(self, text: str) -> str:
        """
        为长文本构建符合腾讯云要求的SSML
        
        🔥 核心逻辑（最终正确版）：
        - 按**所有标点符号和空格**（、，。！？ ）分割成小段
        - **每个小段独立一个<speak>标签**
        - 每个小段不超过140字
        
        🔥 停顿策略（严格区分，符合自然语速）：
        - 顿号（、）→ 300ms（短停顿）
        - 逗号（，）→ 600ms（中等停顿）
        - 空格（ ）→ 600ms（中等停顿，语义中断）
        - 句号/问号/感叹号（。？！）→ 1000ms（长停顿）
        
        示例：
        输入："这是第一部分，这是第二部分 这里有空格的部分。"
        输出：
        <speak>这是第一部分，<break time="600ms"/></speak>
        <speak>这是第二部分 <break time="600ms"/></speak>
        <speak>这里有空格的部分。<break time="1000ms"/></speak>
        
        Args:
            text: 原始文本
            
        Returns:
            SSML文本
        """
        import re
        
        # 1. 按所有标点符号和空格分割（保留分隔符）
        # 🔥 关键：空格也是语义中断点！
        parts = re.split(r'([、，,。！？.!?\s])', text)
        
        # 2. 合并内容和标点
        segments = []
        for i in range(0, len(parts), 2):
            if i < len(parts):
                content = parts[i].strip() if parts[i] else ''
                punct = parts[i+1] if i+1 < len(parts) else ''
                if content or punct:  # 跳过空段
                    segments.append((content, punct))
        
        # 3. 构建SSML（每个小段独立一个<speak>）
        ssml_parts = []
        
        for content, punct in segments:
            segment_text = content + punct
            
            # 🔥 特殊情况：如果小段超过140字 → 不加SSML
            if len(segment_text) > 140:
                logger.warning(f"⚠️  发现超长小段（{len(segment_text)}字），不添加SSML")
                logger.warning(f"   内容: {segment_text[:50]}...")
                ssml_parts.append(segment_text)  # 直接用原文
                continue
            
            # 正常情况：每个小段独立一个<speak>标签
            if punct == '、':
                # 顿号 - 300ms（短停顿）
                ssml_parts.append(f'<speak>{content}、<break time="300ms"/></speak>')
            elif punct in ['，', ',']:
                # 逗号 - 600ms（中等停顿）
                ssml_parts.append(f'<speak>{content}{punct}<break time="600ms"/></speak>')
            elif punct in [' ', '\t', '\n']:
                # 🔥 空格/制表符/换行符 - 600ms（和逗号一样，语义中断）
                if content:  # 只有content不为空时才添加（避免连续空格）
                    ssml_parts.append(f'<speak>{content} <break time="600ms"/></speak>')
            elif punct in ['。', '！', '？', '.', '!', '?']:
                # 句号/问号/感叹号 - 1000ms（长停顿）
                ssml_parts.append(f'<speak>{content}{punct}<break time="1000ms"/></speak>')
            else:
                # 其他情况（没有标点，一般不会出现）
                if content:  # 避免空内容
                    ssml_parts.append(f'<speak>{segment_text}</speak>')
        
        return ''.join(ssml_parts)
    
    # ==================== 🛡️ 安全限额管理 ====================
    
    def _init_usage_tracker(self):
        """初始化使用量追踪器"""
        import json
        from datetime import datetime
        
        self.usage_file = "data/tts_usage.json"
        os.makedirs(os.path.dirname(self.usage_file), exist_ok=True)
        
        # 加载历史使用量
        if os.path.exists(self.usage_file):
            try:
                with open(self.usage_file, 'r', encoding='utf-8') as f:
                    self.usage_data = json.load(f)
            except Exception as e:
                logger.warning(f"加载使用量记录失败，重新初始化: {e}")
                self.usage_data = {}
        else:
            self.usage_data = {}
        
        # 获取今天的日期
        self.today = datetime.now().strftime("%Y-%m-%d")
        
        # 如果是新的一天，重置计数
        if self.usage_data.get('date') != self.today:
            logger.info(f"🔄 新的一天，重置使用量计数")
            self.usage_data = {
                'date': self.today,
                'total_calls': 0,
                'total_chars': 0,
                'short_text_calls': 0,
                'long_text_calls': 0,
                'details': []
            }
            self._save_usage()
        
        logger.info(f"📊 今日使用量: {self.usage_data['total_calls']}次调用, {self.usage_data['total_chars']}字符")
    
    def _check_quota(self, text: str, is_long_text: bool = False) -> bool:
        """
        检查是否超过限额
        
        Args:
            text: 要合成的文本
            is_long_text: 是否为长文本API
            
        Returns:
            是否允许调用
            
        Raises:
            Exception: 超过限额时抛出异常
        """
        text_length = len(text)
        
        # 🔥 检查1: 单次文本长度
        if text_length > self.quota_config['max_text_length']:
            raise Exception(
                f"🚫 单次文本长度超限！\n"
                f"   当前: {text_length}字符\n"
                f"   限制: {self.quota_config['max_text_length']}字符\n"
                f"   建议: 将文本拆分为多个段落"
            )
        
        # 🔥 检查2: 每日调用次数
        if self.usage_data['total_calls'] >= self.quota_config['daily_max_calls']:
            raise Exception(
                f"🚫 每日调用次数已达上限！\n"
                f"   今日已用: {self.usage_data['total_calls']}次\n"
                f"   每日限额: {self.quota_config['daily_max_calls']}次\n"
                f"   明日重置: 00:00"
            )
        
        # 🔥 检查3: 每日字符数
        if self.usage_data['total_chars'] + text_length > self.quota_config['daily_max_chars']:
            raise Exception(
                f"🚫 每日字符数已达上限！\n"
                f"   今日已用: {self.usage_data['total_chars']}字符\n"
                f"   本次需要: {text_length}字符\n"
                f"   每日限额: {self.quota_config['daily_max_chars']}字符\n"
                f"   明日重置: 00:00"
            )
        
        # ⚠️ 软告警: 接近限额
        if self.usage_data['total_calls'] >= self.quota_config['warning_calls']:
            logger.warning(
                f"⚠️  告警: 调用次数接近上限！\n"
                f"   已用: {self.usage_data['total_calls']}/{self.quota_config['daily_max_calls']}次"
            )
            print(f"⚠️  告警: 今日调用次数 {self.usage_data['total_calls']}/{self.quota_config['daily_max_calls']}")
        
        if self.usage_data['total_chars'] >= self.quota_config['warning_chars']:
            logger.warning(
                f"⚠️  告警: 字符数接近上限！\n"
                f"   已用: {self.usage_data['total_chars']}/{self.quota_config['daily_max_chars']}字符"
            )
            print(f"⚠️  告警: 今日字符数 {self.usage_data['total_chars']}/{self.quota_config['daily_max_chars']}")
        
        return True
    
    def _record_usage(self, text: str, is_long_text: bool, success: bool, duration: float = 0):
        """
        记录使用量
        
        Args:
            text: 合成的文本
            is_long_text: 是否为长文本API
            success: 是否成功
            duration: 耗时（秒）
        """
        import json
        from datetime import datetime
        
        text_length = len(text)
        
        # 更新计数
        self.usage_data['total_calls'] += 1
        self.usage_data['total_chars'] += text_length
        
        if is_long_text:
            self.usage_data['long_text_calls'] = self.usage_data.get('long_text_calls', 0) + 1
        else:
            self.usage_data['short_text_calls'] = self.usage_data.get('short_text_calls', 0) + 1
        
        # 记录详情
        detail = {
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'type': 'long_text' if is_long_text else 'short_text',
            'text_length': text_length,
            'success': success,
            'duration': round(duration, 2)
        }
        
        if 'details' not in self.usage_data:
            self.usage_data['details'] = []
        
        self.usage_data['details'].append(detail)
        
        # 只保留最近100条记录
        if len(self.usage_data['details']) > 100:
            self.usage_data['details'] = self.usage_data['details'][-100:]
        
        # 保存到文件
        self._save_usage()
        
        # 打印实时统计
        logger.info(
            f"📊 使用量更新: "
            f"今日 {self.usage_data['total_calls']}/{self.quota_config['daily_max_calls']}次, "
            f"{self.usage_data['total_chars']}/{self.quota_config['daily_max_chars']}字符"
        )
    
    def _save_usage(self):
        """保存使用量到文件"""
        import json
        try:
            with open(self.usage_file, 'w', encoding='utf-8') as f:
                json.dump(self.usage_data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存使用量记录失败: {e}")


# 🔥 LangGraph Agent函数（符合workflow规范）
def tts_aligned_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    TTS Aligned Agent的同步包装函数
    
    用于LangGraph workflow集成
    """
    import asyncio
    
    # 创建agent实例
    agent = TTSAlignedAgent()
    
    # 执行异步任务
    loop = asyncio.get_event_loop()
    result_state = loop.run_until_complete(agent.execute(state))
    
    return result_state

