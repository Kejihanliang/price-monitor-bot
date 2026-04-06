#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
价格监控 Bot v3 - 修复京东价格抓取
使用直接HTML解析 + 多源价格API
"""
import json, time, os, re, hashlib
from datetime import datetime

try:
    import requests
except ImportError:
    requests = None

HEADERS = {
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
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

def get_page(url, timeout=20):
    if not requests:
        return None
    try:
        r = requests.get(url, headers=HEADERS, timeout=timeout, allow_redirects=True)
        r.encoding = r.apparent_encoding or 'utf-8'
        return r.text
    except Exception as e:
        log("[ERROR] get_page failed for %s: %s" % (url, str(e)[:50]))
        return None

def extract_price(text, name=""):
    if not text:
        return None
    # Try many patterns
    patterns = [
        r'"price"\s*:\s*"?(\d+\.?\d*)"?',
        r'"salePrice"\s*:\s*"?(\d+\.?\d*)"?',
        r'"priceShow"\s*:\s*"(\d+\.?\d*)"',
        r'class="[^"]*price[^"]*"[^>]*>([^<]{1,20})',
        r'¥\s*(\d+\.?\d*)',
        r'item\.jd\.com.*?(\d+\.?\d*)\s*元',
    ]
    for p in patterns:
        m = re.search(p, text, re.I)
        if m:
            try:
                price_str = m.group(1).replace(',', '').strip()
                price = float(price_str)
                if price > 0 and price < 1000000:  # Sanity check
                    return price
            except:
                pass
    log("[WARN] Could not extract price from %s" % name)
    return None

def check_jd_item(url, name):
    """检查京东商品价格"""
    html = get_page(url)
    if not html:
        return None
    
    # JD has multiple price locations, try all
    price = extract_price(html, name)
    if price:
        return price
    
    # Try JD's own price API endpoint
    # Extract SKU from URL
    sku_m = re.search(r'jd\.com/(\d+)', url)
    if sku_m:
        sku = sku_m.group(1)
        # Try alternative JD price sources
        apis = [
            f"https://item.jd.com/{sku}.html",  # Already tried
            f"https://p.3.cn/prices/mgets?skuIds=J_{sku}",
        ]
        
        # Try mobile page
        mobile_url = f"https://m.jd.com/products/{sku}.html"
        mobile_html = get_page(mobile_url)
        if mobile_html:
            price = extract_price(mobile_html, name)
            if price:
                return price
    
    return None

def check_item(item):
    url = item.get("url", "")
    name = item.get("name", "")
    if not url:
        return None

    price = check_jd_item(url, name)

    if price is None:
        log("[WARN] Could not extract price from %s" % name)
        return None

    price_str = str(price)
    current_hash = hashlib.md5(price_str.encode()).hexdigest()[:8]
    old_price = item.get("last_price")
    old_hash = item.get("last_hash", "")

    result = {
        "changed": current_hash != old_hash,
        "old_price": old_price,
        "current_price": price,
        "hash": current_hash,
        "url": url,
        "name": name,
    }
    change_str = "CHANGED!" if result["changed"] else "same"
    log("[CHECK] %s: price=%.2f %s" % (name, price, change_str))
    return result

def send_telegram(token, chat_id, msg):
    if not token or not chat_id or not requests:
        return
    try:
        url = "https://api.telegram.org/bot%s/sendMessage" % token
        data = {"chat_id": chat_id, "text": msg, "parse_mode": "HTML", "disable_web_page_preview": "true"}
        r = requests.post(url, data=data, timeout=10)
        result = r.json()
        if result.get("ok"):
            log("[TG] Message sent OK")
        else:
            log("[TG] Error: " + str(result.get("description", ""))[:100])
    except Exception as e:
        log("[TG] Failed: " + str(e)[:100])

def main():
    log("=== 价格监控 Bot v3 启动 ===")
    cfg = load_config()

    items = cfg.get("items", [])
    if not items:
        log("[INFO] 暂无监控项，请到 https://bot.paidwork.cc/ 添加")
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
        time.sleep(2)  # 避免请求过快

    # Send notifications
    token = cfg.get("telegram_bot_token", "")
    chat_id = cfg.get("telegram_chat_id", "")
    if token and chat_id:
        for item, r in changed_items:
            if r["changed"]:
                old = r["old_price"]
                new = r["current_price"]
                if old and new < old:
                    emoji = "📉"
                elif old and new > old:
                    emoji = "📈"
                else:
                    emoji = "🔔"
                msg = "%s <b>Price Change</b>\n%s\nOld: %s\nNew: %s\n%s" % (
                    emoji, item["name"],
                    str(old) if old else "N/A",
                    str(new),
                    item.get("url", "")
                )
                send_telegram(token, chat_id, msg)
        if not changed_items:
            log("[INFO] 无价格变化")

    save_config(cfg)
    log("=== 检查完成，共 %d 项 ===" % len(items))

if __name__ == "__main__":
    main()
