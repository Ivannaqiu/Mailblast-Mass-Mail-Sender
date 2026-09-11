"""
mailer.py — SMTP 群发引擎
支持：随机间隔、暂停/继续、失败重试、实时日志推送、数据持久化
"""

import smtplib
import ssl
import time
import random
import threading
import csv
import io
import re
import os
import uuid
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime
from email import policy
from email.message import EmailMessage
import database


# ─── 全局任务状态 ──────────────────────────────────────────────
class TaskState:
    def __init__(self):
        self.reset()

    def reset(self):
        self.running      = False
        self.paused       = False
        self.pause_event  = threading.Event()
        self.pause_event.set()          # set = 不暂停
        self.total        = 0
        self.sent         = 0
        self.failed       = 0
        self.skipped      = 0
        self.current_email= ""
        self.logs         = []          # list of dict
        self.failed_list  = []          # list of dict {email, name, reason}
        self.lock         = threading.Lock()
        self.thread       = None
        self.task_id      = str(uuid.uuid4())
        self.subject      = ""

    def add_log(self, email, name, status, reason=""):
        entry = {
            "time":   datetime.now().strftime("%H:%M:%S"),
            "email":  email,
            "name":   name,
            "status": status,   # "success" | "failed" | "skipped"
            "reason": reason,
        }
        with self.lock:
            self.logs.append(entry)
            if status == "failed":
                self.failed_list.append({"email": email, "name": name, "reason": reason})

    def snapshot(self):
        """返回当前进度快照（给 SSE 用）"""
        with self.lock:
            return {
                "running":       self.running,
                "paused":        self.paused,
                "total":         self.total,
                "sent":          self.sent,
                "failed":        self.failed,
                "skipped":       self.skipped,
                "current_email": self.current_email,
                "latest_logs":   self.logs[-20:],  # 最新20条
            }


task = TaskState()


# ─── 邮件地址校验 ──────────────────────────────────────────────
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

def is_valid_email(addr: str) -> bool:
    return bool(_EMAIL_RE.match(addr.strip()))

# ─── 构建单封邮件 ──────────────────────────────────────────────

from email.header import Header
from email.utils import formataddr, encode_rfc2231
from email.charset import Charset, QP

from email.message import EmailMessage
from email import policy

def build_message(cfg: dict, recipient_email: str, recipient_name: str):
    # 使用 SMTPUTF8 策略，自动处理 UTF-8 编码
    msg = EmailMessage(policy=policy.SMTP)
    #msg["From"]    = f"{cfg['sender_name']} <{cfg['sender_email']}>"
    # From 头部显示 as.cn 地址，实际通过 Gmail 发送
    msg["From"] = f"{cfg['sender_name']} <{cfg['display_email']}>"
    msg["To"]      = f"{recipient_name} <{recipient_email}>"
    msg["Subject"] = cfg["subject"]

    # 变量替换 - 支持科研场景常用变量
    body = cfg["body"]
    body = body.replace("%TO_NAME%", recipient_name)
    body = body.replace("%TO_EMAIL%", recipient_email)
    body = body.replace("%SENDER_NAME%", cfg.get("sender_name", ""))
    body = body.replace("%CURRENT_DATE%", datetime.now().strftime("%Y-%m-%d"))
    body = body.replace("%CURRENT_TIME%", datetime.now().strftime("%H:%M:%S"))
    
    # 支持自定义变量（从配置中获取）
    custom_vars = cfg.get("custom_vars", {})
    for key, value in custom_vars.items():
        body = body.replace(f"%{key}%", str(value))
    
    if cfg.get("is_html"):
        msg.set_content(body, subtype="html", charset="utf-8")
    else:
        msg.set_content(body, charset="utf-8")

    for att in cfg.get("attachments", []):
        path = att["path"]
        if not os.path.exists(path):
            continue
        with open(path, "rb") as f:
            data = f.read()
        msg.add_attachment(data,
                           maintype="application",
                           subtype="octet-stream",
                           filename=att["filename"])
    return msg

# ─── 发送单封邮件（带重试）──────────────────────────────────────
def send_one(smtp_conn, cfg, email, name, max_retries=2) -> tuple[bool, str]:
    if not is_valid_email(email):
        return False, "无效邮件地址"

    msg = build_message(cfg, email, name)

    # 把邮件序列化为字节，完全绕过 smtplib 的 ASCII 检查
    raw = msg.as_bytes(policy=__import__('email').policy.SMTP)

    for attempt in range(1, max_retries + 2):
        try:
            # 直接用底层 SMTP 命令发送原始字节
            smtp_conn.ehlo_or_helo_if_needed()
            (code, resp) = smtp_conn.mail(cfg["sender_email"])
            if code != 250:
                return False, f"MAIL FROM 失败: {resp}"
            (code, resp) = smtp_conn.rcpt(email)
            if code not in (250, 251):
                return False, f"收件人被拒绝: {resp}"
            smtp_conn.data(raw)
            return True, ""
        except smtplib.SMTPRecipientsRefused:
            return False, "收件人被拒绝（地址不存在）"
        except smtplib.SMTPException as e:
            if attempt <= max_retries:
                time.sleep(2 ** attempt)
                continue
            return False, f"SMTP错误: {str(e)}"
        except Exception as e:
            return False, f"未知错误: {str(e)}"

    return False, "超过最大重试次数"

