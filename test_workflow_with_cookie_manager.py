#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
端到端测试 - Phase 1+2 + Cookie Manager

测试流程：
1. Orchestrator → YouTube Crawler → Human Review 1
2. Cookie Manager (跳过，使用Mock)
3. Download → Translation

注意：为了便于测试，Cookie Manager会被mock，不会真的等待用户输入
"""

import sys
import os
import asyncio
import logging
from typing import Dict, Any

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def mock_cookie_manager_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Mock的Cookie Manager节点，用于测试
    
    在真实环境中，这个节点会引导用户提取cookies
    在测试中，我们直接跳过或使用预设的cookies文件
    """
    print("\n[Mock Cookie Manager] 🧪 测试模式：跳过Cookie获取")
    print("[Mock Cookie Manager] 将尝试无cookies下载（或使用缓存的cookies）")
    
    # 检查是否有缓存的cookies文件
    cookies_file = "./downloads/youtube_cookies.txt"
    if os.path.exists(cookies_file):
        print(f"[Mock Cookie Manager] ✅ 找到缓存的cookies文件: {cookies_file}")
        state["cookies_file"] = cookies_file
    else:
        print("[Mock Cookie Manager] ⚠️  无cookies文件，将尝试无登录下载")
        state["cookies_file"] = None
    
    state["logs"].append("[Cookie Manager] Mock - 跳过真实Cookie获取")
    return state


def test_workflow_with_cookie_manager():
    """
    测试包含Cookie Manager的完整工作流
    """
    print("=" * 80)
    print("端到端测试 - Phase 1+2 + Cookie Manager")
    print("=" * 80)
    
    # 导入workflow（需要先mock掉cookie_manager_node）
    import agents.cookie_manager as cm_module
    original_cookie_manager = cm_module.cookie_manager_node
    
    # 替换为mock版本
    cm_module.cookie_manager_node = mock_cookie_manager_node
    
    try:
        # 现在导入workflow
        from workflow_phase1_2 import build_workflow
        
        # 构建workflow
        print("\n[测试] 构建LangGraph工作流...")
        app = build_workflow()
        
        # 初始化状态
        # 注意：orchestrator会从config中读取keywords，所以这里的keywords仅用于展示
        initial_state = {
            "user_query": "测试: 搜索AI相关视频",
            "logs": [],
            "candidate_videos": [],
            "selected_videos": [],
        }
        
        # Thread ID（用于检查点）
        thread_id = {"configurable": {"thread_id": "test_cookie_manager_001"}}
        
        print("\n[测试] 执行Phase 1...")
        print("-" * 80)
        
        # 运行到Human Review 1（第一个interrupt点）
        result = None
        for event in app.stream(initial_state, thread_id):
            for node_name, node_state in event.items():
                print(f"\n[流程] 节点完成: {node_name}")
                result = node_state
        
        # 打印候选视频
        print("\n" + "=" * 80)
        print("Phase 1 完成 - 候选视频列表")
        print("=" * 80)
        
        candidate_videos = result.get("candidate_videos", [])
        print(f"\n找到 {len(candidate_videos)} 个候选视频：\n")
        
        for i, video in enumerate(candidate_videos[:5], 1):  # 只显示前5个
            print(f"{i}. {video['title']}")
            print(f"   观看量: {video['view_count']:,}")
            print(f"   时长: {video['duration_seconds']}秒")
            print(f"   视频ID: {video['video_id']}")
            print()
        
        # 模拟用户选择（选择前2个视频）
        print("\n" + "=" * 80)
        print("模拟用户选择（自动选择前2个视频）")
        print("=" * 80)
        
        selected_videos = candidate_videos[:2]
        print(f"\n已选择 {len(selected_videos)} 个视频：")
        for video in selected_videos:
            print(f"  - {video['title']}")
        
        # 更新状态并继续
        result["selected_videos"] = selected_videos
        
        print("\n[测试] 继续执行Phase 2 (包含Cookie Manager)...")
        print("-" * 80)
        
        # 继续执行workflow
        for event in app.stream(result, thread_id):
            for node_name, node_state in event.items():
                print(f"\n[流程] 节点完成: {node_name}")
                result = node_state
        
        # 打印最终结果
        print("\n" + "=" * 80)
        print("测试完成 - 最终状态")
        print("=" * 80)
        
        # 检查每个视频的处理结果
        final_videos = result.get("selected_videos", [])
        success_count = 0
        
        print(f"\n处理结果：\n")
        for video in final_videos:
            video_id = video.get("video_id")
            title = video.get("title")
            video_file = video.get("video_file")
            subtitle_file = video.get("subtitle_file")
            chinese_subtitle = video.get("chinese_subtitle_file")
            
            print(f"视频: {title}")
            print(f"  视频ID: {video_id}")
            print(f"  视频文件: {video_file if video_file else '❌ 未下载'}")
            print(f"  英文字幕: {subtitle_file if subtitle_file else '❌ 无'}")
            print(f"  中文字幕: {chinese_subtitle if chinese_subtitle else '❌ 未翻译'}")
            
            if video_file and subtitle_file and chinese_subtitle:
                print(f"  状态: ✅ 成功")
                success_count += 1
            else:
                print(f"  状态: ⚠️  部分完成或失败")
            print()
        
        # 总结
        print("=" * 80)
        print(f"✅ 测试完成！")
        print(f"   成功处理: {success_count}/{len(final_videos)} 个视频")
        print(f"   Cookies状态: {'已使用' if result.get('cookies_file') else '未使用'}")
        print("=" * 80)
        
        return result
        
    finally:
        # 恢复原始的cookie_manager_node
        cm_module.cookie_manager_node = original_cookie_manager


if __name__ == "__main__":
    test_workflow_with_cookie_manager()

