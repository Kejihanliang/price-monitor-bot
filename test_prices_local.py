#!/usr/bin/env python3
import requests, re, sys
sys.stdout.reconfigure(encoding='utf-8')

headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}

tests = [
    ('https://search.suning.com/emall/search?keyword=iPhone15&pg=1&cp=0', 'Suning'),
    ('https://category.vip.com/search.php?q=iPhone15&page=1', 'Vip'),
]

for url, name in tests:
    print(f"\n=== {name} ===")
    try:
        r = requests.get(url, headers=headers, timeout=10)
        print(f"Status: {r.status_code}, Length: {len(r.text)}")
        prices = re.findall(r'salePrice["\s:]+(\d+\.?\d*)', r.text)
        print(f"Prices: {prices[:5]}")
        prices2 = re.findall(r'price["\s:]+(\d+\.?\d*)', r.text)
        print(f"Price2: {prices2[:5]}")
        print("HTML:", r.text[:800])
    except Exception as e:
        print(f"Error: {e}")
