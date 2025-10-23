#!/bin/bash

# YouTube视频自动化处理与发布系统 - 安装脚本

echo "========================================"
echo "YouTube视频自动化处理系统 - 安装脚本"
echo "========================================"
echo ""

# 检查Python版本
echo "检查Python版本..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "当前Python版本: $python_version"

if ! python3 -c 'import sys; exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
    echo "❌ 错误: 需要Python 3.11或更高版本"
    exit 1
fi
echo "✅ Python版本检查通过"
echo ""

# 检查FFmpeg
echo "检查FFmpeg..."
if ! command -v ffmpeg &> /dev/null; then
    echo "❌ 错误: 未安装FFmpeg"
    echo "请安装FFmpeg:"
    echo "  macOS: brew install ffmpeg"
    echo "  Ubuntu: sudo apt-get install ffmpeg"
    exit 1
fi
echo "✅ FFmpeg已安装"
echo ""

# 创建虚拟环境（可选）
read -p "是否创建Python虚拟环境? (y/n): " create_venv
if [ "$create_venv" = "y" ] || [ "$create_venv" = "Y" ]; then
    echo "创建虚拟环境..."
    python3 -m venv venv
    source venv/bin/activate
    echo "✅ 虚拟环境已创建并激活"
    echo ""
fi

# 安装依赖
echo "安装Python依赖包..."
pip install --upgrade pip
pip install -r requirements.txt

if [ $? -eq 0 ]; then
    echo "✅ 依赖安装成功"
else
    echo "❌ 依赖安装失败"
    exit 1
fi
echo ""

# 创建必要目录
echo "创建必要目录..."
mkdir -p downloads
mkdir -p edited
mkdir -p thumbnails
mkdir -p config
echo "✅ 目录创建成功"
echo ""

# 复制配置模板
if [ ! -f "config/config.yaml" ]; then
    echo "创建配置文件..."
    cp config/config.yaml.template config/config.yaml
    echo "✅ 配置文件已创建: config/config.yaml"
    echo "⚠️  请编辑此文件并填入您的API密钥"
else
    echo "⚠️  配置文件已存在，跳过创建"
fi
echo ""

# 完成
echo "========================================"
echo "✅ 安装完成！"
echo "========================================"
echo ""
echo "下一步:"
echo "1. 编辑配置文件: config/config.yaml"
echo "   - 填入YouTube Data API密钥"
echo "   - 填入DeepSeek API密钥"
echo "   - 配置搜索参数"
echo ""
echo "2. 运行系统:"
echo "   python main.py"
echo ""
echo "详细文档: README.md"
echo ""

