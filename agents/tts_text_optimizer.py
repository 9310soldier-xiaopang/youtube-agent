"""
TTS Text Optimizer Agent - 智能语义切分Agent

🎯 核心职责：
将Summary Agent精选的段落进行智能语义切分，确保每个片段<=150字符，
同时保持语义完整性和播报流畅度。

📊 输入格式：
{
    "selected_videos": [{
        "video_id": "xxx",
        "summary_output": {
            "content_analysis": {
                "key_segments": [...]
            }
        },
        "remapped_subtitles": [...]
    }]
}

📊 输出格式：
{
    "selected_videos": [{
        "video_id": "xxx",
        "tts_optimized_segments": [  # ← 新增字段
            {
                "segment_idx": 1,
                "optimized_groups": ["片段1", "片段2", ...]
            }
        ]
    }]
}

🔗 与其他Agent的关系：
- 输入：Summary Agent的key_segments + remapped_subtitles
- 输出：提供给TTS Agent（优化后的切分结果）
"""

import os
import logging
from typing import Dict, Any, List
from openai import OpenAI
import yaml

logger = logging.getLogger(__name__)


class TTSTextOptimizerAgent:
    """TTS文本优化Agent - 使用DeepSeek进行智能语义切分"""
    
    def __init__(self, api_key: str, base_url: str = "https://api.deepseek.com"):
        """
        初始化TTS Text Optimizer Agent
        
        Args:
            api_key: DeepSeek API密钥
            base_url: API基础URL
        """
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        logger.info("[TTS Text Optimizer Agent] DeepSeek客户端初始化成功")
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行TTS文本优化
        
        对每个key_segment的字幕文本进行智能语义切分
        
        Args:
            state: 包含selected_videos的状态字典
            
        Returns:
            更新后的状态字典（添加tts_optimized_segments字段）
        """
        logger.info("[TTS Text Optimizer Agent] 开始执行...")
        
        selected_videos = state.get("selected_videos", [])
        
        for video in selected_videos:
            video_id = video.get("video_id", "unknown")
            logger.info(f"处理视频: {video_id}")
            
            # 获取必要数据
            summary_output = video.get("summary_output")
            if not summary_output:
                logger.warning(f"视频{video_id}缺少summary_output，跳过")
                continue
            
            key_segments = summary_output.get("content_analysis", {}).get("key_segments", [])
            remapped_subtitles = video.get("remapped_subtitles", [])
            
            if not key_segments or not remapped_subtitles:
                logger.warning(f"视频{video_id}缺少key_segments或remapped_subtitles，跳过")
                continue
            
            logger.info(f"开始优化{len(key_segments)}个关键片段...")
            
            # 对每个segment进行优化切分
            optimized_segments = []
            
            for seg_idx, segment in enumerate(key_segments, 1):
                logger.info(f"正在优化片段{seg_idx}/{len(key_segments)}...")
                
                # 提取该segment的字幕
                segment_subtitles = self._extract_segment_subtitles(
                    remapped_subtitles, segment
                )
                
                if not segment_subtitles:
                    logger.warning(f"片段{seg_idx}没有字幕，跳过")
                    continue
                
                # 合并为段落
                paragraph = ' '.join([sub['text'] for sub in segment_subtitles])
                original_length = len(paragraph)
                logger.info(f"片段{seg_idx}原文长度: {original_length}字符")
                
                # 语义切分
                optimized_groups = self._optimize_with_llm(paragraph)
                logger.info(f"片段{seg_idx}切分为{len(optimized_groups)}组")
                
                # 验证数据完整性
                total_split_length = sum(len(g) for g in optimized_groups)
                if total_split_length != original_length:
                    lost_chars = original_length - total_split_length
                    logger.warning(f"⚠️  片段{seg_idx}：切分后丢失{lost_chars}字符（可能是空格优化），原{original_length}→{total_split_length}")
                
                optimized_segments.append({
                    "segment_idx": seg_idx,
                    "optimized_groups": optimized_groups
                })
            
            # 保存到state
            video["tts_optimized_segments"] = optimized_segments
            logger.info(f"视频{video_id}优化完成，共{len(optimized_segments)}个片段")
        
        logger.info("[TTS Text Optimizer Agent] 执行完成")
        return state
    
    def _extract_segment_subtitles(
        self,
        remapped_subtitles: List[Dict[str, Any]],
        segment: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        提取指定segment的字幕
        
        Args:
            remapped_subtitles: 所有重映射后的字幕
            segment: 关键片段信息（包含start_time和end_time）
            
        Returns:
            该segment对应的字幕列表
        """
        start_time = segment.get('start_time', '0:00.00')
        end_time = segment.get('end_time', '0:00.00')
        
        # 转换为秒
        start_sec = self._time_to_seconds(start_time)
        end_sec = self._time_to_seconds(end_time)
        
        # 提取该时间段的字幕（保留完整逻辑，确保不丢数据）
        # 三个条件确保覆盖所有情况：开始在内、结束在内、完全包含
        segment_subtitles = [
            sub for sub in remapped_subtitles
            if start_sec <= sub['start'] < end_sec or           # 字幕开始在segment内
               start_sec < sub['end'] <= end_sec or             # 字幕结束在segment内  
               (sub['start'] <= start_sec and sub['end'] >= end_sec)  # 字幕包含整个segment
        ]
        
        # 注意：remapped_subtitles在生成时已经去重，这里不应该有重复
        return segment_subtitles
    
    def _time_to_seconds(self, time_str: str) -> float:
        """
        将时间字符串转换为秒数
        
        支持格式：
        - "1:23.45" -> 83.45
        - "0:12.34" -> 12.34
        - "00:01:23" -> 83.0
        - "00:00:12.34" -> 12.34
        
        Args:
            time_str: 时间字符串
            
        Returns:
            秒数（浮点数）
        """
        # 如果是数字，直接返回
        if isinstance(time_str, (int, float)):
            return float(time_str)
        
        time_str = str(time_str).strip()
        parts = time_str.split(':')
        
        if len(parts) == 3:
            # 格式：HH:MM:SS 或 HH:MM:SS.mmm
            hours, minutes, seconds = parts
            return int(hours) * 3600 + int(minutes) * 60 + float(seconds)
        elif len(parts) == 2:
            # 格式：MM:SS 或 MM:SS.mmm
            minutes, seconds = parts
            return int(minutes) * 60 + float(seconds)
        else:
            # 单个数字
            return float(time_str)
    
    def _optimize_with_llm(self, paragraph: str) -> List[str]:
        """
        使用DeepSeek进行智能语义切分
        
        核心Prompt设计：
        - 强调语义理解和层次感
        - 标点符号和空格只是参考
        - 150字符只是约束，不是目标
        
        Args:
            paragraph: 待切分的段落文本
            
        Returns:
            切分后的文本片段列表（每个<=150字符）
        """
        # 如果段落本身<=150字符，直接返回
        if len(paragraph) <= 150:
            logger.info(f"段落长度{len(paragraph)}字符，无需切分")
            return [paragraph]
        
        prompt = f"""
你是一位专业的语音合成文本优化专家。

# 【任务背景】
我们正在为AI技术解说视频制作中文配音。视频内容是从长文章中精选的3-5个核心段落。

问题：TTS语音合成服务有硬性限制，每次最多只能处理150个字符。
但精选段落通常有200-600字符，需要你帮助进行智能切分。

# 【核心原则】

## 原则1：语义理解是第一位（最重要！）

**你的主要任务是：通读整个段落，深刻理解其含义和逻辑结构。**

- 理解整个段落的中心思想和主旨
- 理解每个句子想要表达的意思
- 理解句子与句子之间的关系和联系
- **找到句子之间语义层次感最明显的地方** ← 这是切分点！

什么是"语义层次感"？
- 段落内的句子，虽然都在讲同一个主题，但句子与句子之间的语义关联度不同
- 有些相邻句子联系紧密（不应切分）
- 有些相邻句子是明显的语义转折或分层（应该在这里切分）

**最重要的切分依据：语义层次感的明显分界点。**

## 原则2：标点符号和空格只是参考

⚠️ 重要提示：
- 原文的标点符号可能不准确或不完整
- 原文的空格也可能有错误标注
- **不要完全依赖标点符号和空格来判断切分点**

标点和空格可以作为辅助参考，但你的核心判断依据是：
**你对段落语义和句子层次的理解。**

如果你觉得某处是明显的语义分层点，即使没有标点符号，也应该在那里切分。
如果你觉得某处的句号不是好的切分点（前后句子联系紧密），即使有句号，也不要切分。

## 原则3：150字符只是约束，不是目标

⚠️ 不要被数字限制带偏思路！

错误思维：
❌ "我要找一个接近150字的位置，然后往回找一个差不多的切分点"
❌ "130字这里有个句号，差不多了，就在这切吧"
❌ "不能浪费，要尽量切满150字"

正确思维：
✅ "我先通读段落，找到所有明显的语义分层点"
✅ "在这些分层点处切分，然后检查每个片段是否<150字"
✅ "如果某个片段>150字，我再在这个片段内寻找次一级的分层点"
✅ "多切几个片段没问题，语义完整和层次清晰才是关键"

**150只是一个检查标准：切分完后，确保每个片段<=150字即可。**

# 【切分步骤】

1. **第一步：完整通读段落**
   - 不要急着切分
   - 先理解整个段落在讲什么
   - 理解段落的逻辑结构（是总-分？问题-方案？背景-解释？）

2. **第二步：识别语义层次**
   - 段落中哪些句子是一个语义单元（联系紧密，不可分割）？
   - 哪些位置是明显的语义转折或分层点？
   - 标注所有你认为合适的切分点

3. **第三步：切分并检查**
   - 在语义层次最明显的地方切分
   - 切分后，检查每个片段的字符数
   - 如果某个片段>150字，在这个片段内寻找次一级分层点

4. **第四步：优化调整**
   - 如果某个片段<60字，考虑是否可以和相邻片段合并（如果合并后语义仍然连贯）
   - 如果某个片段刚好130-150字，不要为了"凑满"而合并下一句

# 【输出格式】

⚠️ 重要：严格按照以下格式输出

1. **每个片段占一行**，片段之间用换行符(\n)分隔
2. **保持原文内容完整**，不要删减、修改原文中的任何字符（包括空格、标点）
3. **不要额外添加空白**，片段前后不要有多余的空格或空行
4. **只输出切分后的文本**，不要添加序号、标记、说明等任何额外内容

示例（假设原文是"长期记忆对AI Agent至关重要。它能帮助Agent记住之前的交互内容。"）：
```
长期记忆对AI Agent至关重要。
它能帮助Agent记住之前的交互内容。
```

错误示例：
```
长期记忆对AI Agent至关重要。  ← 末尾多了空格（错误）

它能帮助Agent记住之前的交互内容。  ← 上面有空行（错误）
1. 长期记忆对AI Agent至关重要。  ← 添加了序号（错误）
长期记忆对AI Agent至关重要  ← 删除了句号（错误）
```

# 【待切分段落】
段落长度：{len(paragraph)}字符

段落内容：
{paragraph}

---

请开始切分。记住：
1. 通读段落，理解语义和逻辑
2. 找到句子间语义层次感最明显的分界点
3. 不要被150字限制带偏思路
4. 标点和空格只是参考，你的理解才是判断依据
"""
        
        try:
            logger.info("调用DeepSeek进行语义切分...")
            response = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3  # 适当降低温度，保证稳定性
            )
            
            result = response.choices[0].message.content.strip()
            
            # 解析：保留原文所有字符，只过滤空行
            segments = [s for s in result.split('\n') if s.strip()]
            # 说明：s.strip()只用于判断是否为空行，不修改s本身
            
            logger.info(f"DeepSeek返回{len(segments)}个切分结果")
            
            # 🔥 验证并递归修正
            validated_segments = []
            for i, seg in enumerate(segments, 1):
                seg_len = len(seg)
                if seg_len <= 150:
                    validated_segments.append(seg)
                    logger.info(f"  片段{i}: {seg_len}字符 ✅")
                else:
                    # 递归让模型重新切分超长片段
                    logger.warning(f"  片段{i}: {seg_len}字符 ⚠️ 超长，递归切分")
                    sub_segments = self._optimize_with_llm(seg)
                    validated_segments.extend(sub_segments)
            
            logger.info(f"验证完成，最终{len(validated_segments)}个片段")
            return validated_segments
            
        except Exception as e:
            logger.error(f"DeepSeek调用失败: {e}")
            # 降级方案：使用简单的规则切分
            logger.warning("降级为规则切分...")
            return self._fallback_split(paragraph)
    
    def _fallback_split(self, text: str, max_len: int = 150) -> List[str]:
        """
        降级方案：简单的规则切分
        
        当DeepSeek调用失败时使用
        
        Args:
            text: 待切分文本
            max_len: 最大长度
            
        Returns:
            切分后的片段列表
        """
        segments = []
        current = ""
        
        # 按句子结束符切分
        for char in text:
            current += char
            if char in ['。', '！', '？'] and len(current) <= max_len:
                segments.append(current)
                current = ""
        
        # 剩余文本
        if current:
            if len(current) <= max_len:
                segments.append(current)
            else:
                # 强制切分
                for i in range(0, len(current), max_len):
                    segments.append(current[i:i+max_len])
        
        return segments


# 便捷的工厂函数
def create_tts_text_optimizer_agent(config_path: str = "config/config.yaml") -> TTSTextOptimizerAgent:
    """
    从配置文件创建TTS Text Optimizer Agent
    
    Args:
        config_path: 配置文件路径
        
    Returns:
        TTSTextOptimizerAgent实例
    """
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    api_key = config.get('deepseek_api_key')
    base_url = config.get('deepseek_base_url', 'https://api.deepseek.com')
    
    if not api_key:
        raise ValueError("DeepSeek API key未配置，请检查config/config.yaml")
    
    return TTSTextOptimizerAgent(api_key=api_key, base_url=base_url)


# 🔥 LangGraph Agent函数（符合workflow规范）
def tts_text_optimizer_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    TTS Text Optimizer Agent的同步包装函数
    
    用于LangGraph workflow集成
    """
    import asyncio
    
    # 创建agent实例
    agent = create_tts_text_optimizer_agent()
    
    # 执行异步任务
    loop = asyncio.get_event_loop()
    result_state = loop.run_until_complete(agent.execute(state))
    
    return result_state

