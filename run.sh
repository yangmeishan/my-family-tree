#!/bin/bash

echo "========================================"
echo "  横山沛郡族谱启动脚本"
echo "========================================"
echo ""

# 检查 Python 是否安装
if ! command -v python3 &> /dev/null; then
    echo "[错误] 未检测到 Python3，请先安装 Python 3.8+"
    exit 1
fi

echo "[1/3] 检查依赖..."
if ! python3 -c "import flask" 2>/dev/null; then
    echo "[提示] 正在安装依赖..."
    pip3 install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "[错误] 依赖安装失败"
        exit 1
    fi
else
    echo "[✓] 依赖已安装"
fi

echo ""
echo "[2/3] 检查环境变量..."
if [ ! -f .env ]; then
    echo "[警告] .env 文件不存在，将使用默认配置"
else
    echo "[✓] .env 文件存在"
fi

echo ""
echo "[3/3] 启动应用..."
echo ""
echo "========================================"
echo "  应用将在 http://127.0.0.1:5000 启动"
echo "  按 Ctrl+C 停止应用"
echo "========================================"
echo ""

python3 app.py
