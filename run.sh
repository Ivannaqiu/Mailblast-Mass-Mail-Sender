#!/bin/bash
# run.sh — 一键启动邮件群发系统

set -e
cd "$(dirname "$0")"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  📬 MailBlast 邮件群发系统"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# 检查 Python3
if ! command -v python3 &>/dev/null; then
    echo "❌ 未检测到 Python3，请先安装：brew install python3"
    exit 1
fi

# 创建虚拟环境（首次运行）
if [ ! -d ".venv" ]; then
    echo "⚙️  首次运行，创建虚拟环境..."
    python3 -m venv .venv
fi

# 激活虚拟环境
source .venv/bin/activate

# 安装依赖
echo "📦 检查/安装依赖..."
pip install -q -r requirements.txt

# 启动
echo ""
echo "✅ 启动成功！请在浏览器打开："
echo "   👉  http://localhost:5001"
echo ""
echo "   按 Ctrl+C 停止服务器"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# 自动打开浏览器（macOS）
sleep 1 && open http://localhost:5001 &

python3 app.py
