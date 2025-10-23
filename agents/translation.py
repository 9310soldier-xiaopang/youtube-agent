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
        翻译视频内容为流畅中文（支持长文本分段翻译）
        
        Args:
            subtitle_file: 英文字幕文件路径
            video_id: 视频ID
            title: 视频标题
            
        Returns:
            中文翻译文本文件路径
        """
        print(f"📖 读取字幕文件...")
        
        # 读取字幕文件
        with open(subtitle_file, 'r', encoding='utf-8') as f:
            subtitle_content = f.read()
        
        # 提取纯文本内容（去除时间轴和格式标记）
        subtitle_text = self._extract_text_from_subtitle(subtitle_content)
        
        print(f"📝 提取文本内容: {len(subtitle_text)} 字符")
        print(f"📝 文本字数（估算）: {len(subtitle_text.split())} 词")
        logger.info(f"[Translation Agent] 字幕文本长度: {len(subtitle_text)} 字符")
        
        # 🔥 智能翻译：根据长度决定是否分段
        max_chars_per_chunk = 15000  # 每段最多15000字符（约对应6000 tokens输出）
        
        if len(subtitle_text) <= max_chars_per_chunk:
            # 短文本：整体翻译
            print(f"🌐 调用DeepSeek翻译整体内容...")
            chinese_text = await self._translate_full_content(subtitle_text, title)
        else:
            # 长文本：分段翻译 + 合并
            print(f"📚 文本较长，采用分段翻译策略...")
            chunks = self._split_text_into_chunks(subtitle_text, max_chars_per_chunk)
            print(f"   分段数量: {len(chunks)}")
            
            translated_chunks = []
            for i, chunk in enumerate(chunks, 1):
                print(f"   🌐 翻译第 {i}/{len(chunks)} 段...")
                translated_chunk = await self._translate_full_content(chunk, title, chunk_index=i, total_chunks=len(chunks))
                translated_chunks.append(translated_chunk)
                print(f"      ✅ 完成 ({len(translated_chunk)} 字符)")
            
            # 合并所有翻译段落
            chinese_text = "\n\n".join(translated_chunks)
            print(f"   ✅ 所有段落翻译完成，已合并")
        
        # 🔥 输出为纯文本文件（不是VTT格式）
        video_dir = os.path.dirname(subtitle_file)
        chinese_file = os.path.join(video_dir, f"{video_id}_translated.txt")
        
        # 保存流畅的中文全文
        with open(chinese_file, 'w', encoding='utf-8') as f:
            f.write(f"# {title}\n\n")
            f.write(f"## 中文翻译\n\n")
            f.write(chinese_text)
        
        logger.info(f"[Translation Agent] 中文翻译已保存: {chinese_file}")
        print(f"✅ 中文翻译文件: {chinese_file}")
        print(f"   翻译总长度: {len(chinese_text)} 字符")
        
        return chinese_file
    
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
