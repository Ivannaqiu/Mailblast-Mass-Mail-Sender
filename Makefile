.PHONY: run stop restart install clean

# 前台运行（默认）- 直接输入 make
run:
	@bash run.sh

# 后台运行
bg:
	@echo "🚀 后台启动中..."
	@nohup .venv/bin/python3 app.py > /tmp/mailblast.log 2>&1 & \
		echo $$! > /tmp/mailblast.pid && \
		echo "✅ 已启动 (PID: $$(cat /tmp/mailblast.pid))" && \
		echo "🌐 http://localhost:5001" && \
		echo "📋 查看日志: tail -f /tmp/mailblast.log"

# 停止后台进程
stop:
	@if [ -f /tmp/mailblast.pid ]; then \
		kill $$(cat /tmp/mailblast.pid) 2>/dev/null && \
		rm -f /tmp/mailblast.pid && \
		echo "🛑 已停止"; \
	else \
		echo "⚠️  未找到后台进程"; \
	fi

# 重启后台进程
restart: stop bg

# 安装/更新依赖
install:
	@.venv/bin/pip install -q -r requirements.txt

# 清理临时文件
clean:
	@rm -rf uploads/*.tmp /tmp/mailblast.log /tmp/mailblast.pid
	@echo "🧹 已清理"
