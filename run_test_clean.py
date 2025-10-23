#!/usr/bin/env python3
"""
完整的 Workflow 测试脚本（清理版）
确保所有修复都生效
"""

import os
import sys

# 确保在正确的目录
os.chdir('/Users/weixiaofeng/Desktop/youtube-agent')

# 清理所有 Python 缓存
print("=" * 80)
print("🧹 清理 Python 缓存...")
print("=" * 80)
os.system("find . -type d -name '__pycache__' -exec rm -rf {} + 2>/dev/null")
os.system("find . -name '*.pyc' -delete 2>/dev/null")
print("✅ 缓存已清理\n")

# 验证关键文件
print("=" * 80)
print("🔍 验证关键文件...")
print("=" * 80)

# 检查 cookies 文件
cookies_file = "./downloads/youtube_cookies.txt"
if os.path.exists(cookies_file):
    size = os.path.getsize(cookies_file)
    print(f"✅ Cookies 文件存在: {cookies_file}")
    print(f"   大小: {size} bytes")
    
    # 检查关键 cookies
    with open(cookies_file, 'r') as f:
        content = f.read()
        key_cookies = ['HSID', 'SSID', 'APISID', 'SAPISID', 'SID']
        found = [k for k in key_cookies if k in content]
        print(f"   关键 cookies: {len(found)}/5 ✅" if len(found) >= 3 else f"   ⚠️  关键 cookies 不足: {len(found)}/5")
else:
    print(f"❌ Cookies 文件不存在: {cookies_file}")
    print(f"💡 请先运行: python refresh_cookies.py")
    sys.exit(1)

# 检查 yt-dlp
print(f"\n🔍 检查 yt-dlp...")
venv_bin = os.path.dirname(sys.executable)
yt_dlp_path = os.path.join(venv_bin, 'yt-dlp')
if os.path.exists(yt_dlp_path):
    print(f"✅ yt-dlp 存在: {yt_dlp_path}")
else:
    print(f"⚠️  yt-dlp 不在虚拟环境中，将使用系统版本")

print("\n" + "=" * 80)
print("🚀 开始执行 Workflow 测试")
print("=" * 80 + "\n")

# 导入并运行测试
from test_workflow_real import test_real_workflow

if __name__ == "__main__":
    test_real_workflow()

