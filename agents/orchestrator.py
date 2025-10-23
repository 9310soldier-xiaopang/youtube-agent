"""
Orchestrator Agent - 主协调Agent

职责:
1. 解析用户输入
2. 规划搜索策略（关键词搜索 vs 频道搜索）
3. 分发任务给Worker Agents
4. 监控执行进度
"""

from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)


def orchestrator_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    主协调Agent
    
    解析用户输入，规划搜索策略，设置全局配置
    
    Args:
        state: 当前状态
        
    Returns:
        更新后的状态
    """
    logger.info("[Orchestrator] 开始解析用户输入...")
    
    user_input = state.get("user_input", {})
    search_config = user_input.get("search_config", {})
    processing_config = user_input.get("processing_config", {})
    
    # 🔍 调试
    print(f"[Orchestrator] 🔍 search_config: {search_config}")
    print(f"[Orchestrator] 🔍 keywords: {search_config.get('keywords', [])}")
    logger.info(f"[Orchestrator] DEBUG - search_config: {search_config}")
    logger.info(f"[Orchestrator] DEBUG - keywords from config: {search_config.get('keywords', [])}")
    
    # 规划搜索策略
    if search_config.get("channel_name"):
        # 用户指定了关键人物/频道 → 使用频道搜索
        state["search_strategy"] = "by_channel"
        state["target_channel"] = search_config["channel_name"]
        logger.info(f"[Orchestrator] 搜索策略: 频道搜索 - {search_config['channel_name']}")
    else:
        # 只有关键词 → 使用关键词搜索
        state["search_strategy"] = "by_keywords"
        state["search_keywords"] = search_config.get("keywords", [])
        logger.info(f"[Orchestrator] 搜索策略: 关键词搜索 - {state['search_keywords']}")
    
    # 设置全局配置
    state["top_n"] = search_config.get("top_n", 50)
    state["max_search_results"] = search_config.get("max_search_results", 150)
    state["page_size"] = search_config.get("page_size", 50)
    state["time_range"] = search_config.get("time_range", "week")
    state["min_views"] = search_config.get("min_views", 10000)
    state["target_duration"] = processing_config.get("target_duration", 180)
    state["aspect_ratio"] = processing_config.get("aspect_ratio", "9:16")
    state["platforms"] = processing_config.get("platforms", ["douyin"])
    
    # 初始化日志
    if "logs" not in state:
        state["logs"] = []
    state["logs"].append(f"[Orchestrator] 搜索策略: {state['search_strategy']}")
    state["logs"].append(f"[Orchestrator] 第一阶段搜索: {state['max_search_results']} 个视频（筛选前）")
    state["logs"].append(f"[Orchestrator] 最终目标数量: {state['top_n']} 个视频（筛选后）")
    state["logs"].append(f"[Orchestrator] 分页大小: {state['page_size']} 个/页")
    state["logs"].append(f"[Orchestrator] 时间范围: {state['time_range']}")
    state["logs"].append(f"[Orchestrator] 最低观看量: {state['min_views']}")
    
    state["current_phase"] = "Phase 1: 视频元数据获取"
    
    logger.info("[Orchestrator] 配置解析完成，准备启动YouTube Crawler Agent")
    
    return state

