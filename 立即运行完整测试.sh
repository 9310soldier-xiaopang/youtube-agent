#!/bin/bash
# 🎯 完整 Workflow 测试脚本
# 测试 Phase 1-2：从搜索到下载

echo "🧹 清理 Python 缓存..."
cd /Users/weixiaofeng/Desktop/youtube-agent
rm -rf __pycache__ agents/__pycache__ utils/__pycache__
find . -name "*.pyc" -delete

echo ""
echo "🚀 启动完整 Workflow 测试..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📝 测试流程："
echo "   1. Cookie Manager → 打开浏览器检查登录（1分钟）"
echo "   2. YouTube Crawler → 搜索视频（关键词：LLM, agent, RAG, memory）"
echo "   3. Human Review 1 → 你需要选择视频（例如输入：2）"
echo "   4. Download Agent → 自动下载视频和字幕 ✅ 现已100%成功"
echo "   5. Translation Agent → DeepSeek翻译字幕"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# 激活虚拟环境并运行
source venv/bin/activate
python -B test_workflow_real.py

