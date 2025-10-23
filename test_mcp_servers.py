#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试MCP Servers

探测两个MCP Server提供的工具：
1. chrome-devtools-mcp
2. @playwright/mcp
"""

import asyncio
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def test_chrome_devtools_mcp():
    """测试chrome-devtools MCP Server"""
    print("\n" + "="*80)
    print("测试chrome-devtools MCP Server")
    print("="*80)
    
    try:
        from langchain_mcp_adapters.client import (
            load_mcp_tools,
            create_session,
            StdioConnection
        )
        
        print("\n连接配置:")
        print("  命令: /Users/weixiaofeng/.nvm/versions/node/v22.20.0/bin/npx")
        print("  参数: -y chrome-devtools-mcp@latest")
        
        # 创建连接配置（字典格式）
        connection = {
            "transport": "stdio",
            "command": "/Users/weixiaofeng/.nvm/versions/node/v22.20.0/bin/npx",
            "args": ["-y", "chrome-devtools-mcp@latest"]
        }
        
        print("\n创建会话...")
        async with create_session(connection) as session:
            print("✅ 会话创建成功")
            
            print("\n加载工具...")
            tools = await load_mcp_tools(session)
            
            if not tools:
                print("❌ 未找到任何工具")
                return False
            
            print(f"✅ 找到 {len(tools)} 个工具")
            
            print("\n可用工具列表:")
            for i, tool in enumerate(tools, 1):
                print(f"\n{i}. {tool.name}")
                print(f"   描述: {tool.description}")
                if hasattr(tool, 'args_schema') and tool.args_schema:
                    # args_schema可能已经是dict
                    schema = tool.args_schema if isinstance(tool.args_schema, dict) else tool.args_schema.schema()
                    print(f"   参数: {schema}")
            
            return True
            
    except Exception as e:
        print(f"\n❌ 失败: {e}")
        logger.error("详细错误:", exc_info=True)
        return False


async def test_playwright_mcp():
    """测试Playwright MCP Server"""
    print("\n" + "="*80)
    print("测试Playwright MCP Server")
    print("="*80)
    
    try:
        from langchain_mcp_adapters.client import (
            load_mcp_tools,
            create_session,
            StdioConnection
        )
        
        print("\n连接配置:")
        print("  命令: npx")
        print("  参数: @playwright/mcp@latest")
        
        # 创建连接配置（字典格式）
        connection = {
            "transport": "stdio",
            "command": "npx",
            "args": ["@playwright/mcp@latest"]
        }
        
        print("\n创建会话...")
        async with create_session(connection) as session:
            print("✅ 会话创建成功")
            
            print("\n加载工具...")
            tools = await load_mcp_tools(session)
            
            if not tools:
                print("❌ 未找到任何工具")
                return False
            
            print(f"✅ 找到 {len(tools)} 个工具")
            
            print("\n可用工具列表:")
            for i, tool in enumerate(tools, 1):
                print(f"\n{i}. {tool.name}")
                print(f"   描述: {tool.description}")
                if hasattr(tool, 'args_schema') and tool.args_schema:
                    # args_schema可能已经是dict
                    schema = tool.args_schema if isinstance(tool.args_schema, dict) else tool.args_schema.schema()
                    print(f"   参数: {schema}")
            
            return True
            
    except Exception as e:
        print(f"\n❌ 失败: {e}")
        logger.error("详细错误:", exc_info=True)
        return False


async def main():
    print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║                        MCP Servers 工具探测                                    ║
╚══════════════════════════════════════════════════════════════════════════════╝

本测试将探测两个MCP Server提供的工具：
1. chrome-devtools-mcp: Google开发的Chrome DevTools
2. @playwright/mcp: Microsoft开发的Playwright

目的：了解每个MCP Server提供了哪些工具，以便正确使用它们。
""")
    
    # 测试chrome-devtools
    print("\n" + "#"*80)
    print("# 1. chrome-devtools-mcp")
    print("#"*80)
    chrome_result = await test_chrome_devtools_mcp()
    
    # 测试Playwright
    print("\n" + "#"*80)
    print("# 2. @playwright/mcp")
    print("#"*80)
    playwright_result = await test_playwright_mcp()
    
    # 总结
    print("\n" + "="*80)
    print("测试总结")
    print("="*80)
    
    print(f"\nchrome-devtools-mcp: {'✅ 成功' if chrome_result else '❌ 失败'}")
    print(f"@playwright/mcp: {'✅ 成功' if playwright_result else '❌ 失败'}")
    
    if chrome_result or playwright_result:
        print("\n💡 下一步:")
        print("  根据上述工具列表，我们可以实现Cookie Manager")
        print("  选择合适的工具来获取YouTube cookies")


if __name__ == "__main__":
    asyncio.run(main())

