"""
database.py — 数据管理模块
使用 SQLite 存储发送历史和统计数据
"""

import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "mailblast.db")

def init_db():
    """初始化数据库"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 创建发送任务表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS send_tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id TEXT UNIQUE,
        subject TEXT,
        total_recipients INTEGER,
        sent_count INTEGER,
        failed_count INTEGER,
        start_time TEXT,
        end_time TEXT,
        status TEXT
    )
    ''')
    
    # 创建邮件发送记录表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS email_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id TEXT,
        email TEXT,
        name TEXT,
        status TEXT,
        reason TEXT,
        send_time TEXT,
        FOREIGN KEY (task_id) REFERENCES send_tasks (task_id)
    )
    ''')
    
    conn.commit()
    conn.close()

def add_task(task_id, subject, total_recipients):
    """添加新的发送任务"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    start_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    cursor.execute('''
    INSERT INTO send_tasks (task_id, subject, total_recipients, sent_count, failed_count, start_time, status)
    VALUES (?, ?, ?, 0, 0, ?, 'running')
    ''', (task_id, subject, total_recipients, start_time))
    
    conn.commit()
    conn.close()

def update_task_status(task_id, status, sent_count, failed_count):
    """更新任务状态"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    end_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S") if status in ['completed', 'failed'] else None
    
    if end_time:
        cursor.execute('''
        UPDATE send_tasks 
        SET status = ?, sent_count = ?, failed_count = ?, end_time = ?
        WHERE task_id = ?
        ''', (status, sent_count, failed_count, end_time, task_id))
    else:
        cursor.execute('''
        UPDATE send_tasks 
        SET status = ?, sent_count = ?, failed_count = ?
        WHERE task_id = ?
        ''', (status, sent_count, failed_count, task_id))
    
    conn.commit()
    conn.close()

def add_email_log(task_id, email, name, status, reason):
    """添加邮件发送记录"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    send_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    cursor.execute('''
    INSERT INTO email_logs (task_id, email, name, status, reason, send_time)
    VALUES (?, ?, ?, ?, ?, ?)
    ''', (task_id, email, name, status, reason, send_time))
    
    conn.commit()
    conn.close()

def get_task_history(limit=100):
    """获取发送任务历史"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
    SELECT id, task_id, subject, total_recipients, sent_count, failed_count, start_time, end_time, status
    FROM send_tasks
    ORDER BY start_time DESC
    LIMIT ?
    ''', (limit,))
    
    tasks = []
    for row in cursor.fetchall():
        tasks.append({
            'id': row[0],
            'task_id': row[1],
            'subject': row[2],
            'total_recipients': row[3],
            'sent_count': row[4],
            'failed_count': row[5],
            'start_time': row[6],
            'end_time': row[7],
            'status': row[8]
        })
    
    conn.close()
    return tasks

def get_task_details(task_id):
    """获取任务详细信息"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 获取任务基本信息
    cursor.execute('''
    SELECT subject, total_recipients, sent_count, failed_count, start_time, end_time, status
    FROM send_tasks
    WHERE task_id = ?
    ''', (task_id,))
    
    task_info = cursor.fetchone()
    if not task_info:
        conn.close()
        return None
    
    # 获取邮件发送记录
    cursor.execute('''
    SELECT email, name, status, reason, send_time
    FROM email_logs
    WHERE task_id = ?
    ORDER BY send_time ASC
    ''', (task_id,))
    
    logs = []
    for row in cursor.fetchall():
        logs.append({
            'email': row[0],
            'name': row[1],
            'status': row[2],
            'reason': row[3],
            'send_time': row[4]
        })
    
    conn.close()
    
    return {
        'subject': task_info[0],
        'total_recipients': task_info[1],
        'sent_count': task_info[2],
        'failed_count': task_info[3],
        'start_time': task_info[4],
        'end_time': task_info[5],
        'status': task_info[6],
        'logs': logs
    }

def get_statistics():
    """获取统计数据"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 总任务数
    cursor.execute('SELECT COUNT(*) FROM send_tasks')
    total_tasks = cursor.fetchone()[0]
    
    # 总邮件数
    cursor.execute('SELECT COUNT(*) FROM email_logs')
    total_emails = cursor.fetchone()[0]
    
    # 成功邮件数
    cursor.execute('SELECT COUNT(*) FROM email_logs WHERE status = "success"')
    success_emails = cursor.fetchone()[0]
    
    # 失败邮件数
    cursor.execute('SELECT COUNT(*) FROM email_logs WHERE status = "failed"')
    failed_emails = cursor.fetchone()[0]
    
    # 最近7天的发送统计
    cursor.execute('''
    SELECT DATE(start_time) as date, COUNT(*) as task_count, SUM(sent_count) as sent_count
    FROM send_tasks
    WHERE start_time >= DATE('now', '-7 days')
    GROUP BY DATE(start_time)
    ORDER BY date ASC
    ''')
    recent_stats = []
    for row in cursor.fetchall():
        recent_stats.append({
            'date': row[0],
            'task_count': row[1],
            'sent_count': row[2]
        })
    
    conn.close()
    
    return {
        'total_tasks': total_tasks,
        'total_emails': total_emails,
        'success_emails': success_emails,
        'failed_emails': failed_emails,
        'success_rate': round(success_emails / total_emails * 100, 2) if total_emails > 0 else 0,
        'recent_stats': recent_stats
    }

# 初始化数据库
init_db()
