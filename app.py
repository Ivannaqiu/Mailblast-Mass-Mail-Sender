"""
app.py — Flask 后端
路由：
  GET  /                  → 主界面
  POST /api/send          → 启动发送任务
  POST /api/pause         → 暂停
  POST /api/resume        → 继续
  POST /api/stop          → 停止
  POST /api/retry         → 重试失败邮件
  GET  /api/progress      → SSE 实时进度流
  GET  /api/status        → 当前状态快照（JSON）
  POST /api/upload        → 上传附件
  POST /api/parse-excel   → 解析收件人 Excel
  GET  /api/export/logs   → 下载完整日志 CSV
  GET  /api/export/failed → 下载失败名单 CSV
  POST /api/test-smtp     → 测试 SMTP 连接
"""

import os
import json
import time
import smtplib
import ssl
import uuid
from flask import (Flask, render_template, request, jsonify,
                   Response, send_file)
import openpyxl
import mailer
import io
import database

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024   # 50 MB 附件限制

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


# ─── 工具 ──────────────────────────────────────────────────────
def _json_ok(data=None, msg="ok"):
    return jsonify({"success": True, "msg": msg, **(data or {})})

def _json_err(msg):
    return jsonify({"success": False, "msg": msg}), 400


# ─── 页面 ──────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")


# ─── SMTP 连接测试 ─────────────────────────────────────────────
@app.route("/api/test-smtp", methods=["POST"])
def test_smtp():
    d = request.json or {}
    host  = d.get("smtp_host", "")
    port  = int(d.get("smtp_port", 587))
    email = d.get("sender_email", "")
    pwd   = d.get("sender_password", "")
    print(f"SMTP 测试参数: host={host}, port={port}, email={email}")
    try:
        ctx = ssl.create_default_context()
        # 禁用证书验证（解决证书过期问题）
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        with smtplib.SMTP(host, port, timeout=10) as s:
            s.ehlo(); s.starttls(context=ctx); s.login(email, pwd)
        print("SMTP 连接成功")
        return _json_ok(msg="SMTP 连接成功 ✅")
    except smtplib.SMTPAuthenticationError as e:
        print(f"SMTP 认证失败: {e}")
        return _json_err("认证失败：请检查邮箱地址和授权码")
    except Exception as e:
        print(f"SMTP 连接失败: {e}")
        return _json_err(f"连接失败：{e}")


# ─── 上传附件 ─────────────────────────────────────────────────
@app.route("/api/upload", methods=["POST"])
def upload_attachment():
    files = request.files.getlist("files")
    saved = []
    for f in files:
        if not f.filename:
            continue
        safe_name = f"{uuid.uuid4().hex}_{f.filename}"
        path = os.path.join(UPLOAD_DIR, safe_name)
        f.save(path)
        saved.append({"filename": f.filename, "path": path,
                      "size": os.path.getsize(path)})
    return _json_ok({"attachments": saved})


# ─── 删除附件 ─────────────────────────────────────────────────
@app.route("/api/upload", methods=["DELETE"])
def delete_attachment():
    d = request.json or {}
    path = d.get("path", "")
    if path and os.path.exists(path) and path.startswith(UPLOAD_DIR):
        os.remove(path)
    return _json_ok()


# ─── 解析 Excel 收件人 ────────────────────────────────────────
@app.route("/api/parse-excel", methods=["POST"])
def parse_excel():
    f = request.files.get("file")
    if not f:
        return _json_err("未收到文件")
    try:
        wb = openpyxl.load_workbook(f, read_only=True, data_only=True)
        ws = wb.active
        recipients = []
        errors     = []
        for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row or row[0] is None:
                continue
            email = str(row[0]).strip()
            name  = str(row[1]).strip() if len(row) > 1 and row[1] else email
            if not mailer.is_valid_email(email):
                errors.append({"row": i, "email": email, "reason": "格式无效"})
            else:
                recipients.append({"email": email, "name": name})
        return _json_ok({
            "recipients": recipients,
            "total":      len(recipients),
            "errors":     errors,
        })
    except Exception as e:
        return _json_err(f"解析失败：{e}")


