#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
价格监控 Bot v4 - 京东被墙，改用1688+苏宁+多源
监控来源：1688(主)、苏宁(备)、淘宝搜索
"""
import json, time, os, re, hashlib
from datetime import datetime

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

def get_html(url, timeout=15):
    if not requests:
        return None
    try:
        r = requests.get(url, headers=HEADERS, timeout=timeout, allow_redirects=True)
        r.encoding = r.apparent_encoding or 'utf-8'
        return r.text
    except Exception as e:
        log("[ERR] get %s: %s" % (url[:50], str(e)[:50]))
        return None

def extract_price(text):
    if not text:
        return None
    patterns = [
        r'"price"\s*:\s*"?(\d+\.?\d*)"?',
        r'"salePrice"\s*:\s*"?(\d+\.?\d*)"?',
        r'"priceShow"\s*:\s*"(\d+\.?\d*)"',
        r'¥\s*(\d+\.?\d*)',
        r'price["\s>:=]+(\d+\.?\d*)',
        r'(\d+\.?\d*)\s*元',
    ]
    for p in patterns:
        m = re.search(p, text, re.I)
        if m:
            try:
                price_str = m.group(1).replace(',', '').strip()
                price = float(price_str)
                if 0 < price < 100000:
                    return price
            except:
                pass
    return None

# ===== 1688 价格获取 =====
def get_1688_price(keyword):
    """通过1688搜索获取商品参考价"""
    try:
        url = f"https://s.1688.com/so/search.json?keywords={requests.utils.quote(keyword)}&pageSize=5&sortType=rise"
        html = get_html(url)
        if not html:
            return None
        # 1688返回的是JSON
        import json as json_lib
        try:
            data = json_lib.loads(html)
            offers = data.get('result', {}).get('offerResultList', [])
            if offers:
                # 返回第一个商品的価格
                for o in offers[:3]:
                    price = o.get('price', '')
                    if price:
                        try:
                            return float(price)
                        except:
                            pass
        except:
            pass
        # Fallback: regex on JSON text
        prices = re.findall(r'"price"\s*:\s*"?([\d.]+)"?', html)
        for p in prices[:3]:
            try:
                return float(p)
            except:
                pass
    except Exception as e:
        log(f"[1688] error: {e}")
    return None

# ===== 苏宁价格获取 =====
def get_suning_price(keyword):
    """通过苏宁搜索获取商品价格"""
    try:
        url = f"https://search.suning.com/emall/search?keyword={requests.utils.quote(keyword)}&pg=1&cp=0"
        html = get_html(url)
        if not html:
            return None
        prices = re.findall(r'"salePrice"\s*:\s*"?(\d+\.?\d*)"?', html)
        for p in prices[:3]:
            try:
                return float(p)
            except:
                pass
    except Exception as e:
        log(f"[苏宁] error: {e}")
    return None

# ===== 淘宝/天猫价格 =====
def get_taobao_price(keyword):
    """通过淘宝搜索获取商品价格"""
    try:
        url = f"https://suggest.taobao.com/sug?q={requests.utils.quote(keyword)}"
        html = get_html(url)
        if html:
            import json as json_lib
            try:
                data = json_lib.loads(html)
                if 'result' in data:
                    for item in data['result']:
                        if len(item) > 1:
                            try:
                                return float(re.search(r'\d+\.?\d*', str(item[1])).group())
                            except:
                                pass
            except:
                pass
    except Exception as e:
        log(f"[淘宝] error: {e}")
    return None

def check_item(item):
    name = item.get("name", "")
    keyword = name  # Use name as search keyword
    
    # 尝试多个来源
    price = None
    source = ""
    
    # 1. 1688
    p = get_1688_price(keyword)
    if p:
        price = p
        source = "1688"
        log(f"[1688] {name}: {price}")
    
    # 2. 苏宁
    if not price:
        p = get_suning_price(keyword)
        if p:
            price = p
            source = "苏宁"
            log(f"[苏宁] {name}: {price}")
    
    # 3. 淘宝
    if not price:
        p = get_taobao_price(keyword)
        if p:
            price = p
            source = "淘宝"
            log(f"[淘宝] {name}: {price}")
    
    if price is None:
        log("[WARN] Could not get price for %s" % name)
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
        "source": source,
        "name": name,
    }
    change_str = "CHANGED!" if result["changed"] else "same"
    log("[CHECK] %s [%s]: %.2f %s" % (name, source, price, change_str))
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
    log("=== 价格监控 Bot v4 启动 ===")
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
        time.sleep(3)  # 避免请求过快

    # Send notifications
    token = cfg.get("telegram_bot_token", "")
    chat_id = cfg.get("telegram_chat_id", "")
    if token and chat_id:
        for item, r in changed_items:
            if r["changed"]:
                old = r["old_price"]
                new = r["current_price"]
                source = r.get("source", "")
                if old and new < old:
                    emoji = "📉"
                elif old and new > old:
                    emoji = "📈"
                else:
                    emoji = "🔔"
                msg = "%s <b>Price Change [%s]</b>\n%s\nOld: %s\nNew: %s" % (
                    emoji, source, item["name"],
                    str(old) if old else "N/A",
                    str(new)
                )
                send_telegram(token, chat_id, msg)
        if not changed_items:
            log("[INFO] 无价格变化")

    save_config(cfg)
    log("=== 检查完成，共 %d 项 ===" % len(items))

if __name__ == "__main__":
    main()
