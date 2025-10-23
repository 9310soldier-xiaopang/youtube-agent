#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
使用chrome-devtools MCP获取YouTube Cookies

流程：
1. 连接到chrome-devtools MCP Server
2. 使用MCP工具打开YouTube
3. 让用户在Chrome中登录
4. 使用evaluate_script执行JS获取cookies
5. 保存为Netscape格式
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


async def get_cookies_via_chrome_devtools_mcp():
    """使用chrome-devtools MCP获取cookies"""
    
    print("="*80)
    print("chrome-devtools MCP - YouTube Cookie 获取")
    print("="*80)
    
    try:
        from langchain_mcp_adapters.client import (
            load_mcp_tools,
            create_session
        )
        
        # 1. 连接到chrome-devtools MCP
        print("\n📡 连接chrome-devtools MCP Server...")
        connection = {
            "transport": "stdio",
            "command": "/Users/weixiaofeng/.nvm/versions/node/v22.20.0/bin/npx",
            "args": ["-y", "chrome-devtools-mcp@latest"]
        }
        
        async with create_session(connection) as session:
            print("✅ 连接成功")
            
            # 2. 加载MCP工具
            print("\n🔧 加载MCP工具...")
            tools = await load_mcp_tools(session)
            print(f"✅ 加载了 {len(tools)} 个工具")
            
            # 3. 查找需要的工具
            tool_map = {tool.name: tool for tool in tools}
            
            navigate_page = tool_map.get('navigate_page')
            new_page = tool_map.get('new_page')
            evaluate_script = tool_map.get('evaluate_script')
            take_snapshot = tool_map.get('take_snapshot')
            list_pages = tool_map.get('list_pages')
            select_page = tool_map.get('select_page')
            
            if not all([navigate_page, evaluate_script, list_pages, select_page]):
                print("❌ 缺少必要的MCP工具")
                return None
            
            print(f"✅ 找到工具: navigate_page, evaluate_script, list_pages, select_page")
            
            # 4. 打开YouTube（或使用已打开的Chrome）
            print("\n" + "="*80)
            print("🌐 准备打开YouTube")
            print("="*80)
            print("\n⚠️  重要提示:")
            print("  1. 请确保Chrome已启动（可以手动打开Chrome浏览器）")
            print("  2. chrome-devtools MCP会连接到正在运行的Chrome")
            print("  3. 如果Chrome未启动，请先手动启动Chrome")
            print("\n正在尝试打开YouTube...")
            
            try:
                # 尝试打开新页面导航到YouTube
                result = await new_page.ainvoke({
                    "url": "https://www.youtube.com"
                })
                print(f"✅ 已打开YouTube: {result}")
                
                # 立即获取页面列表并选择YouTube页面
                print("\n📋 获取页面列表...")
                pages_result = await list_pages.ainvoke({})
                print(f"当前页面: {pages_result}")
                
                # 找到并选择YouTube页面
                youtube_page_idx = None
                if isinstance(pages_result, str):
                    lines = pages_result.split('\n')
                    for line in lines:
                        if 'youtube.com' in line.lower():
                            parts = line.split(':', 1)
                            if len(parts) >= 1:
                                try:
                                    youtube_page_idx = int(parts[0].strip())
                                    print(f"✅ 找到YouTube页面: 索引 {youtube_page_idx}")
                                    break
                                except:
                                    pass
                
                if youtube_page_idx is not None:
                    print(f"🎯 选择YouTube页面（索引 {youtube_page_idx}）...")
                    await select_page.ainvoke({"pageIdx": youtube_page_idx})
                    print("✅ 页面已选择")
                
            except Exception as e:
                logger.warning(f"new_page失败: {e}")
                # 尝试导航当前页面
                try:
                    result = await navigate_page.ainvoke({
                        "url": "https://www.youtube.com"
                    })
                    print(f"✅ 已导航到YouTube: {result}")
                except Exception as e2:
                    logger.error(f"navigate_page也失败: {e2}")
                    print("\n❌ 无法打开YouTube")
                    print("💡 解决方案:")
                    print("  1. 请手动在Chrome中打开 https://www.youtube.com")
                    print("  2. 确保Chrome的远程调试已启用")
            
            # 5. 等待用户登录（2分钟）
            print("\n" + "="*80)
            print("🔐 请在Chrome中登录YouTube")
            print("="*80)
            print("\n请执行以下步骤：")
            print("  1. 在Chrome浏览器中找到YouTube标签页")
            print("  2. 如果未登录，点击右上角的「登录」按钮")
            print("  3. 使用您的Google账号登录YouTube")
            print("  4. 等待2分钟后自动获取cookies")
            print("\n⏰ 等待时间：120秒（2分钟）")
            print("="*80)
            
            # 等待2分钟，每15秒显示一次进度
            wait_seconds = 120
            for i in range(0, wait_seconds, 15):
                remaining = wait_seconds - i
                print(f"\n⏳ 还剩 {remaining} 秒... 请继续登录")
                await asyncio.sleep(15)
            
            print("\n✅ 等待完成，开始获取cookies...")
            
            # 6. 重新列出所有页面并选择YouTube页面（因为等待后状态可能丢失）
            print("\n📋 重新列出所有Chrome标签页...")
            youtube_page_idx = None
            try:
                pages_result = await list_pages.ainvoke({})
                print(f"✅ 当前打开的页面:\n{pages_result}")
                
                # 解析页面列表，找到YouTube页面
                if isinstance(pages_result, str):
                    lines = pages_result.split('\n')
                    for line in lines:
                        if 'youtube.com' in line.lower():
                            parts = line.split(':', 1)
                            if len(parts) >= 1:
                                try:
                                    youtube_page_idx = int(parts[0].strip())
                                    print(f"✅ 找到YouTube页面: 索引 {youtube_page_idx}")
                                    break
                                except:
                                    pass
                
                # 重新选择YouTube页面
                if youtube_page_idx is not None:
                    print(f"\n🎯 重新选择YouTube页面（索引 {youtube_page_idx}）...")
                    select_result = await select_page.ainvoke({"pageIdx": youtube_page_idx})
                    print(f"✅ 已选择: {select_result}")
                else:
                    print("⚠️  未找到YouTube页面")
                    print("💡 请确保YouTube标签页仍然打开")
                    return None
                    
            except Exception as e:
                logger.error(f"列出/选择页面失败: {e}")
                print("❌ 无法选择YouTube页面")
                return None
            
            # 7. 获取页面快照（了解页面状态）
            print("\n📸 获取页面快照...")
            try:
                snapshot = await take_snapshot.ainvoke({})
                print(f"✅ 页面快照: {snapshot[:200]}...")  # 只显示前200字符
            except Exception as e:
                logger.warning(f"获取快照失败: {e}")
            
            # 7. 使用evaluate_script执行JavaScript获取cookies
            print("\n🍪 执行JavaScript获取cookies...")
            
            # JavaScript代码：获取所有cookies
            js_code = """() => {
                // 获取document.cookie
                const cookieString = document.cookie;
                
                // 解析cookies
                const cookies = [];
                if (cookieString) {
                    const pairs = cookieString.split(';');
                    for (const pair of pairs) {
                        const [name, value] = pair.trim().split('=');
                        cookies.push({
                            name: name,
                            value: value,
                            domain: '.youtube.com',
                            path: '/',
                            secure: true,
                            httpOnly: false
                        });
                    }
                }
                
                return {
                    cookieCount: cookies.length,
                    cookies: cookies,
                    url: window.location.href
                };
            }"""
            
            try:
                result = await evaluate_script.ainvoke({
                    "function": js_code
                })
                print(f"✅ JavaScript执行结果: {result}")
                
                # 解析结果
                if isinstance(result, str):
                    result = json.loads(result)
                
                cookies = result.get('cookies', [])
                print(f"\n✅ 获取到 {len(cookies)} 个cookies")
                
                if cookies:
                    # 8. 保存为Netscape格式
                    cookies_file = "./downloads/youtube_cookies.txt"
                    os.makedirs(os.path.dirname(cookies_file), exist_ok=True)
                    
                    netscape_cookies = convert_to_netscape(cookies)
                    
                    with open(cookies_file, 'w') as f:
                        f.write(netscape_cookies)
                    
                    print(f"\n💾 Cookies已保存到: {cookies_file}")
                    print(f"   文件大小: {os.path.getsize(cookies_file)} 字节")
                    
                    return cookies_file
                else:
                    print("\n⚠️  未获取到cookies")
                    print("💡 可能的原因:")
                    print("  1. 用户未登录")
                    print("  2. document.cookie为空（可能需要httpOnly cookies）")
                    return None
                    
            except Exception as e:
                logger.error(f"执行JavaScript失败: {e}", exc_info=True)
                print(f"\n❌ 获取cookies失败: {e}")
                return None
        
    except Exception as e:
        logger.error(f"chrome-devtools MCP失败: {e}", exc_info=True)
        print(f"\n❌ 失败: {e}")
        return None


