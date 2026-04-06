#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
优惠聚合 Bot v2 - 修复ZDM和来源问题
多源优惠推送，增加更多可靠来源
"""
import requests, re, json, time, os, hashlib, random
from datetime import datetime

CONFIG_FILE = "/www/wwwroot/bot.paidwork.cc/deals_config.json"
LOG_FILE = "/www/wwwroot/bot.paidwork.cc/deals.log"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1",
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
    return {"telegram_bot_token": "", "telegram_chat_id": "", "keywords": [], "posted": []}

def save_config(cfg):
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except: pass

def get_html(url, timeout=15, retry=2):
    for attempt in range(retry):
        try:
            r = requests.get(url, headers=HEADERS, timeout=timeout, allow_redirects=True, 
                           headers={"User-Agent": HEADERS["User-Agent"], "Accept-Language": "zh-CN,zh;q=0.9"})
            r.encoding = r.apparent_encoding or "utf-8"
            return r.text
        except Exception as e:
            if attempt < retry - 1:
                time.sleep(2)
            log("[ERR] get %s: %s" % (url[:50], str(e)[:50]))
    return None

def get_json(url, timeout=10):
    try:
        r = requests.get(url, headers=HEADERS, timeout=timeout)
        return r.json()
    except:
        return None

def send_telegram(token, chat_id, msg):
    if not token or not chat_id:
        return False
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
    try:
        url = f"https://s.1688.com/so/search.json?keywords={requests.utils.quote(keyword)}&pageSize=20"
        data = get_json(url)
        if not data:
            # Fallback to search page
            url2 = f"https://s.1688.com/so/search.json?keyword={requests.utils.quote(keyword)}"
            data = get_json(url2)
        if not data:
            return []
        try:
            offers = data.get("result", {}).get("offerResultList", [])
            results = []
            for o in offers[:10]:
                title = re.sub(r'<[^>]+>', '', o.get("title", ""))
                price = o.get("price", "")
                deal_url = o.get("offerDetailUrl", "") or f"https://detail.1688.com/offer/{o.get('offerId', '')}.html"
                if title and price:
                    results.append({"title": title[:50], "price": price, "url": deal_url, "source": "1688"})
            return results
        except Exception as e:
            log("[ERR] 1688 parse: " + str(e)[:50])
    except Exception as e:
        log("[ERR] 1688: " + str(e)[:50])
    return []

# ===== 苏宁商品搜索 =====
def fetch_suning(keyword):
    try:
        url = f"https://search.suning.com/emall/search?keyword={requests.utils.quote(keyword)}&pg=1&cp=0"
        html = get_html(url)
        if not html:
            return []
        results = []
        titles = re.findall(r'"word":"([^"]+)"', html)
        prices = re.findall(r'"salePrice":"(\d+\.?\d*)"', html)
        urls = re.findall(r'"productUrl":"([^"]+)"', html)
        imgs = re.findall(r'"imageUrl":"([^"]+)"', html)
        for i in range(min(len(titles), min(10, len(prices)))):
            url = urls[i] if i < len(urls) else ""
            if url and not url.startswith("http"):
                url = "https:" + url
            img = imgs[i] if i < len(imgs) else ""
            if img and not img.startswith("http"):
                img = "https:" + img
            results.append({
                "title": titles[i][:50],
                "price": prices[i] if i < len(prices) else "",
                "url": url,
                "img": img,
                "source": "苏宁"
            })
        return results
    except Exception as e:
        log("[ERR] 苏宁: " + str(e)[:50])
    return []

# ===== 唯品会搜索 =====
def fetch_vip(keyword):
    try:
        url = f"https://category.vip.com/search.php?q={requests.utils.quote(keyword)}&page=1"
        html = get_html(url)
        if not html:
            return []
        results = []
        titles = re.findall(r'class="goods-item-name">(.*?)</div>', html, re.S)
        prices = re.findall(r'class="goods-item-price">(.*?)</div>', html, re.S)
        links = re.findall(r'href="(/deal/\d+\.html[^"]*)"', html)
        imgs = re.findall(r'data-original="([^"]+)"', html)
        for i in range(min(len(titles), min(len(prices), min(10, len(links))))):
            title = re.sub(r'<[^>]+>', '', titles[i]).strip()[:50]
            price = re.sub(r'<[^>]+>', '', prices[i]).strip()
            link = ("https://www.vip.com" + links[i]) if i < len(links) else ""
            img = imgs[i] if i < len(imgs) else ""
            if img and not img.startswith("http"):
                img = "https:" + img
            if title and price:
                results.append({"title": title, "price": price, "url": link, "img": img, "source": "唯品会"})
        return results
    except Exception as e:
        log("[ERR] 唯品会: " + str(e)[:50])
    return []

# ===== 什么值得买 (ZDM) - 使用API替代方案 =====
def fetch_zdm(keyword):
    """ZDM优惠推送 - 使用移动端API"""
    try:
        # 尝试ZDM移动API
        url = f"https://api.smzdm.com/v1/search?q={requests.utils.quote(keyword)}&limit=10"
        data = get_json(url)
        if data and data.get("data"):
            results = []
            for item in data["data"][:10]:
                results.append({
                    "title": item.get("article_title", "")[:50],
                    "price": item.get("price", ""),
                    "url": item.get("article_url", ""),
                    "source": "值得买"
                })
            return results
    except Exception as e:
        log("[ERR] ZDM API: " + str(e)[:50])
    
    # Fallback: 直接抓移动端页面
    try:
        url = f"https://m.smzdm.com/fenlei/?q={requests.utils.quote(keyword)}"
        html = get_html(url, timeout=20)
        if not html:
            return []
        results = []
        titles = re.findall(r'"title":"([^"]+)"', html)
        prices = re.findall(r'"price":"([^"]+)"', html)
        links = re.findall(r'"articleUrl":"([^"]+)"', html)
        for i in range(min(len(titles), min(10, len(prices), len(links)))):
            link = links[i] if i < len(links) else ""
            if link and not link.startswith("http"):
                link = "https:" + link
            results.append({
                "title": titles[i][:50] if i < len(titles) else "",
                "price": prices[i] if i < len(prices) else "",
                "url": link,
                "source": "值得买"
            })
        return results
    except Exception as e:
        log("[ERR] ZDM mobile: " + str(e)[:50])
    
    return []

# ===== 拼多多优惠 =====
def fetch_pdd(keyword):
    """拼多多优惠搜索"""
    try:
        url = f"https://mobile.yangkeduo.com/search.html?search_key={requests.utils.quote(keyword)}"
        html = get_html(url)
        if not html:
            return []
        results = []
        # 拼多多页面结构复杂，提取有限
        titles = re.findall(r'"goods_name":"([^"]+)"', html)
        prices = re.findall(r'"group_price":"(\d+\.?\d*)"', html)
        links = re.findall(r'"goods_url":"([^"]+)"', html)
        for i in range(min(len(titles), 10)):
            link = links[i] if i < len(links) else ""
            if link and not link.startswith("http"):
                link = "https://yangkeduo.com" + link
            results.append({
                "title": titles[i][:50],
                "price": prices[i] if i < len(prices) else "",
                "url": link,
                "source": "拼多多"
            })
        return results
    except Exception as e:
        log("[ERR] 拼多多: " + str(e)[:50])
    return []

def format_deal(item):
    title = item.get("title", "")[:50]
    price = item.get("price", "")
    url = item.get("url", "")
    source = item.get("source", "")
    msg = f"<b>{title}</b>\n"
    if price:
        msg += f"💰 <b>{price}</b>\n"
    msg += f"🏪 {source}\n"
    if url:
        msg += f"🔗 {url}"
    return msg

def main():
    log("=== 优惠聚合Bot v2 启动 ===")
    cfg = load_config()
    
    # 如果没有keywords，用默认
    keywords = cfg.get("keywords", [])
    if not keywords:
        keywords = ["iPhone15", "蓝牙耳机", "运动鞋", "面膜", "零食", "笔记本电脑", "空气净化器", "电动牙刷"]
        cfg["keywords"] = keywords
        save_config(cfg)
    
    posted = set(cfg.get("posted", []))
    new_count = 0
    
    fetchers = [
        (fetch_1688, "1688"),
        (fetch_suning, "苏宁"),
        (fetch_vip, "唯品会"),
        (fetch_zdm, "值得买"),
        (fetch_pdd, "拼多多"),
    ]
    
    for kw in keywords:
        log(f"[*] 搜索: {kw}")
        all_deals = []
        
        for fetcher, name in fetchers:
            try:
                deals = fetcher(kw)
                if deals:
                    log(f"[+] {name} 找到 {len(deals)} 条")
                    all_deals.extend(deals)
                time.sleep(random.uniform(1, 3))
            except Exception as e:
                log(f"[ERR] {name} failed: {str(e)[:50]}")
        
        for deal in all_deals:
            h = hashlib.md5((deal.get("title","") + deal.get("price","")).encode()).hexdigest()[:12]
            if h in posted:
                continue
            msg = format_deal(deal)
            if send_telegram(cfg.get("telegram_bot_token", ""), cfg.get("telegram_chat_id", ""), msg):
                posted.add(h)
                new_count += 1
                log(f"[SENT] {deal.get('title','')[:30]} - {deal.get('price','')}")
                time.sleep(3)
        
        time.sleep(2)
    
    cfg["posted"] = list(posted)[-500:]
    save_config(cfg)
    log(f"=== 完成，新增 {new_count} 条 ===")

if __name__ == "__main__":
    main()
