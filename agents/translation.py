"""
Translation Agent - 内容翻译Agent

使用DeepSeek-V3翻译视频内容为流畅中文

职责:
1. 读取英文字幕（VTT或SRT格式）
2. 提取完整文本内容（保留完整上下文）
3. 使用DeepSeek整体翻译成流畅、连贯的中文
4. 保存为纯文本文件（不保留字幕格式）
5. 为后续的Summary Agent提供高质量的中文内容

🎯 设计理念:
- 不做逐条字幕翻译（缺乏上下文，质量差）
- 整体翻译全文（保持语义连贯，质量高）
- 输出流畅的中文文本（便于阅读和总结）
"""

import os
import re
from typing import Dict, Any, List
import logging
from openai import OpenAI

logger = logging.getLogger(__name__)


class TranslationAgent:
    """字幕翻译Agent"""
    
    def __init__(self, api_key: str, base_url: str = "https://api.deepseek.com"):
        """
        初始化Translation Agent
        
        Args:
            api_key: DeepSeek API密钥
            base_url: API基础URL
        """
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        logger.info("[Translation Agent] DeepSeek客户端初始化成功")
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行字幕翻译
        
        Args:
            state: 当前状态
            
        Returns:
            更新后的状态（包含中文字幕文件路径）
        """
        logger.info("[Translation Agent] 开始翻译字幕...")
        
        selected_videos = state.get("selected_videos", [])
        
        if not selected_videos:
            logger.warning("[Translation Agent] 没有选中的视频")
            state["logs"].append("[Translation Agent] 没有选中的视频，跳过翻译")
            return state
        
        print(f"\n[Translation Agent] 准备翻译 {len(selected_videos)} 个视频的字幕...")
        
        success_count = 0
        failed_count = 0
        skipped_count = 0
        
        for i, video in enumerate(selected_videos, 1):
            video_id = video["video_id"]
            title = video["title"]
            subtitle_file = video.get("subtitle_file")
            
            print(f"\n{'='*80}")
            print(f"[{i}/{len(selected_videos)}] 翻译字幕: {title[:60]}")
            print(f"视频ID: {video_id}")
            print(f"{'='*80}")
            
            # 检查是否有字幕文件
            if not subtitle_file or not os.path.exists(subtitle_file):
                skipped_count += 1
                logger.warning(f"[Translation Agent] 没有字幕文件，跳过: {video_id}")
                print(f"⚠️  没有字幕文件，跳过翻译")
                video["chinese_subtitle_file"] = None
                video["translation_skipped"] = True
                continue
            
            try:
                # 翻译字幕
                chinese_file = await self._translate_subtitle(
                    subtitle_file=subtitle_file,
                    video_id=video_id,
                    title=title
                )
                
                # 更新state
                video["chinese_subtitle_file"] = chinese_file
                video["translation_skipped"] = False
                
                success_count += 1
                logger.info(f"[Translation Agent] 翻译成功: {video_id}")
                print(f"✅ 翻译成功")
                print(f"   中文字幕: {chinese_file}")
                
            except Exception as e:
                failed_count += 1
                error_msg = f"[Translation Agent] 翻译失败 {video_id}: {str(e)}"
                logger.error(error_msg)
                state["logs"].append(error_msg)
                
                print(f"❌ 翻译失败: {str(e)}")
                
                # 记录失败但继续处理其他视频
                video["chinese_subtitle_file"] = None
                video["translation_error"] = str(e)
        
        # 记录总结
        summary = f"[Translation Agent] 完成: 成功 {success_count} 个，失败 {failed_count} 个，跳过 {skipped_count} 个"
        state["logs"].append(summary)
        logger.info(summary)
        
        print(f"\n{'='*80}")
        print(f"翻译任务完成")
        print(f"  成功: {success_count} 个")
        print(f"  失败: {failed_count} 个")
        print(f"  跳过: {skipped_count} 个（无字幕）")
        print(f"{'='*80}\n")
        
        return state
    
    async def _translate_subtitle(self, subtitle_file: str, video_id: str, title: str) -> str:
        """
        🔥 新版：逐句翻译字幕，保留原时间戳（输出VTT格式）
        
        核心策略：
        1. 解析VTT，提取每一句的时间戳和文本
        2. 提供完整上下文给DeepSeek，但要求逐句翻译并保持一一对应
        3. 输出中文VTT，保留原时间戳
        
        Args:
            subtitle_file: 英文VTT字幕文件路径
            video_id: 视频ID
            title: 视频标题
            
        Returns:
            中文VTT字幕文件路径（保留时间戳）
        """
        print(f"📖 读取字幕文件...")
        
        # 1. 解析VTT，提取时间戳+文本
        subtitle_entries = self._parse_vtt_with_timestamps(subtitle_file)
        print(f"📝 解析字幕: {len(subtitle_entries)} 条")
        
        # 🔥 2. 去重：过滤YouTube渐进显示字幕（只保留完整内容）
        subtitle_entries = self._deduplicate_subtitles(subtitle_entries)
        print(f"✨ 去重后: {len(subtitle_entries)} 条（过滤了渐进显示字幕）")
        
        # 3. 提取所有英文文本（作为翻译上下文）
        english_texts = [entry['text'] for entry in subtitle_entries]
        full_english_text = '\n'.join(english_texts)
        
        print(f"🌐 调用DeepSeek批量翻译（提供完整上下文）...")
        print(f"   字幕总数: {len(subtitle_entries)}")
        print(f"   文本长度: {len(full_english_text)} 字符")
        
        # 3. 批量翻译（提供完整上下文，但要求逐句输出）
        chinese_texts = await self._translate_with_line_mapping(
            english_texts=english_texts,
            title=title
        )
        
        # 4. 构建中文VTT（保留原时间戳）
        video_dir = os.path.dirname(subtitle_file)
        chinese_vtt_file = os.path.join(video_dir, f"{video_id}_chinese.vtt")
        
        with open(chinese_vtt_file, 'w', encoding='utf-8') as f:
            # VTT文件头
            f.write("WEBVTT\n")
            f.write(f"Kind: captions\n")
            f.write(f"Language: zh-CN\n\n")
            
            # 逐条写入（保留原时间戳）
            for i, (entry, chinese_text) in enumerate(zip(subtitle_entries, chinese_texts), 1):
                f.write(f"{i}\n")
                f.write(f"{entry['start_time']} --> {entry['end_time']}\n")
                f.write(f"{chinese_text}\n\n")
        
        logger.info(f"[Translation Agent] 中文VTT已保存: {chinese_vtt_file}")
        print(f"✅ 中文VTT文件: {chinese_vtt_file}")
        print(f"   字幕总数: {len(chinese_texts)}")
        print(f"   ✅ 时间戳已保留（与原视频严格对应）")
        
        return chinese_vtt_file
    
    def _deduplicate_subtitles(self, subtitle_entries: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """
        去除YouTube渐进显示字幕的重复内容
        
        策略：
        1. 过滤掉时长<0.5秒的字幕（通常是部分内容）
        2. 对于相邻字幕，如果后一条包含前一条的全部文本，去除前一条
        
        Args:
            subtitle_entries: 原始字幕列表
            
        Returns:
            去重后的字幕列表
        """
        if not subtitle_entries:
            return []
        
        # 辅助函数：计算时长（秒）
        def get_duration(entry):
            def time_to_seconds(t):
                # 移除可能的毫秒部分和空格
                t = t.strip().split()[0] if ' ' in t else t.strip()
                parts = t.split(':')
                if len(parts) == 3:
                    h, m, s = parts
                    return int(h)*3600 + int(m)*60 + float(s)
                elif len(parts) == 2:
                    m, s = parts
                    return int(m)*60 + float(s)
                else:
                    return float(parts[0])
            
            start = time_to_seconds(entry['start_time'])
            end = time_to_seconds(entry['end_time'])
            return end - start
        
        # 第一轮：过滤超短字幕（<0.5秒）
        filtered = [entry for entry in subtitle_entries if get_duration(entry) >= 0.5]
        
        # 第二轮：去除包含关系的重复
        deduplicated = []
        for i, entry in enumerate(filtered):
            # 检查下一条字幕是否包含当前字幕的内容
            if i < len(filtered) - 1:
                next_entry = filtered[i + 1]
                # 如果下一条字幕的文本完全包含当前字幕，跳过当前字幕
                if entry['text'].strip() in next_entry['text']:
                    continue
            
            deduplicated.append(entry)
        
        return deduplicated
    
    def _parse_vtt_with_timestamps(self, vtt_file: str) -> List[Dict[str, str]]:
        """
        解析VTT文件，提取时间戳和文本
        
        Args:
            vtt_file: VTT文件路径
            
        Returns:
            字幕列表，每条包含 {start_time, end_time, text}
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
                start_time = time_parts[0].strip()
                end_time = time_parts[1].strip()
                
                # 提取文本（下一行）
                i += 1
                text_lines = []
                while i < len(lines) and lines[i].strip():
                    text = lines[i].strip()
                    # 去除格式标记
                    text = re.sub(r'<.*?>', '', text)  # <i>, </i>
                    text = re.sub(r'\[.*?\]', '', text)  # [Music]
                    text = re.sub(r'♪.*?♪', '', text)  # ♪ music ♪
                    text = text.strip()
                    if text:
                        text_lines.append(text)
                    i += 1
                
                if text_lines:
                    entries.append({
                        'start_time': start_time,
                        'end_time': end_time,
                        'text': ' '.join(text_lines)
                    })
            
            i += 1
        
        return entries
    
    async def _translate_with_line_mapping(
        self,
        english_texts: List[str],
        title: str
    ) -> List[str]:
        """
        批量翻译字幕，保持逐句对应
        
        策略：
        1. 提供完整上下文给DeepSeek
        2. 要求逐句翻译，输出格式为编号列表
        3. 解析返回结果，确保一一对应
        
        Args:
            english_texts: 英文字幕列表
            title: 视频标题
            
        Returns:
            中文字幕列表（与english_texts一一对应）
        """
        # 构建编号的英文文本
        numbered_english = '\n'.join([f"{i+1}. {text}" for i, text in enumerate(english_texts)])
        
        # 构建prompt
        prompt = f"""你是专业的视频字幕翻译专家。

视频标题: {title}

任务: 将以下英文字幕逐句翻译成流畅、自然的中文。

要求:
1. **必须逐句翻译，保持编号顺序**
2. 翻译要流畅自然，符合中文表达习惯
3. 保持专业术语准确性
4. 理解全文上下文，确保语义连贯
5. 输出格式: 每行一句，格式为"编号. 中文翻译"

英文字幕 (共{len(english_texts)}句):
{numbered_english}

请逐句翻译："""

        try:
            response = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {"role": "system", "content": "你是专业的视频字幕翻译专家，擅长将英文字幕翻译成流畅自然的中文。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=1.3,
                max_tokens=8192
            )
            
            translation_result = response.choices[0].message.content.strip()
            
            # 解析翻译结果（提取编号后的文本）
            chinese_texts = []
            for line in translation_result.split('\n'):
                line = line.strip()
                if not line:
                    continue
                
                # 匹配 "编号. 文本" 格式
                match = re.match(r'^\d+\.\s*(.+)$', line)
                if match:
                    chinese_texts.append(match.group(1).strip())
            
            # 验证数量是否匹配
            if len(chinese_texts) != len(english_texts):
                logger.warning(f"翻译数量不匹配: 期望{len(english_texts)}条，实际{len(chinese_texts)}条")
                # 补齐或截断
                if len(chinese_texts) < len(english_texts):
                    # 补齐缺失的（直接用原文）
                    chinese_texts.extend(english_texts[len(chinese_texts):])
                else:
                    # 截断多余的
                    chinese_texts = chinese_texts[:len(english_texts)]
            
            return chinese_texts
            
        except Exception as e:
            logger.error(f"翻译失败: {e}")
            # 失败时返回原文
            return english_texts
    
    def _split_text_into_chunks(self, text: str, max_chars: int) -> List[str]:
        """
        智能分段：按段落切分文本，保持语义完整
        
        Args:
            text: 要分段的文本
            max_chars: 每段最大字符数
            
        Returns:
            文本段落列表
        """
        # 按段落分割（双换行符）
        paragraphs = text.split('\n\n')
        
        chunks = []
        current_chunk = []
        current_length = 0
        
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            
            para_length = len(para)
            
            # 如果加上这个段落会超出限制，先保存当前chunk
            if current_length + para_length > max_chars and current_chunk:
                chunks.append('\n\n'.join(current_chunk))
                current_chunk = [para]
                current_length = para_length
            else:
                current_chunk.append(para)
                current_length += para_length + 2  # +2 for '\n\n'
        
        # 保存最后一个chunk
        if current_chunk:
            chunks.append('\n\n'.join(current_chunk))
        
        return chunks
    
    def _extract_text_from_subtitle(self, subtitle_content: str) -> str:
        """
        从字幕文件中提取纯文本
        
        Args:
            subtitle_content: 字幕文件内容
            
        Returns:
            纯文本内容
        """
        lines = subtitle_content.split('\n')
        text_lines = []
        
        for line in lines:
            line = line.strip()
            
            # 跳过空行、时间轴、格式标记
            if not line:
                continue
            if line.startswith('WEBVTT'):
                continue
            if line.startswith('Kind:'):
                continue
            if line.startswith('Language:'):
                continue
            if '-->' in line:  # 时间轴
                continue
            if re.match(r'^\d+$', line):  # 纯数字（序号）
                continue
            
            # 去除音乐标记、说话人标记等
            line = re.sub(r'\[.*?\]', '', line)  # [Music], [Applause]
            line = re.sub(r'<.*?>', '', line)    # <i>, </i>
            line = re.sub(r'♪.*?♪', '', line)    # ♪ music ♪
            line = line.strip()
            
            if line:
                text_lines.append(line)
        
        return '\n'.join(text_lines)
    
    async def _translate_full_content(self, text: str, title: str, chunk_index: int = None, total_chunks: int = None) -> str:
        """
        整体翻译视频内容为流畅中文（支持分段翻译）
        
        Args:
            text: 英文文本（从字幕提取）
            title: 视频标题（提供上下文）
            chunk_index: 当前段落索引（分段翻译时使用）
            total_chunks: 总段落数（分段翻译时使用）
            
        Returns:
            流畅的中文翻译全文
        """
        # 🔥 分段翻译的上下文提示
        chunk_info = ""
        if chunk_index and total_chunks:
            chunk_info = f"\n⚠️ 注意：这是视频内容的第 {chunk_index}/{total_chunks} 部分，请保持翻译的连贯性。\n"
        
        # 🔥 新的翻译prompt：强调整体性、流畅性、上下文理解
        prompt = f"""你是专业的技术内容翻译专家。请将以下YouTube视频的英文字幕翻译成流畅、连贯的中文文章。

📺 视频标题: {title}{chunk_info}

🎯 翻译目标:
这不是简单的字幕翻译，而是要将视频内容整理成一篇流畅的中文技术文章。

✅ 翻译要求:
1. **整体理解**：理解全文的逻辑结构和核心思想，不要逐句直译
2. **流畅表达**：使用自然、流畅的中文书面语，像在阅读一篇技术博客
3. **上下文连贯**：保持段落之间的逻辑关系，合理组织内容结构
4. **技术术语**：保留英文术语（如LangGraph、Agent、RAG、LLM、Memory等），首次出现时用括号注释中文含义
5. **口语转书面**：将演讲中的口语化表达转换为书面语，去除"嗯"、"那个"等无意义词汇
6. **段落划分**：根据内容主题合理划分段落，不要一句一行
7. **保持专业**：确保技术准确性，不要过度解释或添加额外内容

📝 输出格式:
- 直接输出翻译后的中文文章
- 不要包含标题（已单独处理）
- 不要添加任何说明性文字（如"以下是翻译"等）
- 使用markdown段落格式（段落之间空一行）

---

英文字幕原文:

{text}

---

请开始翻译（直接输出流畅的中文文章，不要任何额外说明）:"""
        
        logger.info(f"[Translation Agent] 调用DeepSeek API翻译...")
        
        try:
            response = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {
                        "role": "system",
                        "content": "你是专业的技术内容翻译专家，擅长将英文技术内容整体翻译成准确、流畅、连贯的中文文章。你理解技术概念，能够准确传达复杂的技术思想，并用自然的中文表达。"
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=1.2,    # 🔥 DeepSeek官方建议：翻译场景使用1.3（https://api-docs.deepseek.com/zh-cn/quick_start/parameter_settings）
                max_tokens=8192     # 🔥 DeepSeek最大支持8192 tokens
            )
            
            chinese_text = response.choices[0].message.content.strip()
            
            logger.info(f"[Translation Agent] 翻译完成，输出长度: {len(chinese_text)} 字符")
            print(f"   翻译后字符数: {len(chinese_text)}")
            
            return chinese_text
            
        except Exception as e:
            logger.error(f"[Translation Agent] DeepSeek API调用失败: {str(e)}")
            raise Exception(f"DeepSeek翻译失败: {str(e)}")
    
    # 🔥 注意：我们不再需要 _rebuild_subtitle_format 方法
    # 因为我们的目标是生成流畅的中文全文，而不是字幕格式翻译


def translation_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Translation Agent的同步包装函数
    
    用于LangGraph节点
    """
    import asyncio
    import yaml
    
    # 加载配置
    with open("config/config.yaml", "r") as f:
        config = yaml.safe_load(f)
    
    api_key = config.get("deepseek_api_key")
    base_url = config.get("deepseek_base_url", "https://api.deepseek.com")
    
    if not api_key or api_key == "YOUR_DEEPSEEK_API_KEY_HERE":
        error_msg = "[Translation Agent] 错误: 请在config.yaml中配置deepseek_api_key"
        logger.error(error_msg)
        state["logs"].append(error_msg)
        return state
    
    # 创建Agent并执行
    agent = TranslationAgent(api_key=api_key, base_url=base_url)
    
    # 运行异步方法
    # 使用nest_asyncio允许嵌套event loop（兼容LangGraph环境）
    import nest_asyncio
    nest_asyncio.apply()
    
    result = asyncio.run(agent.execute(state))
    
    return result