def convert_to_netscape(cookies):
    """转换cookies为Netscape格式"""
    lines = ["# Netscape HTTP Cookie File"]
    
    for cookie in cookies:
        domain = cookie.get('domain', '.youtube.com')
        flag = 'TRUE' if domain.startswith('.') else 'FALSE'
        path = cookie.get('path', '/')
        secure = 'TRUE' if cookie.get('secure', False) else 'FALSE'
        
        # 过期时间（设置为1年后）
        expires = int(time.time()) + 365 * 24 * 3600
        
        name = cookie.get('name', '')
        value = cookie.get('value', '')
        
        line = f"{domain}\t{flag}\t{path}\t{secure}\t{expires}\t{name}\t{value}"
        lines.append(line)
    
    return '\n'.join(lines)


async def main():
    print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║            chrome-devtools MCP - YouTube Cookie 获取器                        ║
╚══════════════════════════════════════════════════════════════════════════════╝

本工具将：
1. 连接到chrome-devtools MCP Server
2. 在Chrome中打开YouTube
3. 等待您登录
4. 自动获取cookies
5. 保存为yt-dlp兼容格式

前提条件：
- Chrome浏览器已安装
- chrome-devtools-mcp已安装（npx -y chrome-devtools-mcp@latest）
""")
    
    # 执行
    result = await get_cookies_via_chrome_devtools_mcp()
    
    # 总结
    print("\n" + "="*80)
    print("执行完成")
    print("="*80)
    
    if result:
        print(f"\n✅ 成功获取cookies并保存到: {result}")
        print("\n💡 下一步:")
        print("  现在可以使用Download Agent下载YouTube视频了")
        print("  cookies将自动用于规避反爬虫限制")
    else:
        print("\n❌ 未能获取cookies")
        print("\n💡 故障排除:")
        print("  1. 确保Chrome已启动")
        print("  2. 确保在Chrome中已登录YouTube")
        print("  3. 检查chrome-devtools MCP是否正常运行")


if __name__ == "__main__":
    asyncio.run(main())

