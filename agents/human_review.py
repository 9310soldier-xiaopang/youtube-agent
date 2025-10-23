"""
Human Review Nodes - 人工审核节点

包含两个审核点:
1. Human Review 1: 视频选择确认（在下载前）
2. Human Review 2: 内容发布审核（在发布前）
"""

from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)


def human_review_1_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Human Review 1: 视频选择审核
    
    在下载前暂停，让用户选择要处理的视频
    
    目的: 避免下载不需要的视频，节省资源
    
    Args:
        state: 当前状态
        
    Returns:
        更新后的状态（包含selected_videos）
    """
    logger.info("[Human Review 1] 进入视频选择审核...")
    
    videos = state.get("video_list", [])
    
    if not videos:
        logger.warning("[Human Review 1] 没有找到任何候选视频")
        state["logs"].append("[Human Review 1] 没有候选视频，流程结束")
        state["selected_videos"] = []
        return state
    
    # 显示候选视频列表
    print("\n" + "="*80)
    print(f"找到 {len(videos)} 个候选视频:")
    print("="*80)
    
    for i, v in enumerate(videos, 1):
        duration_min = v['duration'] // 60
        duration_sec = v['duration'] % 60
        views_k = v['view_count'] / 1000  # 使用统一字段名
        
        print(f"\n{i}. 【{v['title'][:60]}】")
        print(f"   频道: {v['channel_title']}")  # 使用统一字段名
        print(f"   观看: {views_k:.1f}K | 点赞: {v['like_count']} | 时长: {duration_min}:{duration_sec:02d}")  # 使用统一字段名
        print(f"   视频ID: {v['video_id']}")
        print(f"   URL: {v['url']}")
    
    print("\n" + "="*80)
    
    # 用户选择
    print("\n请选择要下载的视频:")
    print("  - 输入视频编号，用逗号分隔（如: 1,3,5）")
    print("  - 输入范围（如: 1-10）")
    print("  - 输入 'all' 下载所有视频")
    print("  - 输入 'none' 或按Enter跳过")
    
    selection = input("\n请输入: ").strip()
    
    # 解析选择
    selected_videos = _parse_selection(selection, videos)
    
    if selected_videos:
        state["selected_videos"] = selected_videos
        state["logs"].append(f"[Human Review 1] 用户选择了 {len(selected_videos)} 个视频")
        logger.info(f"[Human Review 1] 用户选择了{len(selected_videos)}个视频")
        
        print(f"\n✅ 已选择 {len(selected_videos)} 个视频，准备下载...")
    else:
        state["selected_videos"] = []
        state["logs"].append("[Human Review 1] 用户未选择任何视频，流程结束")
        logger.info("[Human Review 1] 用户未选择视频，流程结束")
        
        print("\n❌ 未选择任何视频，流程结束")
    
    state["current_phase"] = "Phase 2: 视频下载与处理"
    
    return state


def human_review_2_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Human Review 2: 内容发布审核
    
    在发布前暂停，让用户确认处理后的视频
    
    Args:
        state: 当前状态
        
    Returns:
        更新后的状态（包含publish_approved）
    """
    logger.info("[Human Review 2] 进入内容发布审核...")
    
    videos = state.get("selected_videos", [])
    
    if not videos:
        logger.warning("[Human Review 2] 没有待审核的视频")
        state["logs"].append("[Human Review 2] 没有待审核的视频")
        state["publish_approved"] = False
        return state
    
    # 显示处理完成的视频
    print("\n" + "="*80)
    print(f"视频处理完成，共 {len(videos)} 个:")
    print("="*80)
    
    for i, v in enumerate(videos, 1):
        print(f"\n{i}. 【{v['title'][:60]}】")
        print(f"   原始视频: {v.get('video_file', 'N/A')}")
        print(f"   编辑后视频: {v.get('edited_video_file', 'N/A')}")
        print(f"   封面: {v.get('thumbnail_file', 'N/A')}")
        
        # 显示文案
        for platform in state.get("platforms", []):
            copy_data = v.get(platform, {}).get("copy", {})
            if copy_data:
                print(f"\n   【{platform}文案】:")
                print(f"   {copy_data.get('content', '')[:100]}...")
    
    print("\n" + "="*80)
    
    # 用户确认
    print("\n是否发布所有视频到平台？")
    print("  - 输入 'y' 或 'yes' 确认发布")
    print("  - 输入其他任何内容取消发布")
    
    confirm = input("\n请输入: ").strip().lower()
    
    if confirm in ['y', 'yes']:
        state["publish_approved"] = True
        state["logs"].append("[Human Review 2] 用户批准发布")
        logger.info("[Human Review 2] 用户批准发布")
        
        print("\n✅ 已批准发布，准备上传到平台...")
    else:
        state["publish_approved"] = False
        state["logs"].append("[Human Review 2] 用户取消发布")
        logger.info("[Human Review 2] 用户取消发布")
        
        print("\n❌ 已取消发布")
    
    state["current_phase"] = "Phase 4: 发布"
    
    return state


def _parse_selection(selection: str, videos: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    解析用户选择的视频编号
    
    支持格式:
    - "all": 所有视频
    - "1,3,5": 指定编号
    - "1-10": 范围
    - "1,3-5,8": 混合格式
    
    Args:
        selection: 用户输入的选择字符串
        videos: 视频列表
        
    Returns:
        选中的视频列表
    """
    if not selection or selection.lower() in ['none', 'no', 'n']:
        return []
    
    if selection.lower() == 'all':
        return videos
    
    selected_indices = set()
    
    try:
        parts = selection.split(',')
        for part in parts:
            part = part.strip()
            
            if '-' in part:
                # 范围: "1-10"
                start, end = part.split('-')
                start = int(start.strip())
                end = int(end.strip())
                selected_indices.update(range(start, end + 1))
            else:
                # 单个编号: "3"
                selected_indices.add(int(part))
        
        # 转换为视频列表（编号从1开始，索引从0开始）
        selected_videos = []
        for idx in sorted(selected_indices):
            if 1 <= idx <= len(videos):
                selected_videos.append(videos[idx - 1])
        
        return selected_videos
    
    except Exception as e:
        logger.error(f"[Human Review] 解析选择失败: {str(e)}")
        print(f"\n❌ 输入格式错误: {str(e)}")
        return []

