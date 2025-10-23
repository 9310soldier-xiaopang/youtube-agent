#!/usr/bin/env python3
"""
🔬 DeepSeek Temperature 对比实验 - 复杂文本版
使用实际视频字幕的长文本测试翻译质量差异

测试文本：从真实视频字幕提取约2000词的复杂内容
"""
import sys
sys.path.insert(0, '/Users/weixiaofeng/Desktop/youtube-agent')

import asyncio
import re
from openai import OpenAI
from utils.config_loader import load_config

def extract_text_from_vtt(vtt_file: str, max_words: int = 2000) -> str:
    """从VTT字幕文件提取纯文本"""
    with open(vtt_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    lines = content.split('\n')
    text_lines = []
    word_count = 0
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        # 跳过WEBVTT头、时间戳、格式标签
        if line.startswith('WEBVTT') or line.startswith('Kind:') or line.startswith('Language:'):
            continue
        if '-->' in line:
            continue
        if re.match(r'^\d+$', line):
            continue
        if 'align:start position:' in line:
            continue
        
        # 清理内联时间戳和标签
        line = re.sub(r'<\d+:\d+:\d+\.\d+>', '', line)
        line = re.sub(r'<c>', '', line)
        line = re.sub(r'</c>', '', line)
        line = line.strip()
        
        if line:
            text_lines.append(line)
            word_count += len(line.split())
            if word_count >= max_words:
                break
    
    return ' '.join(text_lines)

async def test_复杂文本():
    print("="*80)
    print("🔬 DeepSeek Temperature 对比实验 - 复杂长文本版")
    print("="*80 + "\n")
    
    # 加载配置
    config = load_config()
    api_key = config.get("deepseek_api_key")
    client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")
    
    print(f"✅ DeepSeek客户端初始化完成")
    print(f"📚 参考: https://api-docs.deepseek.com/zh-cn/quick_start/parameter_settings\n")
    
    # 从实际字幕文件提取复杂文本
    vtt_file = "./downloads/AI_Agent/cZsHLYAx8Zc-Long Term Memory + RAG + MCP + LangGraph = The Key To Powerful Agentic AI/cZsHLYAx8Zc.en.vtt"
    print(f"📖 从实际视频字幕提取文本...")
    test_text = extract_text_from_vtt(vtt_file, max_words=2000)
    
    video_title = "Long Term Memory + RAG + MCP + LangGraph = The Key To Powerful Agentic AI"
    
    print(f"✅ 提取完成")
    print(f"   长度: {len(test_text)} 字符")
    print(f"   词数: {len(test_text.split())} 词")
    print(f"   视频标题: {video_title}")
    print(f"   前200字: {test_text[:200]}...")
    print()
    
    # 对比三个temperature
    temperatures = [
        (0.3, "我之前错误的建议（基于OpenAI经验）"),
        (1.0, "DeepSeek官方：数据抽取/分析"),
        (1.3, "DeepSeek官方：翻译场景 ⭐ 推荐")
    ]
    
    results = {}
    
    for temp, description in temperatures:
        print(f"{'='*80}")
        print(f"🌡️  Temperature = {temp}")
        print(f"📌 场景: {description}")
        print(f"{'='*80}\n")
        
        prompt = f"""你是专业的技术内容翻译专家。请将以下YouTube视频的英文字幕翻译成流畅、连贯的中文文章。

📺 视频标题: {video_title}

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
- 不要添加任何说明性文字
- 使用markdown段落格式（段落之间空一行）

---

英文字幕原文:

{test_text}

---

请开始翻译（直接输出流畅的中文文章）:"""
        
        try:
            print(f"🌐 调用DeepSeek API (temperature={temp})...")
            print(f"   ⏳ 这可能需要1-2分钟（文本较长）...")
            
            response = client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {
                        "role": "system",
                        "content": "你是专业的技术内容翻译专家，擅长将英文技术内容整体翻译成准确、流畅、连贯的中文文章。"
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=temp,
                max_tokens=8192
            )
            
            chinese_text = response.choices[0].message.content.strip()
            results[temp] = chinese_text
            
            print(f"✅ 翻译完成")
            print(f"   输出长度: {len(chinese_text)} 字符\n")
            
            # 保存到文件
            output_file = f"./test_translation_result_temp_{temp}.txt"
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(f"# {video_title}\n\n")
                f.write(f"## Temperature = {temp} ({description})\n\n")
                f.write(chinese_text)
            
            print(f"📄 翻译前500字:")
            print(f"{'-'*80}")
            print(chinese_text[:500])
            print(f"...")
            print(f"{'-'*80}")
            print(f"💾 完整翻译已保存到: {output_file}\n\n")
            
        except Exception as e:
            print(f"❌ 翻译失败: {e}\n\n")
            results[temp] = None
    
    # 总结对比
    print(f"\n{'='*80}")
    print(f"📊 对比总结")
    print(f"{'='*80}\n")
    
    for temp, text in results.items():
        if text:
            print(f"Temperature = {temp}:")
            print(f"   翻译长度: {len(text)} 字符")
            print(f"   前100字: {text[:100]}...")
            print(f"   保存文件: test_translation_result_temp_{temp}.txt")
            print()
    
    print(f"\n🎯 DeepSeek 官方建议:")
    print(f"   - 翻译场景: temperature = 1.3")
    print(f"   - 参考文档: https://api-docs.deepseek.com/zh-cn/quick_start/parameter_settings")
    
    print(f"\n📝 下一步:")
    print(f"   1. 阅读三个翻译文件，对比翻译质量")
    print(f"   2. 关注：术语翻译、语句流畅度、上下文连贯性")
    print(f"   3. 确认 temperature=1.3 是否确实最优")
    
    return True

if __name__ == "__main__":
    asyncio.run(test_复杂文本())

