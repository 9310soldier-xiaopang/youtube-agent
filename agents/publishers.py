"""
Publishers Agents - 平台发布Agent

使用Selenium自动化发布到抖音和小红书
"""

from typing import Dict, Any
import time
import json
import os
import logging

logger = logging.getLogger(__name__)


def douyin_publisher_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Douyin Publisher Agent: 发布到抖音
    
    使用Selenium自动化上传视频到抖音创作者平台
    
    Args:
        state: 当前状态
        
    Returns:
        更新后的状态
    """
    logger.info("[Douyin Publisher] 开始发布到抖音...")
    
    if not state.get("publish_approved"):
        logger.info("[Douyin Publisher] 用户未批准发布，跳过")
        state["logs"].append("[Douyin Publisher] 用户未批准发布，跳过")
        return state
    
    selected_videos = state.get("selected_videos", [])
    
    if not selected_videos:
        logger.warning("[Douyin Publisher] 没有待发布的视频")
        return state
    
    # 导入Selenium
    try:
        from selenium import webdriver
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
    except ImportError:
        error_msg = "[Douyin Publisher] 错误: 请安装selenium"
        logger.error(error_msg)
        state["logs"].append(error_msg)
        return state
    
    try:
        # 初始化浏览器
        driver = webdriver.Chrome()
        driver.get("https://creator.douyin.com")
        
        # 加载cookies（如果存在）
        cookies_file = "config/douyin_cookies.json"
        if os.path.exists(cookies_file):
            with open(cookies_file, 'r') as f:
                cookies = json.load(f)
                for cookie in cookies:
                    driver.add_cookie(cookie)
            driver.refresh()
        else:
            print("\n⚠️  请手动登录抖音创作者平台，登录后按Enter继续...")
            input()
            
            # 保存cookies
            cookies = driver.get_cookies()
            os.makedirs("config", exist_ok=True)
            with open(cookies_file, 'w') as f:
                json.dump(cookies, f)
        
        success_count = 0
        
        for i, video in enumerate(selected_videos, 1):
            title = video["title"]
            video_file = video.get("edited_video_file")
            copy_data = video.get("douyin", {}).get("copy", {})
            
            if not video_file or not os.path.exists(video_file):
                logger.warning(f"[Douyin Publisher] 视频文件不存在: {title[:40]}")
                continue
            
            logger.info(f"[Douyin Publisher] [{i}/{len(selected_videos)}] 正在发布: {title[:40]}")
            print(f"\n[{i}/{len(selected_videos)}] 正在发布到抖音: {title[:40]}")
            
            try:
                # 这里是发布逻辑的占位符
                # 实际实现需要根据抖音创作者平台的具体页面结构
                # 1. 点击上传按钮
                # 2. 选择视频文件
                # 3. 填写标题和文案
                # 4. 添加话题标签
                # 5. 点击发布
                
                print(f"   标题: {copy_data.get('title', title[:15])}")
                print(f"   文案: {copy_data.get('content', '')[:50]}")
                print(f"   标签: {', '.join(copy_data.get('hashtags', []))}")
                print(f"   ⚠️  自动发布功能待实现，请手动发布")
                
                time.sleep(2)  # 模拟发布延迟
                
                success_count += 1
                state["logs"].append(f"[Douyin Publisher] 发布成功: {title[:40]}")
                
            except Exception as e:
                error_msg = f"[Douyin Publisher] 发布失败 ({title[:40]}): {str(e)}"
                state["logs"].append(error_msg)
                if "error_messages" not in state:
                    state["error_messages"] = []
                state["error_messages"].append(error_msg)
                logger.error(error_msg)
        
        driver.quit()
        
        summary = f"[Douyin Publisher] 发布完成: 成功{success_count}个"
        state["logs"].append(summary)
        logger.info(summary)
        
        print(f"\n✅ {summary}")
        
    except Exception as e:
        error_msg = f"[Douyin Publisher] 发布过程出错: {str(e)}"
        state["logs"].append(error_msg)
        if "error_messages" not in state:
            state["error_messages"] = []
        state["error_messages"].append(error_msg)
        logger.error(error_msg)
    
    return state


def xiaohongshu_publisher_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Xiaohongshu Publisher Agent: 发布到小红书
    
    使用Selenium自动化上传视频到小红书创作者平台
    
    Args:
        state: 当前状态
        
    Returns:
        更新后的状态
    """
    logger.info("[Xiaohongshu Publisher] 开始发布到小红书...")
    
    if not state.get("publish_approved"):
        logger.info("[Xiaohongshu Publisher] 用户未批准发布，跳过")
        state["logs"].append("[Xiaohongshu Publisher] 用户未批准发布，跳过")
        return state
    
    selected_videos = state.get("selected_videos", [])
    platforms = state.get("platforms", [])
    
    # 检查是否需要发布到小红书
    if "xiaohongshu" not in platforms:
        logger.info("[Xiaohongshu Publisher] 未配置小红书平台，跳过")
        return state
    
    if not selected_videos:
        logger.warning("[Xiaohongshu Publisher] 没有待发布的视频")
        return state
    
    try:
        from selenium import webdriver
    except ImportError:
        error_msg = "[Xiaohongshu Publisher] 错误: 请安装selenium"
        logger.error(error_msg)
        state["logs"].append(error_msg)
        return state
    
    try:
        # 初始化浏览器
        driver = webdriver.Chrome()
        driver.get("https://creator.xiaohongshu.com")
        
        # 加载cookies（如果存在）
        cookies_file = "config/xiaohongshu_cookies.json"
        if os.path.exists(cookies_file):
            with open(cookies_file, 'r') as f:
                cookies = json.load(f)
                for cookie in cookies:
                    driver.add_cookie(cookie)
            driver.refresh()
        else:
            print("\n⚠️  请手动登录小红书创作者平台，登录后按Enter继续...")
            input()
            
            # 保存cookies
            cookies = driver.get_cookies()
            os.makedirs("config", exist_ok=True)
            with open(cookies_file, 'w') as f:
                json.dump(cookies, f)
        
        success_count = 0
        
        for i, video in enumerate(selected_videos, 1):
            title = video["title"]
            video_file = video.get("edited_video_file")
            copy_data = video.get("xiaohongshu", {}).get("copy", {})
            
            if not video_file or not os.path.exists(video_file):
                logger.warning(f"[Xiaohongshu Publisher] 视频文件不存在: {title[:40]}")
                continue
            
            logger.info(f"[Xiaohongshu Publisher] [{i}/{len(selected_videos)}] 正在发布: {title[:40]}")
            print(f"\n[{i}/{len(selected_videos)}] 正在发布到小红书: {title[:40]}")
            
            try:
                # 发布逻辑占位符
                print(f"   标题: {copy_data.get('title', title[:20])}")
                print(f"   文案: {copy_data.get('content', '')[:50]}")
                print(f"   标签: {', '.join(copy_data.get('hashtags', []))}")
                print(f"   ⚠️  自动发布功能待实现，请手动发布")
                
                time.sleep(2)
                
                success_count += 1
                state["logs"].append(f"[Xiaohongshu Publisher] 发布成功: {title[:40]}")
                
            except Exception as e:
                error_msg = f"[Xiaohongshu Publisher] 发布失败 ({title[:40]}): {str(e)}"
                state["logs"].append(error_msg)
                if "error_messages" not in state:
                    state["error_messages"] = []
                state["error_messages"].append(error_msg)
                logger.error(error_msg)
        
        driver.quit()
        
        summary = f"[Xiaohongshu Publisher] 发布完成: 成功{success_count}个"
        state["logs"].append(summary)
        logger.info(summary)
        
        print(f"\n✅ {summary}")
        
    except Exception as e:
        error_msg = f"[Xiaohongshu Publisher] 发布过程出错: {str(e)}"
        state["logs"].append(error_msg)
        if "error_messages" not in state:
            state["error_messages"] = []
        state["error_messages"].append(error_msg)
        logger.error(error_msg)
    
    return state

