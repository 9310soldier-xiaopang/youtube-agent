"""
Summary Agent - 短视频脚本生成Agent（重构版）

🎯 核心职责：
1. 识别关键片段（带时间戳）- 基于字幕语义分析
2. 生成口语化解说词 - 适合AI配音的脚本
3. 生成同步字幕文本 - 与解说词对应
4. 生成发布元数据 - 标题、标签、简介

📊 输出格式：
{
    "content_analysis": {...},      # 片段识别结果
    "narration_script": {...},      # 解说词脚本
    "subtitles": [...],             # 字幕文本
    "metadata": {...}               # 发布元数据
}

🔗 与其他Agent的关系：
- 输入：Translation Agent的中文文章 + 原始VTT字幕（带时间戳）
- 输出：提供给Video Edit Agent（剪辑指导）、TTS Agent（配音文本）、Social Copy Agent（元数据）
"""

import os
import re
import json
import logging
from typing import Dict, Any, List, Tuple
from openai import OpenAI
import yaml

logger = logging.getLogger(__name__)


class SummaryAgent:
    """短视频脚本生成Agent"""
    
    def __init__(self, api_key: str, base_url: str = "https://api.deepseek.com"):
        """
        初始化Summary Agent
        
        Args:
            api_key: DeepSeek API密钥
            base_url: API基础URL
        """
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        logger.info("[Summary Agent] DeepSeek客户端初始化成功")
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行短视频脚本生成
        
        Args:
            state: 当前状态
            
        Returns:
            更新后的状态（包含summary数据）
        """
        logger.info("[Summary Agent] 开始生成短视频脚本...")
        
        selected_videos = state.get("selected_videos", [])
        
        if not selected_videos:
            logger.warning("[Summary Agent] 没有选中的视频")
            state["logs"].append("[Summary Agent] 没有选中的视频，跳过")
            return state
        
        print(f"\n[Summary Agent] 准备生成 {len(selected_videos)} 个视频的脚本...")
        
        success_count = 0
        failed_count = 0
        
        for i, video in enumerate(selected_videos, 1):
            video_id = video["video_id"]
            title = video["title"]
            
            print(f"\n{'='*80}")
            print(f"[{i}/{len(selected_videos)}] 生成脚本: {title[:60]}")
            print(f"视频ID: {video_id}")
            print(f"{'='*80}")
            
            try:
                # 生成完整脚本
                summary_data = await self._generate_video_script(video)
                
                # 保存到文件
                self._save_summary(video_id, summary_data)
                
                # 更新state
                video["summary"] = summary_data
                
                success_count += 1
                logger.info(f"[Summary Agent] 成功: {video_id}")
                print(f"✅ 脚本生成成功")
                print(f"   - 识别了 {len(summary_data['content_analysis']['key_segments'])} 个关键片段")
                print(f"   - 总时长: {summary_data['content_analysis']['total_selected_duration']}秒")
                
            except Exception as e:
                failed_count += 1
                error_msg = f"[Summary Agent] 生成失败 ({video_id}): {str(e)}"
                logger.error(error_msg)
                print(f"❌ {error_msg}")
                
                if "error_messages" not in state:
                    state["error_messages"] = []
                state["error_messages"].append(error_msg)
        
        summary_text = f"[Summary Agent] 完成: 成功{success_count}个, 失败{failed_count}个"
        state["logs"].append(summary_text)
        logger.info(summary_text)
        print(f"\n✅ {summary_text}")
        
        return state
    
    async def _generate_video_script(self, video: Dict[str, Any]) -> Dict[str, Any]:
        """
        🔥 新版：只识别关键片段，不生成解说词和字幕
        
        字幕会由Video Edit Agent从中文VTT裁剪并重映射时间戳
        
        Args:
            video: 视频信息
            
        Returns:
            脚本数据（只包含key_segments）
        """
        video_id = video["video_id"]
        title = video["title"]
        
        # 1. 读取中文VTT字幕（包含时间戳和翻译后的文本）
        chinese_vtt_file = video.get("chinese_subtitle_file")
        if not chinese_vtt_file or not os.path.exists(chinese_vtt_file):
            raise FileNotFoundError(f"中文VTT文件不存在: {chinese_vtt_file}")
        
        chinese_vtt_entries = self._parse_chinese_vtt(chinese_vtt_file)
        print(f"📖 读取中文VTT: {len(chinese_vtt_entries)} 条字幕")
        
        # 提取完整文本（作为内容分析的输入）
        chinese_text = '\n'.join([entry['text'] for entry in chinese_vtt_entries])
        
        # 2. 使用DeepSeek分析关键片段（基于中文VTT的时间戳）
        print("📊 分析关键片段（基于中文VTT时间戳）...")
        key_segments = await self._identify_key_segments(
            title=title,
            chinese_text=chinese_text,
            vtt_segments=chinese_vtt_entries
        )
        
        # 3. 生成元数据（用于发布）
        print("🏷️  生成元数据...")
        metadata = await self._generate_metadata(
            title=title,
            chinese_text=chinese_text,
            key_segments=key_segments
        )
        
        # 组装输出（只包含segments和metadata）
        return {
            "video_id": video_id,
            "title": title,
            "content_analysis": {
                "main_topics": metadata["tags"][:4],
                "key_segments": key_segments,
                "total_selected_duration": sum(seg["duration_seconds"] for seg in key_segments)
            },
            "metadata": metadata
        }
    
    def _parse_chinese_vtt(self, vtt_file: str) -> List[Dict[str, Any]]:
        """
        解析中文VTT文件，提取时间戳和文本
        
        Args:
            vtt_file: 中文VTT文件路径
            
        Returns:
            字幕列表，每条包含 {start_time, end_time, text, start_seconds, end_seconds}
        """
        with open(vtt_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        entries = []
        lines = content.split('\n')
        i = 0
        
        while i < len(lines):
            line = lines[i].strip()
            
            # 查找时间轴行（包含 -->）
            if '-->' in line:
                # 提取时间戳
                time_parts = line.split('-->')
                start_time_str = time_parts[0].strip()
                end_time_str = time_parts[1].strip()
                
                # 转换为秒数
                start_seconds = self._vtt_time_to_seconds(start_time_str)
                end_seconds = self._vtt_time_to_seconds(end_time_str)
                
                # 提取文本（下一行）
                i += 1
                text_lines = []
                while i < len(lines) and lines[i].strip():
                    text = lines[i].strip()
                    if text:
                        text_lines.append(text)
                    i += 1
                
                if text_lines:
                    entries.append({
                        'start_time': start_time_str,
                        'end_time': end_time_str,
                        'start_seconds': start_seconds,
                        'end_seconds': end_seconds,
                        'text': ' '.join(text_lines)
                    })
            
            i += 1
        
        return entries
    
    def _vtt_time_to_seconds(self, time_str: str) -> float:
        """
        将VTT时间格式转换为秒数
        
        Args:
            time_str: VTT时间字符串 (HH:MM:SS.mmm 或 MM:SS.mmm)
            
        Returns:
            秒数
        """
        # 去除可能的位置信息（如 "align:start position:0%"）
        time_str = time_str.split()[0]
        
        parts = time_str.split(':')
        if len(parts) == 3:
            # HH:MM:SS.mmm
            hours, minutes, seconds = parts
            return int(hours) * 3600 + int(minutes) * 60 + float(seconds)
        elif len(parts) == 2:
            # MM:SS.mmm
            minutes, seconds = parts
            return int(minutes) * 60 + float(seconds)
        else:
            return float(time_str)
    
    def _load_translated_text(self, video: Dict[str, Any]) -> str:
        """
        加载翻译后的中文文章
        
        Args:
            video: 视频信息
            
        Returns:
            中文文章内容
        """
        chinese_file = video.get("chinese_subtitle_file")
        
        if chinese_file and os.path.exists(chinese_file):
            with open(chinese_file, 'r', encoding='utf-8') as f:
                content = f.read()
                # 移除标题行（# 标题）
                lines = content.split('\n')
                # 跳过前3行（标题、空行、## 中文翻译）
                text = '\n'.join(lines[3:]) if len(lines) > 3 else content
                return text.strip()
        
        logger.warning(f"未找到中文翻译文件: {chinese_file}")
        return ""
    
    def _parse_vtt_with_timestamps(self, video: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        解析VTT字幕，提取文本和时间戳
        
        Args:
            video: 视频信息
            
        Returns:
            带时间戳的字幕片段列表
        """
        subtitle_file = video.get("subtitle_file")
        
        if not subtitle_file or not os.path.exists(subtitle_file):
            logger.warning(f"未找到字幕文件: {subtitle_file}")
            return []
        
        with open(subtitle_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        segments = []
        lines = content.split('\n')
        
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            
            # 查找时间戳行（格式：00:00:00.000 --> 00:00:02.000）
            if '-->' in line:
                timestamp_match = re.match(r'([\d:\.]+)\s*-->\s*([\d:\.]+)', line)
                if timestamp_match:
                    start_time = timestamp_match.group(1)
                    end_time = timestamp_match.group(2)
                    
                    # 提取后续的文本内容（直到空行）
                    text_lines = []
                    i += 1
                    while i < len(lines) and lines[i].strip():
                        text_line = lines[i].strip()
                        # 清理内联标签（如 <c> 标签）
                        text_line = re.sub(r'<[\d:\.]+>', '', text_line)
                        text_line = re.sub(r'</?c>', '', text_line)
                        if text_line:
                            text_lines.append(text_line)
                        i += 1
                    
                    if text_lines:
                        segments.append({
                            "start_time": start_time,
                            "end_time": end_time,
                            "text": ' '.join(text_lines)
                        })
            
            i += 1
        
        logger.info(f"解析VTT: 共 {len(segments)} 个字幕片段")
        return segments
    
    async def _identify_key_segments(
        self, 
        title: str, 
        chinese_text: str, 
        vtt_segments: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        使用DeepSeek识别关键片段
        
        Args:
            title: 视频标题
            chinese_text: 中文翻译文章
            vtt_segments: VTT字幕片段（带时间戳）
            
        Returns:
            关键片段列表
        """
        # 构建带时间戳的字幕文本（供LLM分析）
        timestamped_transcript = "\n".join([
            f"[{seg['start_time']} --> {seg['end_time']}] {seg['text']}"
            for seg in vtt_segments[:200]  # 限制长度，避免超token
        ])
        
        prompt = f"""你是一个专业的短视频剪辑师。请分析以下YouTube技术视频，识别最核心、最精华的3-5个片段，剪辑成3-5分钟的抖音短视频。

**视频标题**: {title}

**中文内容摘要**（理解全文逻辑）:
{chinese_text[:2000]}

**英文字幕（带时间戳）**:
{timestamped_transcript[:3000]}

---

## 📋 片段选择标准（重要！）

### 1. 核心精髓优先 ⭐
**不要**：表面知识、背景介绍、闲聊内容
**要**：
- 最核心的概念/原理（如："什么是LangGraph"）
- 最关键的论点/结论（如："为什么需要MCP协议"）
- 最精华的实战案例（如："如何实现多智能体协作"）
- 原视频的"灵魂"和"精髓"

### 2. 逻辑连贯性 ⭐
**片段之间要自然过渡**：
- 片段1结束 → 片段2开始：上下文是否衔接？
- 避免：突然跳到无关话题、缺少铺垫就引入新概念
- 确保：每个片段的开头有简短铺垫，结尾有自然收尾

### 3. 片段完整性 ⭐
**每个片段要完整**：
- ✅ 开头：有引入、有背景（不能突然开始）
- ✅ 中间：讲清楚核心内容
- ✅ 结尾：有总结、有过渡（不能戛然而止）
- ❌ 避免：截断句子、缺少上下文、讲到一半就切换

### 4. 时长分配
- **总时长**：3-5分钟（180-300秒）
- **单个片段**：1-2分钟（60-120秒），根据重要性灵活调整
- **优先级**：核心概念（可以长一点） > 实战案例 > 技术细节

### 5. 优先顺序
1. **概念解释** > 案例演示 > 代码细节
2. **有配图/演示** > 纯讲解
3. **原理性内容** > 操作步骤

---

## 🔍 分析步骤（必须执行）

1. **通读全文**：理解视频的核心思想、逻辑结构
2. **提取核心要点**：列出3-5个最核心的知识点
3. **定位时间戳**：找到对应的字幕片段
4. **检查完整性**：确保片段有完整的开头和结尾
5. **检查衔接**：确保片段1→片段2→片段3逻辑流畅
6. **微调时间点**：调整start/end，避免截断句子

---

## ⚠️ 反例（不好的片段选择）

❌ **片段1结束**："接下来我们看一个例子..."
   **片段2开始**："首先安装依赖包..."
   **问题**：缺少上下文，不知道为什么要安装依赖包

❌ **片段开头**："...所以这就是MCP协议的优势"
   **问题**：突然开始，没有铺垫，不知道在说什么

❌ **片段结尾**："那么LangGraph的核心组件包括..."
   **问题**：戛然而止，没有讲完

---

## 📊 输出格式（JSON）

{{
  "key_segments": [
    {{
      "segment_id": 1,
      "topic": "片段主题（10字以内）",
      "start_time": "00:00:30",
      "end_time": "00:01:45",
      "duration_seconds": 75,
      "importance": "high",
      "reason": "选择理由：为什么这是核心内容",
      "content_summary": "这个片段讲了什么（30字）",
      "transition_to_next": "如何自然过渡到下一个片段（20字）"
    }},
    {{
      "segment_id": 2,
      "topic": "...",
      "start_time": "...",
      "end_time": "...",
      "duration_seconds": ...,
      "importance": "high|medium",
      "reason": "...",
      "content_summary": "...",
      "transition_to_next": "..."
    }}
  ]
}}

请仔细分析，确保选出的片段真正反映了原视频的核心精髓，且片段之间衔接流畅。"""

        try:
            response = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                temperature=1.0,  # 数据分析场景
                max_tokens=2048
            )
            
            result = json.loads(response.choices[0].message.content)
            key_segments = result.get("key_segments", [])
            
            logger.info(f"识别了 {len(key_segments)} 个关键片段")
            return key_segments
            
        except Exception as e:
            logger.error(f"片段识别失败: {str(e)}")
            # 返回默认片段（前3分钟）
            return [{
                "segment_id": 1,
                "topic": "完整内容",
                "start_time": "00:00:00",
                "end_time": "00:03:00",
                "duration_seconds": 180,
                "importance": "high",
                "reason": "自动选择"
            }]
    
    async def _generate_narration(
        self,
        title: str,
        chinese_text: str,
        key_segments: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        生成口语化解说词
        
        Args:
            title: 视频标题
            chinese_text: 中文翻译
            key_segments: 关键片段
            
        Returns:
            解说词脚本
        """
        # 构建片段信息
        segments_info = "\n".join([
            f"{i+1}. {seg['topic']} ({seg['start_time']}-{seg['end_time']}, {seg['duration_seconds']}秒)"
            for i, seg in enumerate(key_segments)
        ])
        
        prompt = f"""你是一个专业的短视频脚本作者。请为以下技术视频生成口语化的解说词，用于AI配音。

**视频标题**: {title}

**选中的片段**:
{segments_info}

**视频内容**:
{chinese_text[:3000]}

**脚本要求**:
1. **开场白**（5-8秒）: 用一句话抓住注意力，引出主题
2. **主体内容**（为每个片段生成解说）:
   - 每个片段的解说词要口语化、简洁
   - 解释核心概念，不要照搬原文
   - 使用"你看"、"比如说"等口语词汇
   - 每段解说15-25秒
3. **结束语**（5秒）: 引导互动（点赞、关注）

**输出格式（JSON）**:
{{
  "opening": "开场白文本",
  "main_content": [
    {{
      "for_segment_id": 1,
      "narration": "这段的解说词...",
      "duration_estimate": 20
    }}
  ],
  "closing": "结束语文本",
  "total_narration_duration": 180
}}

请确保输出的是有效的JSON格式。"""

        try:
            response = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                temperature=1.3,  # 翻译/创作场景
                max_tokens=2048
            )
            
            result = json.loads(response.choices[0].message.content)
            logger.info("解说词生成成功")
            return result
            
        except Exception as e:
            logger.error(f"解说词生成失败: {str(e)}")
            return {
                "opening": title,
                "main_content": [],
                "closing": "感谢观看",
                "total_narration_duration": 0
            }
    
    def _generate_subtitles(self, narration_script: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        生成同步字幕（与解说词对应）
        
        Args:
            narration_script: 解说词脚本
            
        Returns:
            字幕列表
        """
        subtitles = []
        current_time = 0
        
        # 开场白
        opening = narration_script.get("opening", "")
        if opening:
            # 按句子分割（简单实现）
            sentences = re.split(r'[，。！？]', opening)
            for sentence in sentences:
                sentence = sentence.strip()
                if sentence:
                    duration = len(sentence) * 0.3  # 粗略估算（每字0.3秒）
                    subtitles.append({
                        "start": current_time,
                        "end": current_time + duration,
                        "text": sentence
                    })
                    current_time += duration
        
        # 主体内容
        main_content = narration_script.get("main_content", [])
        for segment in main_content:
            narration = segment.get("narration", "")
            sentences = re.split(r'[，。！？]', narration)
            for sentence in sentences:
                sentence = sentence.strip()
                if sentence:
                    duration = len(sentence) * 0.3
                    subtitles.append({
                        "start": current_time,
                        "end": current_time + duration,
                        "text": sentence
                    })
                    current_time += duration
        
        # 结束语
        closing = narration_script.get("closing", "")
        if closing:
            sentences = re.split(r'[，。！？]', closing)
            for sentence in sentences:
                sentence = sentence.strip()
                if sentence:
                    duration = len(sentence) * 0.3
                    subtitles.append({
                        "start": current_time,
                        "end": current_time + duration,
                        "text": sentence
                    })
                    current_time += duration
        
        logger.info(f"生成了 {len(subtitles)} 条字幕")
        return subtitles
    
    async def _generate_metadata(
        self,
        title: str,
        chinese_text: str,
        key_segments: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        生成发布元数据
        
        Args:
            title: 视频标题
            chinese_text: 中文内容
            key_segments: 关键片段
            
        Returns:
            元数据
        """
        topics = [seg["topic"] for seg in key_segments]
        
        prompt = f"""为以下技术视频生成发布元数据（用于抖音/小红书）。

**原标题**: {title}
**核心话题**: {', '.join(topics)}
**内容摘要**: {chinese_text[:1000]}

**生成内容**:
1. summary_short: 一句话简介（20字以内，吸引眼球）
2. summary_long: 详细介绍（100字以内，说明核心内容）
3. tags: 5-8个关键词标签（如：Python, AI, LangGraph）
4. target_audience: 目标受众（10字以内）
5. difficulty: 难度等级（初级/中级/高级）

**输出JSON格式**。"""

        try:
            response = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                temperature=1.3,
                max_tokens=1024
            )
            
            result = json.loads(response.choices[0].message.content)
            logger.info("元数据生成成功")
            return result
            
        except Exception as e:
            logger.error(f"元数据生成失败: {str(e)}")
            return {
                "summary_short": title[:20],
                "summary_long": title,
                "tags": ["技术", "教程"],
                "target_audience": "开发者",
                "difficulty": "中级"
            }
    
    def _save_summary(self, video_id: str, summary_data: Dict[str, Any]) -> None:
        """
        保存summary数据到JSON文件
        
        Args:
            video_id: 视频ID
            summary_data: summary数据
        """
        # 查找视频目录
        base_dir = "downloads"
        video_dir = None
        
        for category in os.listdir(base_dir):
            category_path = os.path.join(base_dir, category)
            if os.path.isdir(category_path):
                for folder in os.listdir(category_path):
                    if video_id in folder:
                        video_dir = os.path.join(category_path, folder)
                        break
            if video_dir:
                break
        
        if not video_dir:
            logger.warning(f"未找到视频目录: {video_id}")
            return
        
        # 保存JSON文件
        summary_file = os.path.join(video_dir, f"{video_id}_summary.json")
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(summary_data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Summary已保存: {summary_file}")


def summary_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Summary Agent入口函数（LangGraph节点）
    
    Args:
        state: 当前状态
        
    Returns:
        更新后的状态
    """
    import asyncio
    
    # 加载配置
    with open("config/config.yaml", "r") as f:
        config = yaml.safe_load(f)
    
    api_key = config.get("deepseek_api_key")
    base_url = config.get("deepseek_base_url", "https://api.deepseek.com")
    
    if not api_key or api_key == "YOUR_DEEPSEEK_API_KEY":
        error_msg = "[Summary Agent] 错误: 请在config.yaml中配置deepseek_api_key"
        logger.error(error_msg)
        state["logs"].append(error_msg)
        return state
    
    # 创建Agent并执行
    agent = SummaryAgent(api_key=api_key, base_url=base_url)
    
    # 运行异步任务
    result = asyncio.run(agent.execute(state))
    
    return result
