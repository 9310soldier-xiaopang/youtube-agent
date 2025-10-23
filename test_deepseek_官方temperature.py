#!/usr/bin/env python3
"""
🔬 DeepSeek 官方 Temperature 对比实验
按照 DeepSeek 官方文档建议测试翻译质量

官方建议: https://api-docs.deepseek.com/zh-cn/quick_start/parameter_settings
- 翻译场景: temperature = 1.3

对比测试:
- temperature = 0.3 (我之前错误的建议)
- temperature = 1.0 (官方数据抽取/分析建议)
- temperature = 1.3 (官方翻译建议) ⭐
"""
import sys
sys.path.insert(0, '/Users/weixiaofeng/Desktop/youtube-agent')

import asyncio
from openai import OpenAI
from utils.config_loader import load_config

async def test_deepseek_官方temperature():
    print("="*80)
    print("🔬 DeepSeek 官方 Temperature 对比实验")
    print("="*80 + "\n")
    
    # 加载配置
    config = load_config()
    api_key = config.get("deepseek_api_key")
    client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")
    
    print(f"✅ DeepSeek客户端初始化完成")
    print(f"📚 参考: https://api-docs.deepseek.com/zh-cn/quick_start/parameter_settings\n")
    
    # 测试文本（同之前的）
    test_text = """
I'm really excited about this
I think it's one of the most rapidly
growing areas in graph technology
currently I think that's growing really
rapidly now and I don't think we fully
know where it's going to end up yet but
it's very very wide open
> absolutely yeah
um this I think is definitely uh you
know a really important area for for
for for people to start to kind of uh
explore and understand so uh I guess
I'm going to go ahead and uh share my
screen here and uh I'm going to talk
through uh what I've been building uh
with with uh graph databases and and
agents and uh and also specifically uh
you know kind of uh the the context
management piece of it
so uh let's dive in
so uh this is going to be a tutorial on
on how to build uh you know multi-agent
chat Bots using long-term memory MCP
Rag and Lang graph uh this is probably
one of the most powerful agent systems
that I have I've ever built uh and this
is for this is for for you know I think
for like for business or for personal
use or whatever
so uh just just a quick overview uh so
retrieval augmented generation is the
ability for agents to be able to uh you
know retrieve information uh to answer
questions kind of like how you would
look up information in a dictionary or
in a document uh to answer a question
uh and then MCP servers are basically
like the hands of the AI right so
imagine you have a brain and your brain
is telling you to do something like go
get a book but you need your hands to
actually go get the book MCP servers
are basically the hands that execute
those actions for the AI
"""
    
    video_title = "Building Intelligent Memory: Graph Databases for AI Agent Context Management"
    
    print(f"📝 测试文本:")
    print(f"   长度: {len(test_text)} 字符")
    print(f"   词数: {len(test_text.split())} 词")
    print(f"   视频标题: {video_title}\n")
    
    # 🔥 按照 DeepSeek 官方建议测试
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
            print(f"📄 翻译内容:")
            print(f"{'-'*80}")
            print(chinese_text)
            print(f"{'-'*80}\n\n")
            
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
            print()
    
    print(f"\n🎯 DeepSeek 官方建议:")
    print(f"   - 翻译场景: temperature = 1.3")
    print(f"   - 参考文档: https://api-docs.deepseek.com/zh-cn/quick_start/parameter_settings")
    print(f"\n💡 结论:")
    print(f"   应该遵循 DeepSeek 官方建议，使用 temperature=1.3 进行翻译")
    
    return True

if __name__ == "__main__":
    asyncio.run(test_deepseek_官方temperature())

