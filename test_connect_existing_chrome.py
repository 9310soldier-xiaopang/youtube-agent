#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
连接到已运行的Chrome浏览器获取Cookies

关键区别：
- 不由MCP打开新浏览器（会被YouTube检测为自动化）
- 连接到用户已经手动打开并登录的Chrome浏览器
- 这样YouTube不会显示安全警告

前提条件：
1. 用户手动启动Chrome（普通方式，不是自动化模式）
2. 用户在Chrome中登录YouTube
3. 程序通过CDP连接获取cookies
"""

import asyncio
import json
import time
import os
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def get_cookies_from_existing_chrome():
    """从已运行的Chrome浏览器获取cookies"""
    
    print("="*80)
    print("连接到已运行的Chrome浏览器")
    print("="*80)
    
    print("\n📋 使用步骤：")
    print("\n1️⃣  手动启动Chrome（普通方式，不是自动化）")
    print("   - macOS: 直接点击Chrome图标启动")
    print("   - 或命令：open -a 'Google Chrome'")
    print("\n2️⃣  在Chrome中打开YouTube并登录")
    print("   - 访问 https://www.youtube.com")
    print("   - 正常登录你的Google账号")
    print("   - 确保能看到右上角你的头像")
    print("\n3️⃣  启动Chrome的远程调试（在Chrome已运行的情况下）")
    print("   - 在终端执行以下命令启用远程调试：")
    print("   - /Applications/Google\\ Chrome.app/Contents/MacOS/Google\\ Chrome --remote-debugging-port=9222 &")
    print("   - 或者：先关闭Chrome，然后用调试模式重启")
    print("\n⚠️  重要：必须是普通方式启动的Chrome，不是自动化工具打开的！")
    print("="*80)
    
    # 自动继续，不需要手动确认
    print("\n✅ 开始连接Chrome...")
    
    try:
        # 使用HTTP直接获取标签页列表
        import requests
        import pychrome
        
        print("\n📡 连接到Chrome (localhost:9222)...")
        
        # 直接通过HTTP API获取标签页列表（返回标准字典）
        response = requests.get("http://localhost:9222/json")
        tabs = response.json()
        print(f"✅ 找到 {len(tabs)} 个标签页")
        
        # 查找YouTube标签页
        youtube_tab = None
        for i, tab in enumerate(tabs):
            url = tab.get('url', '')
            title = tab.get('title', '')
            print(f"  {i}: {title} - {url}")
            if 'youtube.com' in url:
                youtube_tab = tab
                print(f"  ✅ 找到YouTube标签页")
        
        if not youtube_tab:
            print("\n❌ 未找到YouTube标签页")
            print("💡 请确保在Chrome中打开了YouTube")
            return None
        
        # 连接到YouTube标签页
        print(f"\n🎯 连接到YouTube标签页...")
        # 使用webSocketDebuggerUrl直接连接
        tab = pychrome.Tab(ws_url=youtube_tab['webSocketDebuggerUrl'])
        tab.start()
        
        # 启用Network域
        tab.call_method("Network.enable")
        
        # 获取所有cookies
        print("\n🍪 获取cookies...")
        response = tab.call_method("Network.getAllCookies")
        all_cookies = response.get('cookies', [])
        
        # 过滤YouTube相关cookies
        youtube_cookies = [
            c for c in all_cookies
            if 'youtube.com' in c.get('domain', '') or 'google.com' in c.get('domain', '')
        ]
        
        print(f"✅ 获取到 {len(youtube_cookies)} 个YouTube cookies")
        
        if youtube_cookies:
            # 保存为Netscape格式
            cookies_file = "./downloads/youtube_cookies.txt"
            os.makedirs(os.path.dirname(cookies_file), exist_ok=True)
            
            netscape_cookies = convert_to_netscape(youtube_cookies)
            
            with open(cookies_file, 'w') as f:
                f.write(netscape_cookies)
            
            print(f"\n💾 Cookies已保存到: {cookies_file}")
            print(f"   文件大小: {os.path.getsize(cookies_file)} 字节")
            
            # 关闭连接
            tab.stop()
            
            return cookies_file
        else:
            print("\n⚠️  未获取到YouTube cookies")
            tab.stop()
            return None
            
    except ConnectionRefusedError:
        print("\n❌ 无法连接到Chrome")
        print("\n💡 解决方案：")
        print("  1. 确保Chrome正在运行")
        print("  2. 启动Chrome时添加远程调试参数：")
        print("     /Applications/Google\\ Chrome.app/Contents/MacOS/Google\\ Chrome --remote-debugging-port=9222")
        return None
        
    except Exception as e:
        logger.error(f"失败: {e}", exc_info=True)
        print(f"\n❌ 失败: {e}")
        return None


def convert_to_netscape(cookies):
    """转换cookies为Netscape格式"""
    lines = ["# Netscape HTTP Cookie File"]
    
    for cookie in cookies:
        domain = cookie.get('domain', '')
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


async def main():
    print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║                  从已运行的Chrome获取YouTube Cookies                          ║
╚══════════════════════════════════════════════════════════════════════════════╝

本方案的优势：
✅ 使用真实的用户Chrome浏览器（不是自动化工具打开的）
✅ YouTube不会检测为自动化，可以正常登录
✅ 获取真实的登录cookies
✅ 后续下载视频不会被反爬虫限制

与之前方案的区别：
❌ chrome-devtools MCP打开的浏览器 → YouTube检测为自动化，不允许登录
✅ 连接到已运行的真实Chrome → YouTube正常工作，可以登录
""")
    
    result = await get_cookies_from_existing_chrome()
    
    print("\n" + "="*80)
    print("执行完成")
    print("="*80)
    
    if result:
        print(f"\n✅ 成功获取cookies: {result}")
        print("\n💡 下一步:")
        print("  现在可以使用Download Agent下载YouTube视频了")
        print("  cookies将自动用于规避反爬虫限制")
    else:
        print("\n❌ 未能获取cookies")


if __name__ == "__main__":
    asyncio.run(main())

