#!/usr/bin/env python3
"""测试服务器网络连通性"""
import paramiko
import sys

hostname = '156.238.242.16'
port = 22
username = 'root'
password = 'youxiYX0'

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

try:
    client.connect(hostname, port=port, username=username, password=password, timeout=15)
    
    tests = [
        ('curl -I -m 5 https://www.jd.com/', 'JD.com'),
        ('curl -I -m 5 https://p.3.cn/', 'JD Price API'),
        ('curl -I -m 5 https://search.zdm.com/', 'ZDM'),
        ('curl -I -m 5 https://www.1688.com/', '1688'),
        ('curl -I -m 5 https://www.google.com/', 'Google'),
        ('curl -I -m 5 https://api.telegram.org/', 'Telegram API'),
        ('ping -c 3 www.jd.com 2>&1 || echo "ping failed"', 'Ping JD'),
        ('curl -I -m 5 https://m.smzdm.com/', 'ZDM Mobile'),
    ]
    
    for cmd, name in tests:
        stdin, stdout, stderr = client.exec_command(cmd)
        out = stdout.read().decode('utf-8', errors='replace')
        err = stderr.read().decode('utf-8', errors='replace')
        print(f"\n=== {name} ===")
        print(out[:300] if out else "(no output)")
        if err:
            print(err[:200])
    
    client.close()
    
except Exception as e:
    print(f"Error: {e}", file=sys.stderr)
    import traceback
    traceback.print_exc()
    sys.exit(1)
