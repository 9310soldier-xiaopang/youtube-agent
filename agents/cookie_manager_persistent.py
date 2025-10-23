#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Cookie Manager Agent - 持久化版本

核心改进：
1. 🔥 使用Playwright持久化上下文（Persistent Context）
2. 🔥 用户只需登录一次，后续永久有效
3. 🔥 支持LangGraph MCP集成（可扩展）

方案对比：
- 方案A：Playwright持久化上下文（简单直接）
- 方案B：Playwright MCP Server（LangGraph MCP集成）
"""

import os
import json
import logging
import asyncio
import time
from typing import Dict, Any, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class CookieManagerPersistent:
    """
    Cookie Manager - 持久化实现
    
    核心功能：
    1. 🔥 Persistent Context：保留浏览器会话
    2. 🔥 用户只登录一次
    3. 🔥 Cookies永久有效
    4. 🔥 支持多种实现方式（可配置）
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.cookies_file = config.get("cookies_file", "./downloads/youtube_cookies.txt")
        self.user_data_dir = config.get("user_data_dir", "./chrome_user_data")
        self.implementation = config.get("cookie_implementation", "persistent_context")  # persistent_context / mcp
        
        os.makedirs(os.path.dirname(self.cookies_file), exist_ok=True)
        os.makedirs(self.user_data_dir, exist_ok=True)
        
        logger.info(f"[Cookie Manager] 初始化完成")
        logger.info(f"[Cookie Manager] 实现方式: {self.implementation}")
        logger.info(f"[Cookie Manager] Cookies文件: {self.cookies_file}")
        logger.info(f"[Cookie Manager] 用户数据目录: {self.user_data_dir}")
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """执行Cookie获取"""
        logger.info("[Cookie Manager] ========== 开始Cookie管理 ==========")
        
        try:
            # 检查是否已有有效的cookies文件
            if self._has_valid_cookies():
                logger.info("[Cookie Manager] ✅ 已存在有效cookies")
                state["cookies_file"] = self.cookies_file
                return state
            
            # 根据配置选择实现方式
            if self.implementation == "persistent_context":
                result = await self._extract_cookies_with_persistent_context()
            elif self.implementation == "mcp":
                result = await self._extract_cookies_with_mcp()
            else:
                raise ValueError(f"未知的实现方式: {self.implementation}")
            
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
    
    async def _extract_cookies_with_persistent_context(self) -> Dict[str, Any]:
        """
        方案A：使用Playwright持久化上下文
        
        优点：
        - ✅ 简单直接，不需要额外进程
        - ✅ 用户只登录一次
        - ✅ 后续运行自动保留登录状态
        """
        try:
            from playwright.async_api import async_playwright
            
            logger.info("[Persistent Context] 启动持久化浏览器...")
            
            async with async_playwright() as p:
                # 🔥 关键：使用launch_persistent_context
                context = await p.chromium.launch_persistent_context(
                    user_data_dir=self.user_data_dir,  # 用户数据目录
                    headless=False,  # 可见模式
                    args=[
                        '--disable-blink-features=AutomationControlled',
                        '--disable-dev-shm-usage'
                    ],
                    user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    viewport={'width': 1280, 'height': 800}
                )
                
                # 检查是否已登录
                is_logged_in = await self._check_youtube_login(context)
                
                if not is_logged_in:
                    logger.info("[Persistent Context] 首次运行，需要登录")
                    
                    # 打开页面
                    page = context.pages[0] if context.pages else await context.new_page()
                    await page.goto('https://www.youtube.com', wait_until='networkidle')
                    
                    # 引导用户登录
                    print("\n" + "="*80)
                    print("🔥 浏览器已打开（持久化模式）")
                    print("="*80)
                    print("\n请执行以下步骤：")
                    print("  1. 在打开的浏览器中点击右上角的「登录」按钮")
                    print("  2. 使用您的Google账号登录YouTube")
                    print("  3. 登录成功后，回到终端按Enter键")
                    print("\n💡 提示：此次登录后，以后运行都不需要再登录！")
                    print("="*80 + "\n")
                    
                    # 等待用户完成登录
                    await asyncio.get_event_loop().run_in_executor(
                        None, 
                        input, 
                        "✅ 已登录完成？按Enter继续..."
                    )
                else:
                    logger.info("[Persistent Context] ✅ 已登录，直接使用")
                
                # 提取cookies
                logger.info("[Persistent Context] 提取cookies...")
                cookies = await context.cookies()
                
                if not cookies:
                    await context.close()
                    return {
                        "success": False,
                        "error": "未能获取cookies"
                    }
                
                # 转换为Netscape格式
                netscape_cookies = self._convert_cookies_to_netscape(cookies)
                
                # 保存cookies
                with open(self.cookies_file, 'w') as f:
                    f.write(netscape_cookies)
                
                logger.info(f"[Persistent Context] ✅ Cookies已保存: {len(cookies)} 个")
                
                await context.close()
                
                return {
                    "success": True,
                    "cookies_count": len(cookies),
                    "cookies_file": self.cookies_file
                }
                
        except Exception as e:
            logger.error(f"[Persistent Context] ❌ 失败: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }
    
    async def _extract_cookies_with_mcp(self) -> Dict[str, Any]:
        """
        方案B：使用Playwright MCP Server（通过LangGraph MCP集成）
        
        优点：
        - ✅ 符合LangGraph MCP架构
        - ✅ 可扩展（可切换不同MCP Server）
        - ❓ 需要额外的MCP Server进程
        """
        try:
            from langchain_mcp_adapters.client import load_mcp_tools, create_session, StdioConnection
            
            logger.info("[MCP] 连接Playwright MCP Server...")
            
            # 创建MCP连接
            connection = StdioConnection(
                command="npx",
                args=["@playwright/mcp"]
            )
            
            async with create_session(connection) as session:
                logger.info("[MCP] 加载工具...")
                tools = await load_mcp_tools(session)
                
                logger.info(f"[MCP] 可用工具: {[t.name for t in tools]}")
                
                # TODO: 使用MCP工具操作浏览器
                # 这里需要根据@playwright/mcp提供的具体工具来实现
                
                return {
                    "success": False,
                    "error": "MCP实现待完成"
                }
                
        except Exception as e:
            logger.error(f"[MCP] ❌ 失败: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }
    
    async def _check_youtube_login(self, context) -> bool:
        """检查YouTube是否已登录"""
        try:
            cookies = await context.cookies()
            
            # 检查是否有YouTube的关键cookie（如SAPISID、SSID等）
            youtube_cookies = [c for c in cookies if 'youtube.com' in c.get('domain', '')]
            
            # 简单判断：如果有YouTube cookies，认为已登录
            if len(youtube_cookies) > 10:  # 登录后通常有很多cookies
                logger.info(f"[Check Login] 检测到 {len(youtube_cookies)} 个YouTube cookies")
                return True
            
            return False
            
        except Exception as e:
            logger.warning(f"[Check Login] 检查失败: {e}")
            return False
    
    def _convert_cookies_to_netscape(self, cookies: list) -> str:
        """转换cookies为Netscape格式（yt-dlp兼容）"""
        lines = ["# Netscape HTTP Cookie File"]
        
        for cookie in cookies:
            # 只保留YouTube相关的cookies
            domain = cookie.get('domain', '')
            if 'youtube.com' not in domain and 'google.com' not in domain:
                continue
            
            flag = 'TRUE' if domain.startswith('.') else 'FALSE'
            path = cookie.get('path', '/')
            secure = 'TRUE' if cookie.get('secure', False) else 'FALSE'
            
            # 过期时间
            expires = cookie.get('expires', -1)
            if expires == -1:
                expires = int(time.time()) + 365 * 24 * 3600
            
            name = cookie.get('name', '')
            value = cookie.get('value', '')
            
            line = f"{domain}\t{flag}\t{path}\t{secure}\t{int(expires)}\t{name}\t{value}"
            lines.append(line)
        
        return '\n'.join(lines)
    
    def _has_valid_cookies(self) -> bool:
        """检查是否已有有效cookies"""
        if not os.path.exists(self.cookies_file):
            return False
        
        if os.path.getsize(self.cookies_file) == 0:
            return False
        
        # 读取并验证cookies
        try:
            with open(self.cookies_file, 'r') as f:
                content = f.read()
                # 简单验证：应该包含YouTube的关键cookie
                if 'youtube.com' in content or 'google.com' in content:
                    return True
        except Exception as e:
            logger.warning(f"[Check Cookies] 读取失败: {e}")
        
        return False


async def cookie_manager_persistent_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    LangGraph节点：Cookie Manager（持久化版本）
    
    这个节点会：
    1. 检查是否已有有效cookies
    2. 如果没有，引导用户登录（只需一次）
    3. 提取并保存cookies
    4. 将cookies_file路径写入state
    """
    config = state.get("config", {})
    
    manager = CookieManagerPersistent(config)
    return await manager.execute(state)


# 使用示例
if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
    
    async def test():
        state = {
            "config": {
                "cookies_file": "./downloads/youtube_cookies.txt",
                "user_data_dir": "./chrome_user_data",
                "cookie_implementation": "persistent_context"  # 或 "mcp"
            }
        }
        
        result = await cookie_manager_persistent_node(state)
        print(f"\n结果: {result.get('cookies_file')}")
    
    asyncio.run(test())

