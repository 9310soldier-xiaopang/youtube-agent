#!/bin/bash

# 🔥 清理缓存并立即运行测试

echo "================================================================================"
echo "🧹 Step 1: 清理所有 Python 缓存"
echo "================================================================================"

cd /Users/weixiaofeng/Desktop/youtube-agent

# 删除所有 __pycache__ 目录
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null
# 删除所有 .pyc 文件
find . -name "*.pyc" -delete 2>/dev/null

echo "✅ 缓存已清理"

echo ""
echo "================================================================================"
echo "🔍 Step 2: 验证源文件"
echo "================================================================================"

# 验证关键文件
echo "📍 agents/download.py 修改时间:"
ls -lh agents/download.py | awk '{print "   ", $6, $7, $8}'

echo "📍 test_workflow_real.py 修改时间:"
ls -lh test_workflow_real.py | awk '{print "   ", $6, $7, $8}'

echo ""
echo "================================================================================"
echo "🔍 Step 3: 检查 cookies 文件"
echo "================================================================================"

if [ -f "./downloads/youtube_cookies.txt" ]; then
    size=$(stat -f%z ./downloads/youtube_cookies.txt)
    echo "✅ Cookies 文件存在: $size bytes"
    
    # 检查关键 cookies
    if grep -q "HSID" ./downloads/youtube_cookies.txt && grep -q "SSID" ./downloads/youtube_cookies.txt; then
        echo "✅ 包含关键 cookies (HSID, SSID)"
    else
        echo "⚠️  可能缺少关键 cookies"
        echo "💡 建议：python refresh_cookies.py"
    fi
else
    echo "❌ Cookies 文件不存在"
    echo "💡 必须先运行：python refresh_cookies.py"
    exit 1
fi

echo ""
echo "================================================================================"
echo "🚀 Step 4: 运行 Workflow 测试"
echo "================================================================================"
echo ""
echo "⚠️  重要提示："
echo "   1. 当提示选择视频时，输入数字（如：2）然后回车"
echo "   2. 推荐选择视频 2 或 3（较短，方便测试）"
echo "   3. 这次应该会看到详细的调试输出"
echo ""

# 激活虚拟环境并运行
source venv/bin/activate

# 使用 python -B 禁止生成 .pyc 文件，确保使用最新源码
python -B test_workflow_real.py

