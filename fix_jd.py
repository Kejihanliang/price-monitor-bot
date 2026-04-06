#!/usr/bin/env python3
"""修复京东价格抓取 - 测试实际页面结构"""
import requests
import re
import json
import sys

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}

def test_url(name, url):
    print(f"\n=== Testing {name} ===")
    print(f"URL: {url}")
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        r.encoding = r.apparent_encoding or 'utf-8'
        html = r.text
        print(f"Status: {r.status_code}, Length: {len(html)}")
        
        # Try various price patterns
        patterns = [
            (r'"price":"(\d+\.?\d*)"', 'JSON price'),
            (r'"price":\s*(\d+\.?\d*)', 'JSON price v2'),
            (r'class=["\']price["\'][^>]*>([^<]+)', 'class price'),
            (r'¥(\d+\.?\d*)', '¥ symbol'),
            (r'item\.jd\.com\/(\d+)\.shtml', 'JD item URL'),
            (r'"skuId"\s*:\s*"?(\d+)"?', 'SKU ID'),
            (r'"name"\s*:\s*"([^"]+)"', 'name'),
        ]
        
        for pattern, desc in patterns:
            matches = re.findall(pattern, html)
            if matches:
                print(f"  [{desc}] Found: {matches[:5]}")
        
        # Show relevant HTML around price
        price_idx = html.find('price')
        if price_idx > 0:
            snippet = html[max(0, price_idx-50):price_idx+200]
            print(f"  Price context: {snippet[:200]}")
        
        return html
    except Exception as e:
        print(f"Error: {e}")
        return None

# Test iPhone
test_url("iPhone 15 Pro", "https://item.jd.com/100058300000.html")

# Test 戴森
test_url("戴森吹风机", "https://item.jd.com/100012043.html")

# Test 茅台
test_url("茅台53度", "https://item.jd.com/100009086393.html")

# Try JD price API
print("\n=== Testing JD Price API ===")
urls = [
    ("https://p.3.cn/prices/mgets?skuIds=J_100058300000,J_100012043,J_100009086393", "p.3.cn API"),
]

for url, desc in urls:
    print(f"\nTesting {desc}: {url}")
    try:
        r = requests.get(url, headers=HEADERS, timeout=10)
        print(f"Status: {r.status_code}")
        print(f"Response: {r.text[:500]}")
    except Exception as e:
        print(f"Error: {e}")
