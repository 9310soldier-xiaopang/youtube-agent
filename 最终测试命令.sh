#!/bin/bash

echo "================================================================================"
echo "🔥🔥🔥 最终测试 - 带版本验证 🔥🔥🔥"
echo "================================================================================"

cd /Users/weixiaofeng/Desktop/youtube-agent

# 1. 强制删除所有缓存
echo "Step 1: 删除所有 Python 缓存..."
rm -rf agents/__pycache__
rm -rf utils/__pycache__
rm -rf __pycache__
find . -name "*.pyc" -delete 2>/dev/null
echo "✅ 缓存已删除"

# 2. 验证代码版本
echo ""
echo "Step 2: 验证代码版本..."
if grep -q "VERSION CHECK.*最新版本" agents/download.py; then
    echo "✅ download.py 是最新版本（包含版本标识）"
else
    echo "❌ download.py 不是最新版本！"
    exit 1
fi

# 3. 检查 cookies
echo ""
echo "Step 3: 检查 cookies 文件..."
if [ -f "./downloads/youtube_cookies.txt" ]; then
    size=$(stat -f%z ./downloads/youtube_cookies.txt)
    echo "✅ Cookies 文件存在: $size bytes"
else
    echo "❌ Cookies 文件不存在，先运行: python refresh_cookies.py"
    exit 1
fi

# 4. 运行测试
echo ""
echo "================================================================================"
echo "🚀 运行测试（使用 python -B）"
echo "================================================================================"
echo ""

source venv/bin/activate

# 使用 -u 强制无缓冲输出，-B 禁止生成 .pyc
python -u -B test_workflow_real.py

