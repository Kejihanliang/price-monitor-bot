#!/usr/bin/env python3
"""分析JD页面实际内容"""
import paramiko
import sys

hostname = '156.238.242.16'
port = 22
username = 'root'
password = 'youxiYX0'

cmds = [
    # Check JD page content
    """curl -s -L -m 20 'https://item.jd.com/100058300000.html' | head -100""",
    # Check if there's price data in the page
    """curl -s -L -m 20 'https://item.jd.com/100058300000.html' | grep -i 'price' | head -20""",
    # Check the actual redirect URL
    """curl -s -I -m 10 'https://item.jd.com/100058300000.html' | grep -i 'location'""",
    # Try fetching just the HTML title to confirm content loads
    """curl -s -L -m 20 'https://item.jd.com/100058300000.html' | grep '<title>'""",
]

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

try:
    client.connect(hostname, port=port, username=username, password=password, timeout=15)
    
    for cmd in cmds:
        print(f"\n$ {cmd[:80]}")
        stdin, stdout, stderr = client.exec_command(cmd, timeout=30)
        out = stdout.read().decode('utf-8', errors='replace')
        print(out[:500] if out else "(no output)")
        err = stderr.read().decode('utf-8', errors='replace')
        if err:
            print("ERR:", err[:200])
    
    client.close()
    
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
