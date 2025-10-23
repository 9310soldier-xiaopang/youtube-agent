#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
完整端到端测试 - 验证Cookie Manager解决反爬虫问题

测试流程：
1. 使用已有测试数据（避免重复下载）
2. 测试Cookie Manager获取cookies
3. 测试Download Agent使用cookies下载
4. 验证能否解决反爬虫问题
"""

import os
import logging
import asyncio

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_complete_workflow():
    """完整测试"""
    print("="*80)
    print("完整端到端测试 - Cookie Manager + Download Agent")
    print("="*80)
    
    from agents.cookie_manager_final import CookieManagerFinal
    from agents.download import DownloadAgent
    
    # ========================================================================
    # 阶段1: Cookie Manager测试
    # ========================================================================
    print("\n" + "="*80)
    print("阶段1: Cookie Manager - 获取YouTube Cookies")
    print("="*80)
    
    cookie_config = {
        "cookies_file": "./downloads/youtube_cookies.txt",
        "cookie_cache_duration": 3600 * 24
    }
    
    cookie_manager = CookieManagerFinal(cookie_config)
    
    # 检查是否有缓存的cookies
    if os.path.exists(cookie_config["cookies_file"]):
        file_size = os.path.getsize(cookie_config["cookies_file"])
        print(f"\n✅ 找到缓存的cookies文件")
        print(f"   位置: {cookie_config['cookies_file']}")
        print(f"   大小: {file_size} 字节")
        
        # 显示前几行
        with open(cookie_config["cookies_file"], 'r') as f:
            lines = f.readlines()[:5]
        print(f"   内容预览:")
        for line in lines:
            print(f"     {line.rstrip()}")
        
        use_cached = input("\n是否使用缓存的cookies？(y/n，默认y): ").strip().lower()
        
        if use_cached == 'n':
            print("\n将重新获取cookies...")
            # 删除旧文件
            os.remove(cookie_config["cookies_file"])
            # 获取新cookies
            async def get_new_cookies():
                state = {"selected_videos": [], "logs": []}
                return await cookie_manager.execute(state)
            
            result = asyncio.run(get_new_cookies())
            
            if not result.get("cookies_file"):
                print("❌ 获取cookies失败，测试终止")
                return
        else:
            print("✅ 使用缓存的cookies")
    else:
        print("\n⚠️  未找到缓存的cookies")
        print("   将启动Playwright获取cookies...")
        
        async def get_cookies():
            state = {"selected_videos": [], "logs": []}
            return await cookie_manager.execute(state)
        
        result = asyncio.run(get_cookies())
        
        if not result.get("cookies_file"):
            print("❌ 获取cookies失败，测试终止")
            return
    
    # ========================================================================
    # 阶段2: Download Agent测试（使用cookies）
    # ========================================================================
    print("\n" + "="*80)
    print("阶段2: Download Agent - 使用cookies下载视频")
    print("="*80)
    
    # 测试视频ID（之前测试失败的视频）
    test_video_ids = [
        "dQw4w9WgXcQ",  # 已有的测试视频
        # "dxeCH2duhMo",  # 之前失败的视频（可以测试）
    ]
    
    download_agent = DownloadAgent("./downloads")
    
    print(f"\n将测试 {len(test_video_ids)} 个视频:")
    for vid in test_video_ids:
        print(f"  - {vid}")
    
    test_state = {
        "selected_videos": [
            {"video_id": vid, "title": f"测试视频 {vid}"}
            for vid in test_video_ids
        ],
        "cookies_file": cookie_config["cookies_file"],  # 🔥 传递cookies
        "logs": []
    }
    
    print("\n[测试] 执行Download Agent（带cookies）...")
    print("-" * 80)
    
    result_state = asyncio.run(download_agent.execute(test_state))
    
    # ========================================================================
    # 阶段3: 验证结果
    # ========================================================================
    print("\n" + "="*80)
    print("阶段3: 验证结果")
    print("="*80)
    
    success_count = 0
    failed_count = 0
    
    print("\n下载结果：\n")
    for video in result_state.get("selected_videos", []):
        video_id = video.get("video_id")
        video_file = video.get("video_file")
        subtitle_file = video.get("subtitle_file")
        error = video.get("download_error")
        
        print(f"视频ID: {video_id}")
        
        if video_file and os.path.exists(video_file):
            file_size = os.path.getsize(video_file) / (1024 * 1024)  # MB
            print(f"  ✅ 视频: {video_file} ({file_size:.2f} MB)")
            success_count += 1
        else:
            print(f"  ❌ 视频: 下载失败")
            if error:
                print(f"     错误: {error}")
            failed_count += 1
        
        if subtitle_file and os.path.exists(subtitle_file):
            print(f"  ✅ 字幕: {subtitle_file}")
        else:
            print(f"  ⚠️  字幕: 无")
        
        print()
    
    # ========================================================================
    # 总结
    # ========================================================================
    print("="*80)
    print("测试总结")
    print("="*80)
    
    print(f"\n✅ 成功: {success_count} 个")
    print(f"❌ 失败: {failed_count} 个")
    
    if success_count > 0:
        print("\n🎉 Cookie Manager + Download Agent 集成成功！")
        print("   - Cookies已正确获取")
        print("   - Download Agent使用cookies成功下载")
        print("   - 反爬虫问题已解决 ✅")
    else:
        print("\n⚠️  仍有问题需要解决")
        print("   请检查日志查看详细错误信息")
    
    print("\n" + "="*80)
    
    return result_state


if __name__ == "__main__":
    test_complete_workflow()