# ─── 重试失败名单 ──────────────────────────────────────────────
def retry_failed(cfg: dict):
    """仅重试 task.failed_list 中的条目"""
    global task
    if task.running:
        return False, "当前有任务正在运行"

    failed_copy = list(task.failed_list)
    if not failed_copy:
        return False, "没有失败的邮件"

    # 清空旧失败列表，重新跑
    with task.lock:
        task.failed_list = []
        task.failed  = 0
        task.sent    = 0
        task.skipped = 0
        task.total   = len(failed_copy)
        task.running = True
        task.paused  = False
        task.pause_event.set()

    recipients = [(r["email"], r["name"]) for r in failed_copy]
    t = threading.Thread(target=_send_loop, args=(cfg, recipients), daemon=True)
    task.thread = t
    t.start()
    return True, "重试任务已启动"


# ─── 主发送循环 ──────────────────────────────────────────────
def start_sending(cfg: dict, recipients: list[tuple[str, str]]):
    """
    recipients: [(email, name), ...]
    cfg keys: sender_email, sender_password, smtp_host, smtp_port,
              sender_name, subject, body, is_html,
              interval_min, interval_max, attachments, max_retries
    """
    global task

    if task.running:
        return False, "当前有任务正在运行，请等待完成或停止后重试"

    task.reset()
    with task.lock:
        task.total   = len(recipients)
        task.running = True
        task.paused  = False
        task.pause_event.set()
        task.subject = cfg.get("subject", "")

    # 记录任务到数据库
    database.add_task(task.task_id, task.subject, task.total)

    t = threading.Thread(target=_send_loop, args=(cfg, recipients), daemon=True)
    task.thread = t
    t.start()
    return True, "发送任务已启动"


def _send_loop(cfg: dict, recipients: list):
    global task
    BATCH_SIZE = cfg.get("batch_size", 10)  # 每n封重新连接一次

    def make_connection():
        ctx = ssl.create_default_context()
        # 禁用证书验证（解决证书过期问题）
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        server = smtplib.SMTP(cfg["smtp_host"], cfg["smtp_port"], timeout=15)
        server.ehlo()
        server.starttls(context=ctx)
        server.login(cfg["sender_email"], cfg["sender_password"])
        return server

    server = None
    try:
        server = make_connection()
        for i, (email, name) in enumerate(recipients):
            if not task.running:
                break

            # 每 BATCH_SIZE 封重新连接
            if i > 0 and i % BATCH_SIZE == 0:
                try:
                    server.quit()
                except:
                    pass
                time.sleep(3)  # 重连前等待3秒
                server = make_connection()

            # 暂停检测
            task.pause_event.wait()
            if not task.running:
                break

            with task.lock:
                task.current_email = email

            success, reason = send_one(
                server, cfg, email, name,
                max_retries=cfg.get("max_retries", 2)
            )

            with task.lock:
                if success:
                    task.sent += 1
                else:
                    task.failed += 1

            task.add_log(email, name,
                         "success" if success else "failed",
                         reason)
            
            # 记录到数据库
            database.add_email_log(task.task_id, email, name,
                                 "success" if success else "failed",
                                 reason)

            # 随机间隔（最后一封不等待）
            if email != recipients[-1][0] and task.running:
                delay = random.uniform(
                    cfg.get("interval_min", 3),
                    cfg.get("interval_max", 8)
                )
                # 分段睡眠，支持中途停止
                deadline = time.time() + delay
                while time.time() < deadline and task.running:
                    task.pause_event.wait()
                    time.sleep(min(0.5, deadline - time.time()))

    except smtplib.SMTPAuthenticationError:
        task.add_log("", "", "failed", "SMTP认证失败，请检查邮箱/授权码")
    except Exception as e:
        import traceback
        task.add_log("", "", "failed", f"连接错误: {traceback.format_exc()}")
    finally:
        if server:
            try:
                server.quit()
            except:
                pass
        with task.lock:
            task.running      = False
            task.paused       = False
            task.current_email= ""
        
        # 更新任务状态到数据库
        database.update_task_status(
            task.task_id, 
            'completed' if task.failed == 0 else 'completed_with_errors',
            task.sent, 
            task.failed
        )


# ─── 暂停 / 继续 / 停止 ───────────────────────────────────────
def pause_task():
    if task.running and not task.paused:
        task.paused = True
        task.pause_event.clear()
        return True
    return False

def resume_task():
    if task.running and task.paused:
        task.paused = False
        task.pause_event.set()
        return True
    return False

def stop_task():
    task.running = False
    task.pause_event.set()   # 解除阻塞让线程退出


# ─── 日志导出 ──────────────────────────────────────────────────
def export_logs_csv() -> str:
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["time","email","name","status","reason"])
    writer.writeheader()
    with task.lock:
        writer.writerows(task.logs)
    return output.getvalue()

def export_failed_csv() -> str:
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["email","name","reason"])
    writer.writeheader()
    with task.lock:
        writer.writerows(task.failed_list)
    return output.getvalue()
