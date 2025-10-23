"""
Social Copy Agent - 社交媒体文案生成Agent

为抖音和小红书生成适配的文案
"""

from typing import Dict, Any
import json
import logging
from openai import OpenAI

logger = logging.getLogger(__name__)


def social_copy_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Social Copy Agent: 生成社交媒体文案
    
    为不同平台（抖音、小红书）生成适配的文案
    
    Args:
        state: 当前状态
        
    Returns:
        更新后的状态（添加douyin/xiaohongshu的copy）
    """
    logger.info("[Social Copy Agent] 开始生成文案...")
    
    selected_videos = state.get("selected_videos", [])
    platforms = state.get("platforms", ["douyin"])
    
    if not selected_videos:
        logger.warning("[Social Copy Agent] 没有待处理的视频")
        return state
    
    # 加载配置
    import yaml
    with open("config/config.yaml", "r") as f:
        config = yaml.safe_load(f)
    
    api_key = config.get("deepseek_api_key")
    base_url = config.get("deepseek_base_url", "https://api.deepseek.com")
    
    if not api_key or api_key == "YOUR_DEEPSEEK_API_KEY":
        error_msg = "[Social Copy Agent] 错误: 请配置deepseek_api_key"
        logger.error(error_msg)
        state["logs"].append(error_msg)
        return state
    
    client = OpenAI(api_key=api_key, base_url=base_url)
    
    success_count = 0
    
    for i, video in enumerate(selected_videos, 1):
        title = video["title"]
        summary = video.get("summary", {})
        
        if not summary:
            logger.warning(f"[Social Copy Agent] 缺少总结信息: {title[:40]}")
            continue
        
        logger.info(f"[Social Copy Agent] [{i}/{len(selected_videos)}] 正在生成文案: {title[:40]}")
        print(f"\n[{i}/{len(selected_videos)}] 正在生成社交媒体文案: {title[:40]}")
        
        for platform in platforms:
            try:
                if platform == "douyin":
                    prompt = f"""为以下视频生成抖音文案。

视频信息：
- 标题: {title}
- 核心观点: {summary.get('core_idea', '')}
- 关键要点: {', '.join(summary.get('key_points', []))}

文案要求：
1. 简短有力（50字以内）
2. 吸引眼球，引发好奇
3. 2-3个话题标签
4. 不使用emoji

输出JSON格式：
{{
  "title": "标题（15字以内）",
  "content": "文案内容（50字以内）",
  "hashtags": ["话题1", "话题2"]
}}"""
                
                elif platform == "xiaohongshu":
                    prompt = f"""为以下视频生成小红书文案。

视频信息：
- 标题: {title}
- 核心观点: {summary.get('core_idea', '')}
- 关键要点: {', '.join(summary.get('key_points', []))}

文案要求：
1. 图文风格（200字以内）
2. 5-8个话题标签
3. 使用适当的emoji表情
4. 小红书风格（亲切、实用）

输出JSON格式：
{{
  "title": "标题（20字以内）",
  "content": "文案内容（200字以内）",
  "hashtags": ["话题1", "话题2", "话题3", "话题4", "话题5"]
}}"""
                else:
                    continue
                
                response = client.chat.completions.create(
                    model="deepseek-chat",
                    messages=[{"role": "user", "content": prompt}],
                    response_format={"type": "json_object"},
                    temperature=0.8
                )
                
                copy_text = response.choices[0].message.content
                copy_data = json.loads(copy_text)
                
                # 保存文案
                if platform not in video:
                    video[platform] = {}
                video[platform]["copy"] = copy_data
                
                logger.info(f"[Social Copy Agent] {platform}文案生成成功")
                
            except Exception as e:
                error_msg = f"[Social Copy Agent] {platform}文案生成失败 ({title[:40]}): {str(e)}"
                state["logs"].append(error_msg)
                if "error_messages" not in state:
                    state["error_messages"] = []
                state["error_messages"].append(error_msg)
                logger.error(error_msg)
        
        success_count += 1
        state["logs"].append(f"[Social Copy Agent] 文案生成成功: {title[:40]}")
    
    summary_text = f"[Social Copy Agent] 文案生成完成: 成功{success_count}个"
    state["logs"].append(summary_text)
    logger.info(summary_text)
    
    print(f"\n✅ {summary_text}")
    
    return state

