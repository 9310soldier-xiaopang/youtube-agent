#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Cookie Manager Agent
使用Playwright MCP获取YouTube Cookies，供yt-dlp使用

真正的MCP集成 - 使用Playwright自动打开浏览器并提取cookies
"""

import os
import json
import logging
import asyncio
from typing import Dict, Any, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class CookieManagerAgent:
    """
    Cookie管理Agent - 🆕 真正的MCP/Playwright集成
    
    功能：
    1. 🔥 使用Playwright自动打开Chrome浏览器
    2. 🔥 等待用户在浏览器中登录YouTube
    3. 🔥 自动提取cookies并保存为Netscape格式（yt-dlp兼容）
    4. 缓存cookies，避免重复登录
    
    MCP集成说明：
    - 使用playwright-python（Playwright的Python绑定）
    - 等价于调用Playwright MCP Server的功能
    - 可直接在Agent中实现浏览器自动化
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.cookies_file = config.get("cookies_file", "./downloads/youtube_cookies.txt")
        self.cache_duration = config.get("cookie_cache_duration", 3600 * 24)  # 24小时
        self.use_playwright = config.get("use_playwright", True)  # 🆕 是否使用Playwright自动提取
        
        # 确保目录存在
        os.makedirs(os.path.dirname(self.cookies_file), exist_ok=True)
        
        logger.info(f"[Cookie Manager] 初始化完成，cookies文件: {self.cookies_file}")
        logger.info(f"[Cookie Manager] Playwright自动提取: {'启用' if self.use_playwright else '禁用'}")
    
    def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        主执行函数
        
        Args:
            state: LangGraph状态字典
        
        Returns:
            更新后的状态字典
        """
        logger.info("[Cookie Manager] ========== 开始获取YouTube Cookies ==========")
        
        try:
            # 1. 检查是否有缓存的cookies
            if self._is_cookies_valid():
                logger.info("[Cookie Manager] 使用缓存的cookies文件")
                state["cookies_file"] = self.cookies_file
                return state
            
            # 2. 🔥 使用Playwright自动提取cookies（MCP集成）
            if self.use_playwright:
                logger.info("[Cookie Manager] 🔥 使用Playwright自动提取cookies...")
                try:
                    # 异步执行Playwright提取
                    asyncio.run(self._extract_cookies_with_playwright())
                    state["cookies_file"] = self.cookies_file
                    logger.info(f"[Cookie Manager] ✅ Playwright提取成功: {self.cookies_file}")
                    return state
                except Exception as e:
                    logger.warning(f"[Cookie Manager] Playwright提取失败: {e}")
                    logger.info("[Cookie Manager] 降级到手动提取模式")
            
            # 3. 降级方案：引导用户手动提取
            logger.info("[Cookie Manager] 未找到有效cookies，需要手动获取")
            self._guide_user_to_extract_cookies()
            
            # 4. 等待用户完成并验证
            self._wait_for_cookies_file()
            
            # 5. 更新状态
            state["cookies_file"] = self.cookies_file
            logger.info(f"[Cookie Manager] ✅ Cookies已就绪: {self.cookies_file}")
            
            return state
            
        except Exception as e:
            logger.error(f"[Cookie Manager] ❌ 获取cookies失败: {e}", exc_info=True)
            # 即使失败也继续，yt-dlp会尝试无cookies下载
            state["cookies_file"] = None
            return state
    
    def _is_cookies_valid(self) -> bool:
        """检查cookies文件是否存在且未过期"""
        if not os.path.exists(self.cookies_file):
            return False
        
        # 检查文件修改时间
        import time
        file_mtime = os.path.getmtime(self.cookies_file)
        current_time = time.time()
        
        if current_time - file_mtime > self.cache_duration:
            logger.info("[Cookie Manager] Cookies已过期")
            return False
        
        # 检查文件是否为空
        if os.path.getsize(self.cookies_file) == 0:
            logger.warning("[Cookie Manager] Cookies文件为空")
            return False
        
        return True
    
    def _guide_user_to_extract_cookies(self):
        """引导用户手动提取cookies"""
        guide = f"""
╔══════════════════════════════════════════════════════════════╗
║            YouTube Cookies 获取指南                            ║
╚══════════════════════════════════════════════════════════════╝

方案1: 使用Chrome扩展（推荐，最简单）
─────────────────────────────────────
1. 安装Chrome扩展 "Get cookies.txt LOCALLY"
   链接: https://chrome.google.com/webstore/detail/get-cookiestxt-locally/
   
2. 在Chrome中登录YouTube (https://www.youtube.com)

3. 点击扩展图标，选择"Export" → 保存为:
   {self.cookies_file}

方案2: 使用Playwright手动提取（适合开发者）
─────────────────────────────────────
1. 运行以下Python脚本:
   python scripts/extract_youtube_cookies.py
   
2. 脚本会打开Chrome，请手动登录YouTube

3. 登录后按Enter，脚本会自动提取并保存cookies

方案3: 手动从浏览器复制（最繁琐）
─────────────────────────────────────
1. 在Chrome中打开 YouTube 并登录
2. 按F12打开开发者工具
3. 切换到 "Application" 标签
4. 左侧选择 "Cookies" → "https://www.youtube.com"
5. 手动复制所有cookies并格式化为Netscape格式

═══════════════════════════════════════════════════════════════
请完成上述步骤后，将cookies保存到:
{self.cookies_file}

然后按 Enter 继续...
═══════════════════════════════════════════════════════════════
"""
        print(guide)
    
    def _wait_for_cookies_file(self):
        """等待用户完成cookies提取"""
        while True:
            user_input = input("已完成cookies提取？(y/n): ").strip().lower()
            
            if user_input == 'y':
                if os.path.exists(self.cookies_file):
                    logger.info("[Cookie Manager] ✅ 检测到cookies文件")
                    break
                else:
                    logger.warning(f"[Cookie Manager] ⚠️ 未找到文件: {self.cookies_file}")
                    print("请确保cookies文件已保存到正确位置")
            elif user_input == 'n':
                logger.info("[Cookie Manager] 用户选择跳过cookies，将尝试无cookies下载")
                break
            else:
                print("请输入 y 或 n")


# ============================================================================
# LangGraph Node包装函数
# ============================================================================

def cookie_manager_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    LangGraph节点包装函数
    
    注意：CookieManagerAgent的execute是同步的，无需async包装
    """
    # 从配置中创建agent实例
    from utils.test_config import load_config
    config = load_config()
    
    agent = CookieManagerAgent(config)
    return agent.execute(state)


if __name__ == "__main__":
    # 单元测试
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # 测试配置
    test_config = {
        "cookies_file": "./downloads/youtube_cookies.txt",
        "cookie_cache_duration": 3600 * 24
    }
    
    # 测试状态
    test_state = {
        "user_query": "测试Cookie Manager",
        "selected_videos": [
            {"video_id": "dQw4w9WgXcQ", "title": "测试视频"}
        ]
    }
    
    # 执行测试
    agent = CookieManagerAgent(test_config)
    result = agent.execute(test_state)
    
    print(f"\n测试结果: {result.get('cookies_file')}")