# ─── 启动发送 ─────────────────────────────────────────────────
@app.route("/api/send", methods=["POST"])
def api_send():
    d = request.json or {}
    recipients_raw = d.get("recipients", [])
    if not recipients_raw:
        return _json_err("收件人列表为空")

    recipients = [(r["email"], r["name"]) for r in recipients_raw]

    cfg = {
        "display_email":   d.get("display_email", ""),
        "sender_email":    d.get("sender_email", ""),
        "sender_password": d.get("sender_password", ""),
        "sender_name":     d.get("sender_name", ""),
        "smtp_host":       d.get("smtp_host", "smtp.gmail.com"),
        "smtp_port":       int(d.get("smtp_port", 587)),
        "subject":         d.get("subject", ""),
        "body":            d.get("body", ""),
        "is_html":         d.get("is_html", True),
        "interval_min":    float(d.get("interval_min", 3)),
        "interval_max":    float(d.get("interval_max", 8)),
        "max_retries":     int(d.get("max_retries", 2)),
        "attachments":     d.get("attachments", []),
        "custom_vars":     d.get("custom_vars", {}),
    }

    ok, msg = mailer.start_sending(cfg, recipients)
    if ok:
        return _json_ok(msg=msg)
    return _json_err(msg)


# ─── 控制 ─────────────────────────────────────────────────────
@app.route("/api/pause",  methods=["POST"])
def api_pause():
    mailer.pause_task()
    return _json_ok(msg="已暂停")

@app.route("/api/resume", methods=["POST"])
def api_resume():
    mailer.resume_task()
    return _json_ok(msg="已继续")

@app.route("/api/stop",   methods=["POST"])
def api_stop():
    mailer.stop_task()
    return _json_ok(msg="已停止")

@app.route("/api/retry",  methods=["POST"])
def api_retry():
    d   = request.json or {}
    cfg = d.get("cfg")
    if not cfg:
        return _json_err("缺少发件配置")
    ok, msg = mailer.retry_failed(cfg)
    if ok:
        return _json_ok(msg=msg)
    return _json_err(msg)


# ─── SSE 实时进度 ─────────────────────────────────────────────
@app.route("/api/progress")
def api_progress():
    def generate():
        while True:
            snap = mailer.task.snapshot()
            yield f"data: {json.dumps(snap, ensure_ascii=False)}\n\n"
            time.sleep(0.8)
            if not snap["running"] and not snap["paused"]:
                # 任务结束后多推几帧确保前端收到最终状态
                for _ in range(3):
                    yield f"data: {json.dumps(mailer.task.snapshot(), ensure_ascii=False)}\n\n"
                    time.sleep(0.5)
                break
    return Response(generate(),
                    mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache",
                             "X-Accel-Buffering": "no"})


# ─── 状态快照（按需拉取）─────────────────────────────────────
@app.route("/api/status")
def api_status():
    return jsonify(mailer.task.snapshot())


# ─── 下载日志 ─────────────────────────────────────────────────
@app.route("/api/export/logs")
def export_logs():
    csv_str = mailer.export_logs_csv()
    buf = io.BytesIO(csv_str.encode("utf-8-sig"))  # utf-8-sig 让 Excel 正确识别中文
    buf.seek(0)
    return send_file(buf, mimetype="text/csv",
                     as_attachment=True,
                     download_name="send_log.csv")

@app.route("/api/export/failed")
def export_failed():
    csv_str = mailer.export_failed_csv()
    buf = io.BytesIO(csv_str.encode("utf-8-sig"))
    buf.seek(0)
    return send_file(buf, mimetype="text/csv",
                     as_attachment=True,
                     download_name="failed_list.csv")


# ─── 数据管理 API ─────────────────────────────────────────────
@app.route("/api/history")
def get_history():
    """获取发送任务历史"""
    limit = request.args.get("limit", 100, type=int)
    tasks = database.get_task_history(limit)
    return _json_ok({"tasks": tasks})

@app.route("/api/history/<task_id>")
def get_task_details(task_id):
    """获取任务详细信息"""
    details = database.get_task_details(task_id)
    if not details:
        return _json_err("任务不存在")
    return _json_ok({"details": details})

@app.route("/api/statistics")
def get_statistics():
    """获取统计数据"""
    stats = database.get_statistics()
    return _json_ok({"statistics": stats})


# ─── 导出常用邮箱为 Excel ─────────────────────────────────────
@app.route("/api/export/common-emails", methods=["POST"])
def export_common_emails():
    """接收邮箱列表，生成并返回 Excel 文件"""
    d = request.json or {}
    emails = d.get("emails", [])
    if not emails:
        return _json_err("邮箱列表为空")

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "常用邮箱列表"
    ws.append(["邮箱地址", "称呼"])

    for item in emails:
        ws.append([item.get("email", ""), item.get("name", "")])

    # 调整列宽
    ws.column_dimensions['A'].width = 40
    ws.column_dimensions['B'].width = 20

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)

    return send_file(
        buf,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name="常用邮箱列表.xlsx"
    )


# ─── 入口 ─────────────────────────────────────────────────────
if __name__ == "__main__":
    print("\n📬 邮件群发系统启动中...")
    print("🌐 请用浏览器打开: http://localhost:5001\n")
    app.run(debug=False, host="127.0.0.1", port=5001, threaded=True)
