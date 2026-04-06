#!/usr/bin/env python3
import paramiko, sys

hostname = '156.238.242.16'
port = 22
username = 'root'
password = 'youxiYX0'

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client.connect(hostname, port=port, username=username, password=password, timeout=15)

tests = [
    # 天猫价格页面
    ("curl -sL 'https://list.tmall.com/search_product.htm?q=iPhone+15+pro' 2>&1 | grep -i 'price\\|¥\\|元' | head -20", "天猫iPhone价格"),
    # 苏宁全链路
    ("curl -sL 'https://search.suning.com/emall/search?keyword=iPhone15&pg=1&cp=0' 2>&1 | head -200", "苏宁HTML"),
    # 尝试1688的offer页面
    ("curl -sL 'https://m.1688.com/offers/list.html?keywords=iPhone15' 2>&1 | head -50", "1688 mobile"),
]

for cmd, name in tests:
    print(f"\n=== {name} ===")
    stdin, stdout, stderr = client.exec_command(cmd, timeout=25)
    out = stdout.read().decode('utf-8', errors='replace')
    print(out[:1000] if out else "(empty)")
    err = stderr.read().decode('utf-8', errors='replace')
    if err:
        print("ERR:", err[:200])

client.close()
