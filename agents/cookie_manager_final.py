#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Cookie Manager Agent - 最终版本：利用LangGraph + Playwright实现

完整方案：
1. 使用Playwright自动打开浏览器
2. 用户手动登录YouTube
3. 自动提取cookies并保存为Netscape格式
4. Download Agent使用cookies规避反爬虫
"""

import os
import json
import logging
import asyncio
import time
from typing import Dict, Any, Optional
from playwright.async_api import async_playwright

logger = logging.getLogger(__name__)


class CookieManagerFinal:
    """
    Cookie Manager - 最终实现
    
    核心功能：
    1. 🔥 使用Playwright自动化浏览器
    2. 🔥 引导用户登录YouTube
    3. 🔥 自动提取cookies
    4. 🔥 保存为Netscape格式（yt-dlp兼容）
    5. 🔥 缓存机制避免重复登录
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.cookies_file = config.get("cookies_file", "./downloads/youtube_cookies.txt")
        self.cache_duration = config.get("cookie_cache_duration", 3600 * 24)  # 24小时
        
        os.makedirs(os.path.dirname(self.cookies_file), exist_ok=True)
        
        logger.info(f"[Cookie Manager] 初始化完成")
        logger.info(f"[Cookie Manager] Cookies文件: {self.cookies_file}")
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """执行Cookie获取"""
        logger.info("[Cookie Manager] ========== 开始获取YouTube Cookies ==========")
        
        try:
            # 1. 检查缓存
            if self._is_cookies_valid():
                logger.info("[Cookie Manager] ✅ 使用缓存的cookies")
                state["cookies_file"] = self.cookies_file
                return state
            
            # 2. 使用Playwright提取cookies
            logger.info("[Cookie Manager] 🔥 启动Playwright提取cookies...")
            result = await self._extract_cookies_with_playwright()
            
            if result["success"]:
                state["cookies_file"] = result["cookies_file"]
                logger.info(f"[Cookie Manager] ✅ 成功: {result['cookies_count']} 个cookies")
            else:
                logger.warning(f"[Cookie Manager] ⚠️  失败: {result.get('error')}")
                state["cookies_file"] = None
            
            return state
            
        except Exception as e:
            logger.error(f"[Cookie Manager] ❌ 执行失败: {e}", exc_info=True)
            state["cookies_file"] = None
            return state
    
    async def _extract_cookies_with_playwright(self) -> Dict[str, Any]:
        """使用Playwright提取cookies"""
        try:
            logger.info("[Playwright] 启动浏览器...")
            
            async with async_playwright() as p:
                # 启动Chromium（可见模式）
                browser = await p.chromium.launch(
                    headless=False,  # 用户可见
                    args=[
                        '--disable-blink-features=AutomationControlled',
                        '--disable-dev-shm-usage'
                    ]
                )
                
                # 创建浏览器上下文
                context = await browser.new_context(
                    user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    viewport={'width': 1280, 'height': 800}
                )
                
                page = await context.new_page()
                
                # 打开YouTube
                logger.info("[Playwright] 导航到YouTube...")
                await page.goto('https://www.youtube.com', wait_until='networkidle')
                
                # 等待用户登录
                print("\n" + "="*80)
                print("🔥 浏览器已打开（Playwright）")
                print("="*80)
                print("\n请执行以下步骤：")
                print("  1. 在打开的浏览器中点击右上角的「登录」按钮")
                print("  2. 使用您的Google账号登录YouTube")
                print("  3. 登录成功后，回到终端按Enter键")
                print("\n" + "="*80 + "\n")
                
                # 等待用户完成登录
                await asyncio.get_event_loop().run_in_executor(
                    None, 
                    input, 
                    "✅ 已登录完成？按Enter继续..."
                )
                
                # 提取cookies
                logger.info("[Playwright] 提取cookies...")
                cookies = await context.cookies()
                
                if not cookies:
                    await browser.close()
                    return {
                        "success": False,
                        "error": "未找到cookies，请确保已登录"
                    }
                
                # 转换为Netscape格式
                logger.info(f"[Playwright] 转换 {len(cookies)} 个cookies为Netscape格式...")
                netscape_cookies = self._convert_to_netscape(cookies)
                
                # 保存到文件
                with open(self.cookies_file, 'w') as f:
                    f.write(netscape_cookies)
                
                logger.info(f"[Playwright] ✅ Cookies已保存到: {self.cookies_file}")
                
                # 关闭浏览器
                await browser.close()
                
                return {
                    "success": True,
                    "cookies_count": len(cookies),
                    "cookies_file": self.cookies_file
                }
                
        except Exception as e:
            logger.error(f"[Playwright] 提取失败: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }
    
    def _convert_to_netscape(self, cookies) -> str:
        """
        转换为Netscape格式（yt-dlp兼容）
        
        格式: domain  flag  path  secure  expiration  name  value
        """
        lines = [
            "# Netscape HTTP Cookie File",
            "# This file was generated by Cookie Manager",
            ""
        ]
        
        for cookie in cookies:
            domain = cookie.get('domain', '')
            flag = 'TRUE' if domain.startswith('.') else 'FALSE'
            path = cookie.get('path', '/')
            secure = 'TRUE' if cookie.get('secure', False) else 'FALSE'
            
            # 过期时间
            expires = cookie.get('expires', -1)
            if expires == -1:
                # Session cookie，设置为1年后
                expires = int(time.time()) + 365 * 24 * 3600
            
            name = cookie.get('name', '')
            value = cookie.get('value', '')
            
            line = f"{domain}\t{flag}\t{path}\t{secure}\t{int(expires)}\t{name}\t{value}"
            lines.append(line)
        
        return '\n'.join(lines)
    
    def _is_cookies_valid(self) -> bool:
        """检查cookies缓存是否有效"""
        if not os.path.exists(self.cookies_file):
            return False
        
        # 检查文件修改时间
        file_mtime = os.path.getmtime(self.cookies_file)
        current_time = time.time()
        
        if current_time - file_mtime > self.cache_duration:
            logger.info("[Cookie Manager] Cookies已过期")
            return False
        
        # 检查文件大小
        if os.path.getsize(self.cookies_file) == 0:
            logger.warning("[Cookie Manager] Cookies文件为空")
            return False
        
        return True


# ============================================================================
# LangGraph Node包装
# ============================================================================

def cookie_manager_final_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """LangGraph节点包装"""
    config = {
        "cookies_file": "./downloads/youtube_cookies.txt",
        "cookie_cache_duration": 3600 * 24
    }
    
    agent = CookieManagerFinal(config)
    return asyncio.run(agent.execute(state))


# ============================================================================
# 测试代码
# ============================================================================

async def test_cookie_manager():
    """测试Cookie Manager"""
    print("="*80)
    print("Cookie Manager 测试")
    print("="*80)
    
    config = {
        "cookies_file": "./downloads/youtube_cookies.txt",
        "cookie_cache_duration": 3600 * 24
    }
    
    agent = CookieManagerFinal(config)
    
    test_state = {
        "selected_videos": [{"video_id": "test", "title": "测试视频"}],
        "logs": []
    }
    
    print("\n[测试] 执行Cookie Manager...")
    result_state = await agent.execute(test_state)
    
    print("\n" + "="*80)
    print("测试结果")
    print("="*80)
    print(f"Cookies文件: {result_state.get('cookies_file')}")
    
    if result_state.get('cookies_file'):
        print(f"✅ Cookies获取成功")
        print(f"   文件位置: {result_state['cookies_file']}")
        
        # 显示文件前几行
        with open(result_state['cookies_file'], 'r') as f:
            lines = f.readlines()[:10]
        print(f"   文件内容预览（前10行）:")
        for line in lines:
            print(f"     {line.rstrip()}")
    else:
        print("❌ Cookies获取失败")
    
    return result_state


# 🔥 LangGraph Agent函数（符合workflow规范）
def cookie_manager_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Cookie Manager Agent的同步包装函数
    
    用于LangGraph workflow集成
    """
    import asyncio
    
    # 从state获取配置
    config = state.get("config", {})
    cookies_file = config.get("output_dirs", {}).get("downloads", "./downloads") + "/youtube_cookies.txt"
    
    # 创建agent实例
    agent_config = {
        "cookies_file": cookies_file,
        "cookie_cache_duration": 3600 * 24  # 24小时
    }
    agent = CookieManagerFinal(agent_config)
    
    # 执行异步任务
    loop = asyncio.get_event_loop()
    result_state = loop.run_until_complete(agent.execute(state))
    
    return result_state


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    asyncio.run(test_cookie_manager())

