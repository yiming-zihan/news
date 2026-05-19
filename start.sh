#!/bin/bash

echo "==================================="
echo "LLM验证器 - 启动脚本"
echo "==================================="

# 检查Python版本
if ! command -v python3 &> /dev/null; then
    echo "错误: 未找到Python3，请先安装Python3"
    exit 1
fi

echo "Python版本:"
python3 --version

# 检查依赖
echo ""
echo "检查依赖..."
pip3 install -r requirements.txt

# 启动应用
echo ""
echo "启动应用..."
echo "访问地址: http://localhost:5001"
echo ""
echo "按Ctrl+C停止应用"
echo ""

python3 app.py
