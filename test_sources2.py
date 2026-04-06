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
    ("curl -sL -m 15 'https://s.1688.com/so/search.json?keywords=iPhone15&pageSize=5' 2>&1 | head -100", "1688 direct"),
    ("curl -sL -m 15 'https://list.tmall.com/search_product.htm?q=iPhone' 2>&1 | head -50", "天猫"),
    ("curl -sL -m 15 'https://suggest.taobao.com/sug?q=iphone' 2>&1 | head -20", "淘宝建议"),
    ("curl -sL -m 15 'https://www.smzdm.com/fenlei/iphone/' 2>&1 | head -50", "什么值得买"),
    ("curl -sL -m 10 'https://p.3.cn/prices/mgets?skuIds=J_100058300000' 2>&1 | head -20", "JD price API (direct)"),
    ("curl -sL -m 15 'https://m.jd.com/product/100058300000.html' 2>&1 | head -50", "JD mobile"),
]

for cmd, name in tests:
    print(f"\n=== {name} ===")
    stdin, stdout, stderr = client.exec_command(cmd, timeout=30)
    out = stdout.read().decode('utf-8', errors='replace')
    print(out[:800] if out else "(empty)")
    err = stderr.read().decode('utf-8', errors='replace')
    if err and 'curl' not in err[:30]:
        print("ERR:", err[:200])

client.close()
