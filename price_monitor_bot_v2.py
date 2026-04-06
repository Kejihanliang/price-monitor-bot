#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
价格监控 Bot v2 - 修复京东价格抓取
使用JD官方价格API替代直接HTML解析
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
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Referer": "https://www.jd.com/",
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

def get_jd_price(sku_id):
    """使用JD价格API获取商品价格"""
    if not requests:
        return None
    try:
        # JD官方价格API
        url = f"https://p.3.cn/prices/mgets?skuIds=J_{sku_id}&type=1"
        r = requests.get(url, headers=HEADERS, timeout=10)
        data = r.json()
        if data and len(data) > 0:
            price_str = data[0].get('p', '')
            if price_str:
                return float(price_str)
    except Exception as e:
        log(f"[JD_API] failed for {sku_id}: {e}")
    
    # Fallback: 直接访问商品页
    try:
        url = f"https://item.jd.com/{sku_id}.html"
        r = requests.get(url, headers=HEADERS, timeout=15)
        r.encoding = r.apparent_encoding or 'utf-8'
        html = r.text
        # 多种价格匹配模式
        patterns = [
            r'"price":"(\d+\.?\d*)"',
            r'"p":(\d+\.?\d*)',
            r'class="price[^"]*">[^<]*<span[^>]*>([^<]+)</span>',
            r'¥(\d+\.?\d*)',
        ]
        for p in patterns:
            m = re.search(p, html)
            if m:
                try:
                    return float(m.group(1))
                except:
                    pass
    except Exception as e:
        log(f"[JD_FALLBACK] failed for {sku_id}: {e}")
    return None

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

def extract_price_from_html(html, name):
    """从HTML中提取价格"""
    if not html:
        return None
    patterns = [
        r'"price":"(\d+\.?\d*)"',
        r'"p":\s*"?(\d+\.?\d*)"?',
        r'class=["\']price["\'][^>]*>(.*?)</',
        r'¥(\d+\.?\d*)',
        r'(\d+\.?\d*)\s*元',
    ]
    for p in patterns:
        m = re.search(p, html, re.I | re.S)
        if m:
            try:
                price_str = m.group(1).replace(',', '')
                return float(price_str)
            except:
                pass
    log("[WARN] Could not extract price from %s" % name)
    return None

def check_item(item):
    url = item.get("url", "")
    name = item.get("name", "")
    if not url:
        return None

    # 提取SKU ID
    sku_id = None
    # 尝试从URL提取
    m = re.search(r'jd\.com/(\d+)', url)
    if m:
        sku_id = m.group(1)
    
    price = None
    if sku_id:
        price = get_jd_price(sku_id)
    
    if price is None:
        html = get_page(url)
        price = extract_price_from_html(html, name)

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
    log("=== 价格监控 Bot v2 启动 ===")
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
        time.sleep(1)  # 避免请求过快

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
