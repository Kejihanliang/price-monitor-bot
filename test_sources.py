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
    ("curl -s 'https://s.1688.com/so/search.json?keywords=iPhone15&pageSize=5' | head -50", "1688 search API"),
    ("curl -s 'https://search.suning.com/emall/search?keyword=iPhone15&pg=1&cp=0' | grep -oP 'salePrice[^,}]+' | head -10", "Suning search"),
    ("curl -s 'https://www.vip.com/search.php?q=iPhone15&page=1' | grep -oP 'price[^<]+' | head -10", "Vip search"),
]

for cmd, name in tests:
    print(f"\n=== {name} ===")
    stdin, stdout, stderr = client.exec_command(cmd, timeout=20)
    out = stdout.read().decode('utf-8', errors='replace')
    print(out[:500] if out else "(empty)")
    err = stderr.read().decode('utf-8', errors='replace')
    if err:
        print("ERR:", err[:200])

client.close()
