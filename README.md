# MailBlast 邮件群发系统

一个功能强大的 SMTP 邮件群发系统，支持批量发送、实时监控、数据统计等功能。

## AI 辅助声明

本项目使用 Claude 构建初始代码框架，并使用 TRAE CN 编辑器全程 vibe coding 开发完成。

## 功能特点

- 📧 支持 HTML 格式邮件发送
- 📁 支持 Excel 导入群发收件人列表（最多 1000 条）
- 📎 支持附件上传（最大 50MB）
- ⏰ 支持随机发送间隔
- 🔄 支持失败邮件自动重试
- ⏸️ 支持暂停 / 恢复 / 停止
- 📊 实时发送进度和统计
- 📈 发送历史与数据分析（SQLite 持久化）
- 🔧 支持批量重连（每 N 封自动重连 SMTP，防止单次连接发送过多）
- 📇 常用邮箱管理，可一键导出为 Excel
- 📥 发送日志 / 失败列表导出
- 🌍 支持多种 SMTP 服务器配置（Gmail、QQ、163、Outlook）

## 安装使用

### 方式一：一键启动脚本

```bash
git clone https://github.com/Ivannaqiu/Mailblast-Mass-Mail-Sender.git
cd Mailblast-Mass-Mail-Sender
bash run.sh
```

脚本会自动创建虚拟环境、安装依赖，并在浏览器打开 http://localhost:5001

### 方式二：Makefile

```bash
make            # 前台运行
make bg         # 后台运行
make stop       # 停止后台进程
make restart    # 重启后台进程
make install    # 安装/更新依赖
make clean      # 清理临时文件
```

### 使用流程

1. 配置 SMTP 发送账号和相关设置
2. 导入收件人列表（Excel）
3. 编写邮件内容（可用自带示例模板，或自行创建模板）
4. 点击开始发送，查看实时进度
5. 在「历史 / 统计」中查看发送数据，可导出日志或失败列表

## 项目结构

```
.
├── app.py              # Flask 后端主程序（路由/API）
├── mailer.py           # 邮件发送核心逻辑
├── database.py         # SQLite 数据管理
├── run.sh              # 一键启动脚本
├── Makefile            # 便捷管理命令
├── requirements.txt    # Python 依赖
├── templates/
│   └── index.html      # 前端页面
├── static/
│   └── templates/      # 邮件模板（examples.js 为示例模板）
└── LICENSE             # MIT 许可证
```

## 技术栈

- 前端：HTML5、CSS3、JavaScript、Quill.js
- 后端：Python、Flask、SMTP
- 数据库：SQLite
- 依赖：Flask、openpyxl

## 更新记录

### 2026-09-11
- 新增常用邮箱管理，支持导出为 Excel
- 重构邮件发送逻辑，提升稳定性
- 新增 Makefile 便捷管理脚本
- 新增示例邮件模板，补充 MIT 许可证

### 2026-03-11
- 新增数据管理功能，发送历史与日志持久化到 SQLite
- 新增批量重连功能，每发送 N 封邮件后自动重新连接 SMTP 服务器
- 前端添加批量重连配置选项，提高发送稳定性
- 界面优化

### 2026-03-10
- 优化邮件模板格式，确保数字和英文使用新罗马字体
- 修复模板显示问题，确保完整内容显示
- 改进邮件发送稳定性

## 注意事项

- 请合理设置发送间隔，避免被邮件服务提供商判定为垃圾邮件
- 建议使用授权码而非登录密码进行 SMTP 认证
- 大批量发送前建议先测试少量邮件
- `mailblast.db` 为本地运行时数据（含发送记录），已在 `.gitignore` 中排除，不会上传到 GitHub
