#!/usr/bin/env python3
"""
🔥 强制使用新代码的测试脚本
不依赖任何缓存，直接验证修复
"""

import os
import sys

# 1. 强制重新加载所有模块
if 'agents' in sys.modules:
    del sys.modules['agents']
    
# 2. 清理 __pycache__
os.system("cd /Users/weixiaofeng/Desktop/youtube-agent && find . -type d -name '__pycache__' -exec rm -rf {} + 2>/dev/null")
os.system("cd /Users/weixiaofeng/Desktop/youtube-agent && find . -name '*.pyc' -delete 2>/dev/null")

print("=" * 80)
print("🔥 强制新代码测试")
print("=" * 80)

# 3. 验证 cookies 文件
cookies_file = "/Users/weixiaofeng/Desktop/youtube-agent/downloads/youtube_cookies.txt"
print(f"\n📍 检查 cookies 文件: {cookies_file}")
if os.path.exists(cookies_file):
    size = os.path.getsize(cookies_file)
    print(f"   ✅ 存在 ({size} bytes)")
    
    # 检查关键 cookies
    with open(cookies_file, 'r') as f:
        content = f.read()
        if 'HSID' in content and 'SSID' in content:
            print(f"   ✅ 包含关键 cookies")
        else:
            print(f"   ⚠️  可能缺少关键 cookies")
            print(f"   💡 建议运行: python refresh_cookies.py")
else:
    print(f"   ❌ 不存在")
    print(f"   💡 必须先运行: python refresh_cookies.py")
    sys.exit(1)

# 4. 导入并验证配置
print(f"\n📍 加载配置...")
from utils.config_loader import load_config
config = load_config()

print(f"   ✅ 配置加载完成")
print(f"   cookies_file 配置: {config.get('cookies_file', 'NOT SET')}")

# 5. 验证 test_workflow_real.py 的修复
print(f"\n📍 验证代码修复...")
with open('/Users/weixiaofeng/Desktop/youtube-agent/test_workflow_real.py', 'r') as f:
    content = f.read()
    if '"cookies_file": None' in content:
        print(f"   ❌ test_workflow_real.py 仍然有 'cookies_file': None")
        print(f"   ⚠️  代码未更新！")
        sys.exit(1)
    elif 'config.get("cookies_file"' in content:
        print(f"   ✅ test_workflow_real.py 已正确修复")
    else:
        print(f"   ⚠️  未找到预期的修复")

# 6. 验证 download.py 的修复
with open('/Users/weixiaofeng/Desktop/youtube-agent/agents/download.py', 'r') as f:
    content = f.read()
    if 'state中的cookies_file' in content:
        print(f"   ✅ download.py 已添加调试输出")
    else:
        print(f"   ❌ download.py 缺少调试输出")
        sys.exit(1)

print(f"\n" + "=" * 80)
print(f"✅ 所有验证通过！现在可以运行 workflow")
print(f"=" * 80)

# 7. 询问是否继续
print(f"\n⚠️  重要提示：")
print(f"   1. 必须在 Terminal.app 中运行（不是 Cursor 终端）")
print(f"   2. 运行时会提示选择视频")
print(f"   3. 推荐选择视频 2 或 3（较短）")

proceed = input(f"\n是否继续运行完整测试？(yes/no): ").strip().lower()

if proceed != 'yes':
    print(f"\n✅ 验证完成。请在你自己的 Terminal.app 中运行：")
    print(f"   cd /Users/weixiaofeng/Desktop/youtube-agent")
    print(f"   source venv/bin/activate")
    print(f"   python FORCE_NEW_TEST.py")
    sys.exit(0)

# 8. 运行 workflow
print(f"\n" + "=" * 80)
print(f"🚀 开始运行 Workflow")
print(f"=" * 80 + "\n")

from test_workflow_real import test_real_workflow
test_real_workflow()

