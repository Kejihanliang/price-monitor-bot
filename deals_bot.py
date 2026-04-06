#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import requests, re, json, time, os, hashlib, random
from datetime import datetime

CONFIG_FILE = "/www/wwwroot/bot.paidwork.cc/deals_config.json"
LOG_FILE = "/www/wwwroot/bot.paidwork.cc/deals.log"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Referer": "https://www.google.com",
}

def log(msg):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = "[%s] %s" % (ts, msg)
    print(line)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except: pass

def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except: pass
    return {"telegram_bot_token": "8622839958:AAGjZ_pl7BQd70ll4UKrWknhjuNLHFGR9s8", "telegram_chat_id": "7359669230", "keywords": [], "posted": []}

def save_config(cfg):
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except: pass

def get_html(url, timeout=10):
    try:
        r = requests.get(url, headers=HEADERS, timeout=timeout, allow_redirects=True)
        r.encoding = r.apparent_encoding or "utf-8"
        return r.text
    except Exception as e:
        log("[ERR] get %s: %s" % (url[:50], str(e)[:50]))
        return None

def get_json(url, timeout=10):
    try:
        r = requests.get(url, headers=HEADERS, timeout=timeout)
        return r.json()
    except:
        return None

def send_telegram(token, chat_id, msg):
    try:
        url = "https://api.telegram.org/bot%s/sendMessage" % token
        data = {"chat_id": chat_id, "text": msg, "parse_mode": "HTML", "disable_web_page_preview": "true"}
        r = requests.post(url, data=data, timeout=10)
        result = r.json()
        if result.get("ok"):
            return True
        log("[TG] err: " + str(result.get("description", ""))[:50])
    except Exception as e:
        log("[TG] fail: " + str(e)[:50])
    return False

# ===== 1688 商品搜索 =====
def fetch_1688(keyword):
    url = "https://s.1688.com/so/search.json?keywords=%s&beginPage=0&pageSize=20&sortType萝卜" % requests.utils.quote(keyword)
    # Try the actual 1688 search page
    url2 = "https://s.1688.com/so/search.json?keywords=%s&pageSize=20" % requests.utils.quote(keyword)
    data = get_json(url2)
    if not data:
        return []
    try:
        offers = data.get("result", {}).get("offerResultList", [])
        results = []
        for o in offers[:10]:
            title = re.sub(r'<[^>]+>', '', o.get("title", ""))
            price = o.get("price", "")
            deal_url = o.get("offerDetailUrl", "") or "https://detail.1688.com/offer/%s.html" % o.get("offerId", "")
            if title and price:
                results.append({"title": title, "price": price, "url": deal_url, "source": "1688"})
        return results
    except Exception as e:
        log("[ERR] 1688: " + str(e)[:50])
    return []

# ===== 苏宁商品搜索 =====
def fetch_suning(keyword):
    url = "https://search.suning.com/emall/search?keyword=%s&pg=1&cp=0" % requests.utils.quote(keyword)
    html = get_html(url)
    if not html:
        return []
    results = []
    # 匹配苏宁商品
    titles = re.findall(r'"word":"([^"]+)"', html)
    prices = re.findall(r'"salePrice":"(\d+\.?\d*)"', html)
    urls = re.findall(r'"productUrl":"([^"]+)"', html)
    imgs = re.findall(r'"imageUrl":"([^"]+)"', html)
    for i in range(min(len(titles), 10)):
        url = urls[i] if i < len(urls) else ""
        if url and not url.startswith("http"):
            url = "https:" + url
        img = imgs[i] if i < len(imgs) else ""
        if img and not img.startswith("http"):
            img = "https:" + img
        results.append({
            "title": titles[i],
            "price": prices[i] if i < len(prices) else "",
            "url": url,
            "img": img,
            "source": "苏宁"
        })
    return results

# ===== 唯品会搜索 =====
def fetch_vip(keyword):
    url = "https://category.vip.com/search.php?q=%s&page=1" % requests.utils.quote(keyword)
    html = get_html(url, timeout=15)
    if not html:
        return []
    results = []
    titles = re.findall(r'class="goods-item-name">(.*?)</div>', html, re.S)
    prices = re.findall(r'class="goods-item-price">(.*?)</div>', html, re.S)
    links = re.findall(r'href="(/deal/\d+\.html[^"]*)"', html)
    imgs = re.findall(r'data-original="([^"]+)"', html)
    for i in range(min(len(titles), len(prices), 10)):
        title = re.sub(r'<[^>]+>', '', titles[i]).strip()[:50]
        price = re.sub(r'<[^>]+>', '', prices[i]).strip()
        link = ("https://www.vip.com" + links[i]) if i < len(links) else ""
        img = imgs[i] if i < len(imgs) else ""
        if img and not img.startswith("http"):
            img = "https:" + img
        if title and price:
            results.append({"title": title, "price": price, "url": link, "img": img, "source": "唯品会"})
    return results

# ===== 什么值得买 =====
def fetch_zdm(keyword):
    """什么值得买优惠推送"""
    url = "https://search.zdm.com/?keyword=%s&page=1" % requests.utils.quote(keyword)
    html = get_html(url, timeout=15)
    if not html:
        return []
    results = []
    titles = re.findall(r'"title":"([^"]+)"', html)
    prices = re.findall(r'"price":"([^"]+)"', html)
    links = re.findall(r'"articleUrl":"([^"]+)"', html)
    for i in range(min(len(titles), len(prices), len(links), 10)):
        link = links[i]
        if link and not link.startswith("http"):
            link = "https:" + link
        results.append({
            "title": titles[i][:50],
            "price": prices[i],
            "url": link,
            "source": "值得买"
        })
    return results

def format_deal(item):
    title = item.get("title", "")[:50]
    price = item.get("price", "")
    url = item.get("url", "")
    source = item.get("source", "")
    msg = "<b>%s</b>\n" % title
    if price:
        msg += "💰 <b>%s</b>\n" % price
    msg += "🏪 %s\n" % source
    if url:
        msg += "🔗 %s" % url
    return msg

def main():
    log("=== 优惠聚合Bot启动 ===")
    cfg = load_config()
    keywords = cfg.get("keywords", [])
    if not keywords:
        keywords = ["iPhone15", "蓝牙耳机", "运动鞋", "面膜", "零食", "笔记本电脑"]
        cfg["keywords"] = keywords
        save_config(cfg)

    posted = set(cfg.get("posted", []))
    new_count = 0

    for kw in keywords:
        log("[*] 搜索: %s" % kw)
        all_deals = []

        for fetcher, name in [(fetch_1688, "1688"), (fetch_suning, "苏宁"), (fetch_vip, "唯品会"), (fetch_zdm, "值得买")]:
            try:
                deals = fetcher(kw)
                if deals:
                    log("[+] %s找到%d条" % (name, len(deals)))
                    all_deals.extend(deals)
                time.sleep(random.uniform(1, 3))
            except Exception as e:
                log("[ERR] %s failed: %s" % (name, str(e)[:50]))

        for deal in all_deals:
            h = hashlib.md5((deal.get("title","") + deal.get("price","")).encode()).hexdigest()[:12]
            if h in posted:
                continue
            msg = format_deal(deal)
            if send_telegram(cfg["telegram_bot_token"], cfg["telegram_chat_id"], msg):
                posted.add(h)
                new_count += 1
                log("[SENT] %s - %s" % (deal.get("title","")[:30], deal.get("price","")))
                time.sleep(3)

    cfg["posted"] = list(posted)[-500:]
    save_config(cfg)
    log("=== 完成，新增%d条 ===" % new_count)

if __name__ == "__main__":
    main()
