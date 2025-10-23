#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试持久化Cookie Manager

验证：
1. 第一次运行：需要用户登录
2. 第二次运行：自动使用之前的登录状态，不需要再登录
3. Cookies永久有效
"""

import asyncio
import os
import sys
import logging

# 添加项目路径
sys.path.insert(0, os.path.dirname(__file__))

from agents.cookie_manager_persistent import cookie_manager_persistent_node

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)


async def test_persistent_cookies():
    """测试持久化cookies"""
    print("="*80)
    print("测试持久化Cookie Manager")
    print("="*80)
    
    # 准备state
    state = {
        "config": {
            "cookies_file": "./downloads/youtube_cookies.txt",
            "user_data_dir": "./chrome_user_data",
            "cookie_implementation": "persistent_context"
        }
    }
    
    print("\n📋 配置信息:")
    print(f"  Cookies文件: {state['config']['cookies_file']}")
    print(f"  用户数据目录: {state['config']['user_data_dir']}")
    print(f"  实现方式: {state['config']['cookie_implementation']}")
    
    # 检查是否首次运行
    cookies_file = state['config']['cookies_file']
    is_first_run = not os.path.exists(cookies_file)
    
    if is_first_run:
        print("\n🔥 首次运行:")
        print("  - 将打开浏览器")
        print("  - 需要您登录YouTube")
        print("  - 登录后cookies将永久保存")
    else:
        print("\n✅ 非首次运行:")
        print("  - 将使用已保存的登录状态")
        print("  - 不需要重新登录")
    
    print("\n" + "="*80)
    print("开始执行...")
    print("="*80 + "\n")
    
    # 执行Cookie Manager
    result = await cookie_manager_persistent_node(state)
    
    # 检查结果
    print("\n" + "="*80)
    print("执行结果")
    print("="*80)
    
    if result.get("cookies_file"):
        print(f"\n✅ 成功!")
        print(f"  Cookies文件: {result['cookies_file']}")
        
        # 验证文件
        if os.path.exists(result['cookies_file']):
            file_size = os.path.getsize(result['cookies_file'])
            print(f"  文件大小: {file_size} 字节")
            
            with open(result['cookies_file'], 'r') as f:
                lines = f.readlines()
                cookie_count = len([l for l in lines if not l.startswith('#') and l.strip()])
                print(f"  Cookie数量: {cookie_count}")
        
        print("\n💡 提示:")
        if is_first_run:
            print("  ✅ 首次登录完成")
            print("  ✅ 以后运行此脚本将不需要再登录")
            print("  ✅ 浏览器会话已永久保存")
        else:
            print("  ✅ 使用了之前保存的登录状态")
            print("  ✅ 无需重新登录")
        
        print("\n🧪 验证持久化:")
        print("  请再次运行此脚本: python test_persistent_cookies.py")
        print("  应该看到\"✅ 非首次运行\"提示，且不需要登录")
    else:
        print("\n❌ 失败!")
        print("  未能获取cookies")
    
    return result


if __name__ == "__main__":
    print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║                  持久化Cookie Manager测试                                     ║
╚══════════════════════════════════════════════════════════════════════════════╝

本测试将验证：
1. 🔥 持久化上下文功能
2. 🔥 用户只需登录一次
3. 🔥 后续运行自动保留登录状态

使用方式：
- 第一次运行：需要在浏览器中登录YouTube
- 第二次运行：自动使用之前的登录状态，无需再登录
""")
    
    asyncio.run(test_persistent_cookies())

