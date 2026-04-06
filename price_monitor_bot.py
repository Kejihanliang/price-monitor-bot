#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
价格监控 Bot - 自动监控商品价格，降价时推送通知
"""
import json, time, os, re, hashlib
from datetime import datetime
try:
    from urllib.parse import urlparse
except ImportError:
    from urlparse import urlparse

try:
    import requests
except ImportError:
    requests = None

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}

CONFIG_FILE = "/www/wwwroot/bot.paidwork.cc/config.json"
LOG_FILE = "/www/wwwroot/bot.paidwork.cc/bot.log"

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
    return {"items": [], "telegram_bot_token": "", "telegram_chat_id": ""}

def save_config(cfg):
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except:
        pass

def get_page(url):
    if not requests:
        return None
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        r.encoding = r.apparent_encoding or "utf-8"
        return r.text
    except Exception as e:
        log("[ERROR] get_page failed for %s: %s" % (url, str(e)[:50]))
        return None

def extract_price(text):
    patterns = [
        r'[¥$]?\s*(\d+\.?\d*)\s*(?:元|美元|USD|CNY|块)',
        r'class=["\']price["\'][^>]*>(.*?)</',
        r'"price"\s*:\s*"?(\d+\.?\d*)"?',
        r'price"\s*:\s*(\d+)',
    ]
    for p in patterns:
        m = re.search(p, text, re.I | re.S)
        if m:
            try:
                return float(m.group(1))
            except:
                pass
    return None

def check_item(item):
    url = item.get("url", "")
    name = item.get("name", url)
    if not url:
        return None

    html = get_page(url)
    if not html:
        return None

    price = extract_price(html)
    if price is None:
        log("[WARN] Could not extract price from %s" % name)
        return None

    price_str = str(price)
    current_hash = hashlib.md5(price_str.encode()).hexdigest()[:8]
    old_price = item.get("last_price")

    result = {
        "changed": current_hash != item.get("last_hash", ""),
        "old_price": old_price,
        "current_price": price,
        "hash": current_hash,
        "url": url,
        "name": name,
    }
    log("[CHECK] %s: price=%.2f %s" % (name, price, "CHANGED!" if result["changed"] else "same"))
    return result

def send_telegram(token, chat_id, msg):
    if not token or not chat_id or not requests:
        return
    try:
        import urllib.parse
        url = "https://api.telegram.org/bot%s/sendMessage" % token
        data = {"chat_id": chat_id, "text": msg, "parse_mode": "HTML"}
        r = requests.post(url, data=data, timeout=10)
        result = r.json()
        if result.get("ok"):
            log("[TG] Message sent OK")
        else:
            log("[TG] Error: " + str(result.get("description", ""))[:100])
    except Exception as e:
        log("[TG] Failed: " + str(e)[:100])

def main():
    log("=== 价格监控 Bot 启动 ===")
    cfg = load_config()

    items = cfg.get("items", [])
    if not items:
        log("[INFO] 暂无监控项，请到 https://bt.paidwork.cc/ 添加")
        return

    log("[INFO] 共 %d 个监控项" % len(items))

    changed_items = []
    for item in items:
        if not item.get("enabled", True):
            continue
        r = check_item(item)
        if r:
            changed_items.append((item, r))
            if r["changed"]:
                item["last_hash"] = r["hash"]
                item["last_price"] = r["current_price"]

    # Send notifications
    token = cfg.get("telegram_bot_token", "")
    chat_id = cfg.get("telegram_chat_id", "")
    if token and chat_id:
        for item, r in changed_items:
            if r["changed"]:
                old = r["old_price"]
                new = r["current_price"]
                if old and new < old:
                    emoji = u"\U0001f4c9"  # down arrow
                elif old and new > old:
                    emoji = u"\U0001f4c8"  # up arrow
                else:
                    emoji = u"\U0001f389"  # new
                msg = "%s <b>Price Change</b>\n%s\nOld: %s\nNew: %s\n%s" % (
                    emoji, item["name"],
                    str(old) if old else "N/A",
                    str(new),
                    item.get("url", "")
                )
                send_telegram(token, chat_id, msg)

    save_config(cfg)
    log("=== 检查完成，共 %d 项 ===" % len(items))

if __name__ == "__main__":
    main()
