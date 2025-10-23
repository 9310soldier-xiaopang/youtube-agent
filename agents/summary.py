"""
Summary Agent - 内容总结Agent

使用DeepSeek LLM生成视频内容总结
"""

from typing import Dict, Any
import json
import logging
from openai import OpenAI

logger = logging.getLogger(__name__)


def summary_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Summary Agent: 生成视频内容总结
    
    生成结构化的视频内容总结，为后续文案生成提供基础
    
    Args:
        state: 当前状态
        
    Returns:
        更新后的状态（添加summary）
    """
    logger.info("[Summary Agent] 开始生成内容总结...")
    
    selected_videos = state.get("selected_videos", [])
    
    if not selected_videos:
        logger.warning("[Summary Agent] 没有待处理的视频")
        return state
    
    # 加载配置
    import yaml
    with open("config/config.yaml", "r") as f:
        config = yaml.safe_load(f)
    
    api_key = config.get("deepseek_api_key")
    base_url = config.get("deepseek_base_url", "https://api.deepseek.com")
    
    if not api_key or api_key == "YOUR_DEEPSEEK_API_KEY":
        error_msg = "[Summary Agent] 错误: 请在config.yaml中配置deepseek_api_key"
        logger.error(error_msg)
        state["logs"].append(error_msg)
        return state
    
    # 初始化OpenAI客户端
    client = OpenAI(api_key=api_key, base_url=base_url)
    
    success_count = 0
    
    for i, video in enumerate(selected_videos, 1):
        title = video["title"]
        transcript = video.get("transcript", "")
        description = video.get("description", "")
        
        # 如果没有transcript，尝试从字幕获取
        if not transcript:
            subtitle_file = video.get("subtitle_file") or video.get("chinese_subtitle_file")
            if subtitle_file:
                try:
                    import os
                    if os.path.exists(subtitle_file):
                        with open(subtitle_file, 'r', encoding='utf-8') as f:
                            # 简单提取字幕文本（跳过序号和时间轴）
                            lines = f.readlines()
                            transcript_lines = []
                            for line in lines:
                                line = line.strip()
                                if line and not line.isdigit() and '-->' not in line:
                                    transcript_lines.append(line)
                            transcript = ' '.join(transcript_lines)
                except Exception as e:
                    logger.warning(f"[Summary Agent] 读取字幕失败: {str(e)}")
        
        logger.info(f"[Summary Agent] [{i}/{len(selected_videos)}] 正在总结: {title[:40]}")
        print(f"\n[{i}/{len(selected_videos)}] 正在生成总结: {title[:40]}")
        
        try:
            prompt = f"""请为以下视频生成结构化总结。

视频标题: {title}
视频描述: {description[:500] if description else "无"}
视频文本: {transcript[:3000] if transcript else "无"}

生成内容：
1. core_idea: 核心观点（30字以内）
2. key_points: 关键要点（3-5个，每个20字以内，返回数组）
3. target_audience: 适合人群（10字以内）
4. recommendation: 一句话推荐语（30字以内）

输出JSON格式，确保是有效的JSON。"""
            
            response = client.chat.completions.create(
                model="deepseek-chat",
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                temperature=0.7
            )
            
            summary_text = response.choices[0].message.content
            summary = json.loads(summary_text)
            
            # 更新视频信息
            video["summary"] = summary
            
            success_count += 1
            state["logs"].append(f"[Summary Agent] 总结成功: {title[:40]}")
            logger.info(f"[Summary Agent] 成功: {summary.get('core_idea', '')}")
            
        except Exception as e:
            error_msg = f"[Summary Agent] 总结失败 ({title[:40]}): {str(e)}"
            state["logs"].append(error_msg)
            if "error_messages" not in state:
                state["error_messages"] = []
            state["error_messages"].append(error_msg)
            logger.error(error_msg)
            
            # 提供默认总结
            video["summary"] = {
                "core_idea": title[:30],
                "key_points": ["无法生成总结"],
                "target_audience": "通用",
                "recommendation": title[:30]
            }
    
    summary_text = f"[Summary Agent] 总结完成: 成功{success_count}个"
    state["logs"].append(summary_text)
    logger.info(summary_text)
    
    print(f"\n✅ {summary_text}")
    
    return state

