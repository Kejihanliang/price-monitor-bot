#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bot Web 状态页面 - 监控配置和状态
"""
import json
from flask import Flask, jsonify, request, render_template_string
import os

app = Flask(__name__)

CONFIG_FILE = "/www/wwwroot/bot.paidwork.cc/config.json"
DATA_DIR = "/www/wwwroot/bot.paidwork.cc/data"
LOG_FILE = "/www/wwwroot/bot.paidwork.cc/bot.log"

HTML = """
<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="utf-8">
<title>价格监控 Bot</title>
<style>
body{font-family:Arial,sans-serif;max-width:900px;margin:40px auto;padding:0 20px;background:#f5f5f5}
h1{color:#8A2BE2}
.status{background:#fff;padding:20px;border-radius:8px;margin:20px 0;box-shadow:0 2px 8px rgba(0,0,0,0.1)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:15px}
.card{background:#fff;padding:15px;border-radius:8px;border-left:4px solid #8A2BE2}
.card h3{margin:0 0 10px;font-size:16px}
.card .url{color:#666;font-size:12px;word-break:break-all}
.card .price{font-size:24px;font-weight:bold;color:#e74c3c}
.card .changed{color:#27ae60}
.card .unchanged{color:#95a5a6}
form{background:#fff;padding:20px;border-radius:8px;margin:20px 0}
input,select{display:block;width:100%;padding:10px;margin:8px 0;box-sizing:border-box;border:1px solid #ddd;border-radius:4px}
button{background:#8A2BE2;color:#fff;padding:12px 30px;border:none;border-radius:4px;cursor:pointer;font-size:16px}
button:hover{background:#6B21A8}
.logs{background:#1e1e1e;color:#0f0;padding:15px;border-radius:8px;font-family:monospace;font-size:13px;max-height:300px;overflow-y:scroll}
</style>
</head>
<body>
<h1>📊 价格监控 Bot</h1>

<div class="status">
<h2>状态</h2>
<p>运行时间: {{ uptime }}</p>
<p>监控项目: {{ items|length }} 个</p>
<p>已开启通知: {{ notify }}</p>
</div>

<div class="status">
<h2>监控项目</h2>
<div class="grid">
{% for item in items %}
<div class="card">
<h3>{{ item.name }}</h3>
<div class="url">{{ item.url }}</div>
<br>
{% if item.type == 'price' %}
<div class="price {{ 'changed' if item.changed else 'unchanged' }}">
{{ item.last_price if item.last_price else '—' }}元
</div>
<div>类型: 价格监控</div>
<div>{{ '🟢 已启用' if item.enabled else '🔴 已禁用' }}</div>
{% endif %}
</div>
{% endfor %}
</div>
</div>

<div class="status">
<h2>📋 添加/修改监控项</h2>
<form method="post" action="/add">
<input name="name" placeholder="名称(如: iPhone15 京东)" required>
<input name="url" placeholder="商品URL" type="url" required>
<input name="item_type" value="price" type="hidden">
<button type="submit">添加监控</button>
</form>
</div>

<div class="status">
<h2>📜 最近日志</h2>
<div class="logs">{{ logs }}</div>
</div>

<div class="status">
<h2>⚙️ Telegram 配置</h2>
<form method="post" action="/config">
<input name="bot_token" placeholder="Bot Token" value="{{ bot_token }}">
<input name="chat_id" placeholder="Chat ID" value="{{ chat_id }}">
<button type="submit">保存配置</button>
</form>
</div>
</body>
</html>
"""

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"items": [], "telegram_bot_token": "", "telegram_chat_id": ""}

def save_config(cfg):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)

def get_logs():
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            lines = f.readlines()
        return "".join(lines[-50:])
    return "暂无日志"

@app.route("/")
def index():
    cfg = load_config()
    items = cfg.get("items", [])
    logs = get_logs().replace("<", "&lt;").replace(">", "&gt;")
    uptime = "运行中 (cron每30分钟检查)"
    return render_template_string(HTML,
        uptime=uptime,
        items=items,
        notify="✅ 已配置" if cfg.get("telegram_bot_token") else "❌ 未配置",
        bot_token=cfg.get("telegram_bot_token", ""),
        chat_id=cfg.get("telegram_chat_id", ""),
        logs=logs
    )

@app.route("/add", methods=["POST"])
def add_item():
    cfg = load_config()
    name = request.form.get("name", "").strip()
    url = request.form.get("url", "").strip()
    item_type = request.form.get("item_type", "price")
    if name and url:
        cfg.setdefault("items", []).append({
            "name": name,
            "url": url,
            "type": item_type,
            "last_hash": "",
            "last_price": None,
            "enabled": True
        })
        save_config(cfg)
    return index()

@app.route("/config", methods=["POST"])
def save_tg_config():
    cfg = load_config()
    cfg["telegram_bot_token"] = request.form.get("bot_token", "").strip()
    cfg["telegram_chat_id"] = request.form.get("chat_id", "").strip()
    save_config(cfg)
    return index()

@app.route("/api/status")
def api_status():
    cfg = load_config()
    return jsonify(cfg)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8787, debug=False)
