"""
Script Generation Agent - 解说词生成Agent

使用DeepSeek LLM生成中文解说词
"""

from typing import Dict, Any
import json
import logging
from openai import OpenAI

logger = logging.getLogger(__name__)


def script_generation_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Script Generation Agent: 生成中文解说词
    
    基于视频总结生成适合短视频的口播脚本
    
    Args:
        state: 当前状态
        
    Returns:
        更新后的状态（添加script）
    """
    logger.info("[Script Generation Agent] 开始生成解说词...")
    
    selected_videos = state.get("selected_videos", [])
    
    if not selected_videos:
        logger.warning("[Script Generation Agent] 没有待处理的视频")
        return state
    
    # 加载配置
    import yaml
    with open("config/config.yaml", "r") as f:
        config = yaml.safe_load(f)
    
    api_key = config.get("deepseek_api_key")
    base_url = config.get("deepseek_base_url", "https://api.deepseek.com")
    
    if not api_key or api_key == "YOUR_DEEPSEEK_API_KEY":
        error_msg = "[Script Generation Agent] 错误: 请配置deepseek_api_key"
        logger.error(error_msg)
        state["logs"].append(error_msg)
        return state
    
    client = OpenAI(api_key=api_key, base_url=base_url)
    
    success_count = 0
    
    for i, video in enumerate(selected_videos, 1):
        title = video["title"]
        summary = video.get("summary", {})
        
        if not summary:
            logger.warning(f"[Script Generation Agent] 缺少总结信息: {title[:40]}")
            continue
        
        logger.info(f"[Script Generation Agent] [{i}/{len(selected_videos)}] 正在生成脚本: {title[:40]}")
        print(f"\n[{i}/{len(selected_videos)}] 正在生成解说词: {title[:40]}")
        
        try:
            prompt = f"""你是专业的短视频脚本作者。请根据视频内容生成60秒的口播脚本。

视频信息：
- 标题: {title}
- 核心观点: {summary.get('core_idea', '')}
- 关键要点: {', '.join(summary.get('key_points', []))}

脚本要求：
1. 前3秒抓住注意力（金句开场）
2. 中间50秒讲清楚核心内容
3. 最后7秒引导互动（点赞/关注）
4. 语言口语化、简洁
5. 适合配音（不要长句）
6. 总字数控制在200字以内

输出JSON格式：
{{
  "opening": "开场词（3秒，约20字）",
  "main_content": "主要内容（50秒，约150字）",
  "closing": "结束语（7秒，约30字）",
  "full_script": "完整脚本"
}}"""
            
            response = client.chat.completions.create(
                model="deepseek-chat",
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                temperature=0.8
            )
            
            script_text = response.choices[0].message.content
            script = json.loads(script_text)
            
            video["script"] = script
            
            success_count += 1
            state["logs"].append(f"[Script Generation Agent] 脚本生成成功: {title[:40]}")
            logger.info(f"[Script Generation Agent] 成功")
            
        except Exception as e:
            error_msg = f"[Script Generation Agent] 生成失败 ({title[:40]}): {str(e)}"
            state["logs"].append(error_msg)
            if "error_messages" not in state:
                state["error_messages"] = []
            state["error_messages"].append(error_msg)
            logger.error(error_msg)
    
    summary_text = f"[Script Generation Agent] 脚本生成完成: 成功{success_count}个"
    state["logs"].append(summary_text)
    logger.info(summary_text)
    
    print(f"\n✅ {summary_text}")
    
    return state

