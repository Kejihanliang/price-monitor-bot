#!/usr/bin/env python3
"""创建订阅系统 - Telegram Bot订阅管理"""
import json, os, hashlib
from datetime import datetime

CONFIG_FILE = "/www/wwwroot/bot.paidwork.cc/config.json"
LOG_FILE = "/www/wwwroot/bot.paidwork.cc/bot.log"
SUBSCRIBERS_FILE = "/www/wwwroot/bot.paidwork.cc/subscribers.json"

def log(msg):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = "[%s] %s" % (ts, msg)
    try:
        print(line)
    except:
        print(str(line))
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except:
        pass

def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            pass
    return {}

def save_config(cfg):
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except:
        pass

def load_subscribers():
    if os.path.exists(SUBSCRIBERS_FILE):
        try:
            with open(SUBSCRIBERS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            pass
    return {"users": [], "channel_id": ""}

def save_subscribers(subs):
    try:
        with open(SUBSCRIBERS_FILE, "w", encoding="utf-8") as f:
            json.dump(subs, f, ensure_ascii=False, indent=2)
    except:
        pass

def get_bot_info(token):
    import requests
    try:
        r = requests.get(f"https://api.telegram.org/bot{token}/getMe", timeout=10)
        return r.json()
    except:
        return None

def create_subscription_message():
    msg = """📦 <b>价格监控 Bot - 订阅服务</b>

🔔 订阅功能：
• 输入商品链接，自动监控价格
• 价格变化时立即推送通知
• 支持京东/淘宝/苏宁等平台

💰 价格：
• ¥99/月
• ¥899/年（省 ¥289）

👇 点击下方按钮订阅：
/subscribe 立即订阅
/unsubscribe 取消订阅
/help 获取帮助
"""
    return msg

def send_to_channel(token, channel_id, msg):
    import requests
    try:
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        data = {"chat_id": channel_id, "text": msg, "parse_mode": "HTML", "disable_web_page_preview": "false"}
        r = requests.post(url, data=data, timeout=10)
        return r.json()
    except Exception as e:
        log(f"[TG Channel] Error: {e}")
        return None

def main():
    cfg = load_config()
    subs = load_subscribers()
    token = cfg.get("telegram_bot_token", "")
    chat_id = cfg.get("telegram_chat_id", "")
    
    log("=== 订阅系统初始化 ===")
    log(f"TG Token: {token[:20]}...")
    log(f"Channel ID: {subs.get('channel_id', '')}")
    log(f"Subscriber count: {len(subs.get('users', []))}")
    
    # 保存订阅消息到文件，供web界面使用
    msg_file = "/www/wwwroot/bot.paidwork.cc/subscription_msg.txt"
    try:
        with open(msg_file, "w", encoding="utf-8") as f:
            f.write(create_subscription_message())
        log(f"Subscription message saved")
    except Exception as e:
        log(f"Error saving message: {e}")
    
    log("=== 订阅系统就绪 ===")

if __name__ == "__main__":
    main()
