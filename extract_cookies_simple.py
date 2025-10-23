#!/usr/bin/env python3
"""
简单的Cookie提取脚本 - 使用CDP HTTP API
避免WebSocket连接冲突
"""

import requests
import json
import os
from pathlib import Path

def extract_cookies_from_chrome():
    """从运行中的Chrome提取cookies"""
    
    print("\n" + "="*80)
    print("📍 从Chrome CDP提取YouTube Cookies")
    print("="*80)
    
    try:
        # 1. 获取所有标签页
        print("\n1️⃣  获取Chrome标签页列表...")
        response = requests.get("http://localhost:9222/json")
        tabs = response.json()
        print(f"✅ 找到 {len(tabs)} 个标签页")
        
        # 2. 查找YouTube标签页
        youtube_tab = None
        for i, tab in enumerate(tabs):
            url = tab.get('url', '')
            title = tab.get('title', '')
            print(f"   {i}: {title[:30]} - {url[:50]}")
            if 'youtube.com' in url and tab.get('type') == 'page':
                youtube_tab = tab
                print(f"   ✅ 选择此标签页")
                break
        
        if not youtube_tab:
            print("\n❌ 未找到YouTube标签页")
            print("💡 请在Chrome中打开 https://www.youtube.com")
            return False
        
        # 3. 通过CDP协议获取cookies
        print(f"\n2️⃣  通过CDP协议获取cookies...")
        ws_url = youtube_tab['webSocketDebuggerUrl']
        
        # 使用websocket-client库
        import websocket
        
        ws = websocket.create_connection(ws_url)
        
        # 发送CDP命令
        command = {
            "id": 1,
            "method": "Network.getAllCookies",
            "params": {}
        }
        
        ws.send(json.dumps(command))
        response_str = ws.recv()
        response_data = json.loads(response_str)
        ws.close()
        
        if 'result' not in response_data:
            print(f"❌ CDP响应错误: {response_data}")
            return False
        
        all_cookies = response_data['result'].get('cookies', [])
        print(f"✅ 获取到 {len(all_cookies)} 个cookies")
        
        # 4. 过滤YouTube相关cookies
        youtube_cookies = [
            c for c in all_cookies
            if 'youtube.com' in c.get('domain', '') or 'google.com' in c.get('domain', '')
        ]
        print(f"✅ 其中YouTube相关cookies: {len(youtube_cookies)} 个")
        
        # 5. 转换为Netscape格式
        print(f"\n3️⃣  转换为Netscape格式...")
        
        # 确保输出目录存在
        output_dir = Path("downloads")
        output_dir.mkdir(exist_ok=True)
        
        output_file = output_dir / "youtube_cookies.txt"
        
        with open(output_file, 'w') as f:
            f.write("# Netscape HTTP Cookie File\n")
            f.write("# This file can be used by yt-dlp with --cookies option\n\n")
            
            for cookie in youtube_cookies:
                domain = cookie.get('domain', '')
                flag = 'TRUE' if domain.startswith('.') else 'FALSE'
                path = cookie.get('path', '/')
                secure = 'TRUE' if cookie.get('secure', False) else 'FALSE'
                expires = int(cookie.get('expires', 0))
                name = cookie.get('name', '')
                value = cookie.get('value', '')
                
                line = f"{domain}\t{flag}\t{path}\t{secure}\t{expires}\t{name}\t{value}\n"
                f.write(line)
        
        print(f"✅ Cookies已保存到: {output_file}")
        
        # 6. 验证cookies文件
        print(f"\n4️⃣  验证cookies文件...")
        if output_file.exists():
            size = output_file.stat().st_size
            print(f"✅ 文件大小: {size} 字节")
            
            # 显示前几行
            with open(output_file, 'r') as f:
                lines = f.readlines()
                print(f"✅ 文件内容预览（前5行）:")
                for line in lines[:5]:
                    print(f"   {line.rstrip()}")
        
        print("\n" + "="*80)
        print("✅ Cookie提取成功！")
        print("="*80)
        print(f"\n💡 使用方法:")
        print(f"   yt-dlp --cookies {output_file} <YouTube视频URL>")
        print()
        
        return True
        
    except websocket.WebSocketException as e:
        print(f"\n❌ WebSocket连接失败: {e}")
        print("💡 可能原因:")
        print("   1. Chrome DevTools已打开 - 请关闭DevTools窗口")
        print("   2. 之前的连接未关闭 - 请重启Chrome")
        print("\n💡 重启Chrome命令:")
        print("   killall 'Google Chrome' && sleep 2")
        print("   /Applications/Google\\ Chrome.app/Contents/MacOS/Google\\ Chrome \\")
        print("     --remote-debugging-port=9222 \\")
        print('     --user-data-dir="$HOME/Library/Application Support/Google/Chrome-Debug" &')
        return False
        
    except Exception as e:
        print(f"\n❌ 提取失败: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    # 检查websocket-client是否安装
    try:
        import websocket
    except ImportError:
        print("❌ 缺少依赖: websocket-client")
        print("💡 安装命令: pip install websocket-client")
        exit(1)
    
    success = extract_cookies_from_chrome()
    exit(0 if success else 1)

