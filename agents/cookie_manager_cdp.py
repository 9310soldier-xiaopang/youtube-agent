#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Cookie Manager Agent - Chrome DevTools Protocol版本

核心特点：
1. 🔥 连接到用户已运行的Chrome浏览器
2. 🔥 用户只需在自己的Chrome中登录一次YouTube
3. 🔥 程序通过CDP获取cookies
4. 🔥 后续永久有效（只要Chrome不关闭）

使用步骤：
1. 用户手动启动Chrome（开启远程调试）：
   chrome --remote-debugging-port=9222
2. 用户在Chrome中登录YouTube
3. 运行程序，自动获取cookies
"""

import os
import json
import logging
import time
from typing import Dict, Any, Optional, List
import pychrome

logger = logging.getLogger(__name__)


class CookieManagerCDP:
    """
    Cookie Manager - Chrome DevTools Protocol实现
    
    核心优势：
    1. 🔥 利用用户已经登录的Chrome浏览器
    2. 🔥 不需要打开新的浏览器窗口
    3. 🔥 用户只登录一次，永久有效
    4. 🔥 支持所有Chrome扩展和插件
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.cookies_file = config.get("cookies_file", "./downloads/youtube_cookies.txt")
        self.cdp_host = config.get("cdp_host", "localhost")
        self.cdp_port = config.get("cdp_port", 9222)
        
        os.makedirs(os.path.dirname(self.cookies_file), exist_ok=True)
        
        logger.info(f"[Cookie Manager CDP] 初始化完成")
        logger.info(f"[Cookie Manager CDP] CDP地址: {self.cdp_host}:{self.cdp_port}")
        logger.info(f"[Cookie Manager CDP] Cookies文件: {self.cookies_file}")
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """执行Cookie获取"""
        logger.info("[Cookie Manager CDP] ========== 开始CDP Cookie管理 ==========")
        
        try:
            # 检查是否已有有效cookies
            if self._has_valid_cookies():
                logger.info("[Cookie Manager CDP] ✅ 已存在有效cookies")
                state["cookies_file"] = self.cookies_file
                return state
            
            # 通过CDP获取cookies
            result = self._extract_cookies_via_cdp()
            
            if result["success"]:
                state["cookies_file"] = result["cookies_file"]
                logger.info(f"[Cookie Manager CDP] ✅ 成功: {result['cookies_count']} 个cookies")
            else:
                logger.warning(f"[Cookie Manager CDP] ⚠️  失败: {result.get('error')}")
                state["cookies_file"] = None
            
            return state
            
        except Exception as e:
            logger.error(f"[Cookie Manager CDP] ❌ 执行失败: {e}", exc_info=True)
            state["cookies_file"] = None
            return state
    
    def _extract_cookies_via_cdp(self) -> Dict[str, Any]:
        """通过CDP获取cookies（同步方法）"""
        try:
            logger.info(f"[CDP] 连接到Chrome: {self.cdp_host}:{self.cdp_port}")
            
            # 创建Chrome浏览器实例
            browser = pychrome.Browser(url=f"http://{self.cdp_host}:{self.cdp_port}")
            
            # 获取所有标签页
            tabs = browser.list_tab()
            
            if not tabs:
                return {
                    "success": False,
                    "error": "未找到Chrome标签页，请确保Chrome正在运行"
                }
            
            logger.info(f"[CDP] 找到 {len(tabs)} 个标签页")
            
            # 查找YouTube标签页
            youtube_tab = None
            for tab in tabs:
                url = tab.get('url', '')
                if 'youtube.com' in url:
                    youtube_tab = tab
                    logger.info(f"[CDP] 找到YouTube标签页: {url}")
                    break
            
            # 如果没有YouTube标签页，使用第一个标签页
            if not youtube_tab:
                logger.info("[CDP] 未找到YouTube标签页，将引导您打开YouTube")
                youtube_tab = tabs[0]
            
            # 连接到标签页
            tab = browser.get_tab(youtube_tab['id'])
            tab.start()
            
            # 检查是否在YouTube页面
            current_url = youtube_tab.get('url', '')
            if 'youtube.com' not in current_url:
                logger.info(f"[CDP] 当前页面: {current_url}")
                print("\n" + "="*80)
                print("🔔 请在Chrome中打开YouTube")
                print("="*80)
                print("\n请执行以下步骤：")
                print("  1. 在您的Chrome浏览器中打开新标签页")
                print("  2. 访问 https://www.youtube.com")
                print("  3. 如果未登录，请点击右上角的「登录」按钮并登录")
                print("  4. 登录完成后，回到终端按Enter键")
                print("\n💡 提示：此次登录后，只要Chrome不关闭，以后都不需要再登录！")
                print("="*80 + "\n")
                
                input("✅ 已在Chrome中打开YouTube并登录？按Enter继续...")
            
            # 启用Network域
            tab.call_method("Network.enable")
            
            # 获取所有cookies
            response = tab.call_method("Network.getAllCookies")
            all_cookies = response.get('cookies', [])
            
            if not all_cookies:
                tab.stop()
                return {
                    "success": False,
                    "error": "未能获取cookies"
                }
            
            # 过滤YouTube相关cookies
            youtube_cookies = [
                c for c in all_cookies
                if 'youtube.com' in c.get('domain', '') or 'google.com' in c.get('domain', '')
            ]
            
            logger.info(f"[CDP] 获取到 {len(youtube_cookies)} 个YouTube cookies")
            
            # 转换为Netscape格式
            netscape_cookies = self._convert_cookies_to_netscape(youtube_cookies)
            
            # 保存cookies
            with open(self.cookies_file, 'w') as f:
                f.write(netscape_cookies)
            
            logger.info(f"[CDP] ✅ Cookies已保存: {self.cookies_file}")
            
            # 关闭连接
            tab.stop()
            
            return {
                "success": True,
                "cookies_count": len(youtube_cookies),
                "cookies_file": self.cookies_file
            }
            
        except ConnectionRefusedError:
            error_msg = (
                f"无法连接到Chrome CDP服务 ({self.cdp_host}:{self.cdp_port})\n"
                "请确保Chrome已启动并开启远程调试功能。\n"
                "启动命令（macOS）：\n"
                "  /Applications/Google\\ Chrome.app/Contents/MacOS/Google\\ Chrome --remote-debugging-port=9222\n"
                "启动命令（Windows）：\n"
                "  chrome.exe --remote-debugging-port=9222"
            )
            logger.error(f"[CDP] {error_msg}")
            return {
                "success": False,
                "error": error_msg
            }
            
        except Exception as e:
            logger.error(f"[CDP] ❌ 失败: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }
    
    def _convert_cookies_to_netscape(self, cookies: List[Dict]) -> str:
        """转换cookies为Netscape格式（yt-dlp兼容）"""
        lines = ["# Netscape HTTP Cookie File"]
        
        for cookie in cookies:
            domain = cookie.get('domain', '')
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
        
        try:
            with open(self.cookies_file, 'r') as f:
                content = f.read()
                if 'youtube.com' in content or 'google.com' in content:
                    return True
        except Exception as e:
            logger.warning(f"[Check Cookies] 读取失败: {e}")
        
        return False


def cookie_manager_cdp_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    LangGraph节点：Cookie Manager（CDP版本）
    
    前提条件：
    1. Chrome已启动并开启远程调试
    2. 用户在Chrome中已登录YouTube
    
    执行流程：
    1. 连接到Chrome CDP
    2. 获取YouTube cookies
    3. 保存为Netscape格式
    4. 将cookies_file路径写入state
    """
    config = state.get("config", {})
    
    manager = CookieManagerCDP(config)
    return manager.execute(state)


# 使用示例
if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
    
    def test():
        """同步测试"""
        state = {
            "config": {
                "cookies_file": "./downloads/youtube_cookies.txt",
                "cdp_host": "localhost",
                "cdp_port": 9222
            }
        }
        
        manager = CookieManagerCDP(state["config"])
        result = manager.execute(state)
        print(f"\n结果: {result.get('cookies_file')}")
    
    test()

