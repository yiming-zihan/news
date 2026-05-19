#!/bin/bash

echo "==================================="
echo "LLM验证器 - 生产环境启动"
echo "==================================="

# 检查gunicorn
if ! command -v gunicorn &> /dev/null; then
    echo "安装gunicorn..."
    pip3 install gunicorn
fi

echo "启动生产服务器..."
echo "访问地址: http://0.0.0.0:5001"
echo ""
echo "按Ctrl+C停止应用"
echo ""

# 使用gunicorn启动，4个工作进程
gunicorn -w 4 -b 0.0.0.0:5001 app:app --timeout 120 --access-logfile access.log --error-logfile error.log
