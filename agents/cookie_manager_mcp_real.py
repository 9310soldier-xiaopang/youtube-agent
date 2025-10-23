#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Cookie Manager Agent - 真正的MCP实现

使用LangGraph的MCP集成能力，支持两种MCP Server：
1. chrome-devtools-mcp: 连接到已运行的Chrome浏览器
2. @playwright/mcp: 使用Playwright自动化

用户配置的MCP Server：
- chrome-devtools: /Users/weixiaofeng/.nvm/versions/node/v22.20.0/bin/npx -y chrome-devtools-mcp@latest
- Playwright: npx @playwright/mcp@latest
"""

import os
import json
import logging
import time
import asyncio
from typing import Dict, Any, Optional, List

logger = logging.getLogger(__name__)


class CookieManagerMCP:
    """
    Cookie Manager - MCP实现
    
    核心特点：
    1. 🔥 基于LangGraph的MCP集成
    2. 🔥 支持两种MCP Server（可配置切换）
    3. 🔥 标准化的工具调用接口
    4. 🔥 可扩展架构
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.cookies_file = config.get("cookies_file", "./downloads/youtube_cookies.txt")
        self.mcp_server = config.get("mcp_server", "chrome-devtools")  # chrome-devtools / playwright
        self.cdp_port = config.get("cdp_port", 9222)
        
        os.makedirs(os.path.dirname(self.cookies_file), exist_ok=True)
        
        logger.info(f"[Cookie Manager MCP] 初始化完成")
        logger.info(f"[Cookie Manager MCP] MCP Server: {self.mcp_server}")
        logger.info(f"[Cookie Manager MCP] Cookies文件: {self.cookies_file}")
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """执行Cookie获取"""
        logger.info("[Cookie Manager MCP] ========== 开始MCP Cookie管理 ==========")
        
        try:
            # 检查是否已有有效cookies
            if self._has_valid_cookies():
                logger.info("[Cookie Manager MCP] ✅ 已存在有效cookies")
                state["cookies_file"] = self.cookies_file
                return state
            
            # 根据配置选择MCP Server
            if self.mcp_server == "chrome-devtools":
                result = await self._extract_cookies_chrome_devtools_mcp()
            elif self.mcp_server == "playwright":
                result = await self._extract_cookies_playwright_mcp()
            else:
                raise ValueError(f"未知的MCP Server: {self.mcp_server}")
            
            if result["success"]:
                state["cookies_file"] = result["cookies_file"]
                logger.info(f"[Cookie Manager MCP] ✅ 成功: {result['cookies_count']} 个cookies")
            else:
                logger.warning(f"[Cookie Manager MCP] ⚠️  失败: {result.get('error')}")
                state["cookies_file"] = None
            
            return state
            
        except Exception as e:
            logger.error(f"[Cookie Manager MCP] ❌ 执行失败: {e}", exc_info=True)
            state["cookies_file"] = None
            return state
    
    async def _extract_cookies_chrome_devtools_mcp(self) -> Dict[str, Any]:
        """
        方案1: 使用chrome-devtools MCP Server
        
        优点：
        - ✅ 连接到用户已运行的Chrome
        - ✅ 利用用户已登录的状态
        - ✅ 不需要打开新窗口
        """
        try:
            from langchain_mcp_adapters.client import (
                load_mcp_tools,
                create_session,
                StdioConnection
            )
            
            logger.info("[MCP Chrome DevTools] 连接MCP Server...")
            
            # 配置连接（基于用户的mcp.json）
            connection = StdioConnection(
                command="/Users/weixiaofeng/.nvm/versions/node/v22.20.0/bin/npx",
                args=["-y", "chrome-devtools-mcp@latest"]
            )
            
            logger.info("[MCP Chrome DevTools] 创建会话...")
            async with create_session(connection) as session:
                logger.info("[MCP Chrome DevTools] 加载工具...")
                tools = await load_mcp_tools(session)
                
                if not tools:
                    return {
                        "success": False,
                        "error": "未找到chrome-devtools MCP工具"
                    }
                
                logger.info(f"[MCP Chrome DevTools] 可用工具: {[t.name for t in tools]}")
                
                # 引导用户
                print("\n" + "="*80)
                print("🔔 Chrome DevTools MCP 使用指南")
                print("="*80)
                print("\n前提条件：")
                print("  1. Chrome浏览器需要以调试模式启动")
                print(f"  2. 启动命令：chrome --remote-debugging-port={self.cdp_port}")
                print("  3. 在Chrome中打开YouTube并登录")
                print("\n" + "="*80 + "\n")
                
                input("✅ Chrome已启动并登录YouTube？按Enter继续...")
                
                # 查找获取cookies的工具
                # chrome-devtools-mcp可能提供的工具名称（需要实际测试）
                cookie_tool = None
                for tool in tools:
                    if 'cookie' in tool.name.lower() or 'get' in tool.name.lower():
                        cookie_tool = tool
                        break
                
                if not cookie_tool:
                    logger.warning(f"[MCP Chrome DevTools] 可用工具: {[t.name for t in tools]}")
                    return {
                        "success": False,
                        "error": "chrome-devtools MCP未提供cookie获取工具"
                    }
                
                logger.info(f"[MCP Chrome DevTools] 使用工具: {cookie_tool.name}")
                
                # 调用工具获取cookies
                # 具体参数需要根据工具的schema来定
                result = await cookie_tool.ainvoke({
                    "url": "https://www.youtube.com"
                })
                
                logger.info(f"[MCP Chrome DevTools] 工具返回: {result}")
                
                # 解析结果并保存cookies
                # TODO: 根据实际返回格式解析
                
                return {
                    "success": False,
                    "error": "chrome-devtools MCP实现待完善（需要实际测试工具）"
                }
                
        except Exception as e:
            logger.error(f"[MCP Chrome DevTools] ❌ 失败: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }
    
    async def _extract_cookies_playwright_mcp(self) -> Dict[str, Any]:
        """
        方案2: 使用Playwright MCP Server
        
        优点：
        - ✅ 完整的浏览器自动化
        - ✅ 标准化的MCP接口
        """
        try:
            from langchain_mcp_adapters.client import (
                load_mcp_tools,
                create_session,
                StdioConnection
            )
            
            logger.info("[MCP Playwright] 连接MCP Server...")
            
            # 配置连接（基于用户的mcp.json）
            connection = StdioConnection(
                command="npx",
                args=["@playwright/mcp@latest"]
            )
            
            logger.info("[MCP Playwright] 创建会话...")
            async with create_session(connection) as session:
                logger.info("[MCP Playwright] 加载工具...")
                tools = await load_mcp_tools(session)
                
                if not tools:
                    return {
                        "success": False,
                        "error": "未找到Playwright MCP工具"
                    }
                
                logger.info(f"[MCP Playwright] 可用工具: {[t.name for t in tools]}")
                
                # 查找需要的工具
                browser_launch = None
                browser_navigate = None
                browser_cookies = None
                
                for tool in tools:
                    name = tool.name.lower()
                    if 'launch' in name:
                        browser_launch = tool
                    elif 'navigate' in name:
                        browser_navigate = tool
                    elif 'cookie' in name:
                        browser_cookies = tool
                
                if not all([browser_launch, browser_navigate, browser_cookies]):
                    return {
                        "success": False,
                        "error": f"Playwright MCP缺少必要工具。可用: {[t.name for t in tools]}"
                    }
                
                logger.info("[MCP Playwright] 启动浏览器...")
                await browser_launch.ainvoke({
                    "browser_type": "chromium",
                    "headless": False
                })
                
                logger.info("[MCP Playwright] 导航到YouTube...")
                await browser_navigate.ainvoke({
                    "url": "https://www.youtube.com"
                })
                
                # 引导用户登录
                print("\n" + "="*80)
                print("🔥 浏览器已打开（Playwright MCP）")
                print("="*80)
                print("\n请执行以下步骤：")
                print("  1. 在打开的浏览器中点击右上角的「登录」按钮")
                print("  2. 使用您的Google账号登录YouTube")
                print("  3. 登录成功后，回到终端按Enter键")
                print("\n" + "="*80 + "\n")
                
                await asyncio.get_event_loop().run_in_executor(
                    None,
                    input,
                    "✅ 已登录完成？按Enter继续..."
                )
                
                logger.info("[MCP Playwright] 获取cookies...")
                cookies_result = await browser_cookies.ainvoke({
                    "url": "https://www.youtube.com"
                })
                
                logger.info(f"[MCP Playwright] Cookies结果: {cookies_result}")
                
                # 解析cookies并保存
                # TODO: 根据实际返回格式解析
                
                return {
                    "success": False,
                    "error": "Playwright MCP实现待完善（需要实际测试工具）"
                }
                
        except Exception as e:
            logger.error(f"[MCP Playwright] ❌ 失败: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }
    
    def _convert_cookies_to_netscape(self, cookies: List[Dict]) -> str:
        """转换cookies为Netscape格式（yt-dlp兼容）"""
        lines = ["# Netscape HTTP Cookie File"]
        
        for cookie in cookies:
            domain = cookie.get('domain', '')
            if 'youtube.com' not in domain and 'google.com' not in domain:
                continue
            
            flag = 'TRUE' if domain.startswith('.') else 'FALSE'
            path = cookie.get('path', '/')
            secure = 'TRUE' if cookie.get('secure', False) else 'FALSE'
            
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
        
        try:
            with open(self.cookies_file, 'r') as f:
                content = f.read()
                if 'youtube.com' in content or 'google.com' in content:
                    return True
        except Exception as e:
            logger.warning(f"[Check Cookies] 读取失败: {e}")
        
        return False


async def cookie_manager_mcp_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    LangGraph节点：Cookie Manager（MCP版本）
    
    配置项：
    - mcp_server: "chrome-devtools" 或 "playwright"
    - cookies_file: cookies保存路径
    - cdp_port: Chrome调试端口（仅chrome-devtools需要）
    """
    config = state.get("config", {})
    
    manager = CookieManagerMCP(config)
    return await manager.execute(state)


# 测试用例
if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
    
    async def test_chrome_devtools():
        """测试chrome-devtools MCP"""
        print("\n" + "="*80)
        print("测试chrome-devtools MCP")
        print("="*80 + "\n")
        
        state = {
            "config": {
                "cookies_file": "./downloads/youtube_cookies_cdp.txt",
                "mcp_server": "chrome-devtools",
                "cdp_port": 9222
            }
        }
        
        result = await cookie_manager_mcp_node(state)
        print(f"\n结果: {result.get('cookies_file')}")
    
    async def test_playwright():
        """测试Playwright MCP"""
        print("\n" + "="*80)
        print("测试Playwright MCP")
        print("="*80 + "\n")
        
        state = {
            "config": {
                "cookies_file": "./downloads/youtube_cookies_playwright.txt",
                "mcp_server": "playwright"
            }
        }
        
        result = await cookie_manager_mcp_node(state)
        print(f"\n结果: {result.get('cookies_file')}")
    
    # 选择测试哪个
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "playwright":
        asyncio.run(test_playwright())
    else:
        asyncio.run(test_chrome_devtools())

