#!/usr/bin/env python3
"""上传v3 Bot到服务器并测试"""
import paramiko
import sys
import os

hostname = '156.238.242.16'
port = 22
username = 'root'
password = 'youxiYX0'

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

try:
    client.connect(hostname, port=port, username=username, password=password, timeout=15)
    
    sftp = client.open_sftp()
    
    # Upload v3
    sftp.put(r'C:\Users\Administrator\openclaw\bt-project\price_monitor_bot_v3.py', 
             '/www/wwwroot/bot.paidwork.cc/price_monitor_bot.py')
    sftp.chmod('/www/wwwroot/bot.paidwork.cc/price_monitor_bot.py', 0o755)
    print("Uploaded price_monitor_bot_v3.py")
    
    sftp.close()
    
    # Test it
    print("\nTesting v3...")
    stdin, stdout, stderr = client.exec_command(
        'cd /www/wwwroot/bot.paidwork.cc && /usr/bin/python3 price_monitor_bot.py 2>&1',
        timeout=60
    )
    out = stdout.read().decode('utf-8', errors='replace')
    err = stderr.read().decode('utf-8', errors='replace')
    print(out[:2000])
    if err:
        print("ERR:", err[:500])
    
    # Check cron config
    print("\nChecking cron...")
    stdin, stdout, stderr = client.exec_command('crontab -l 2>&1')
    print(stdout.read().decode('utf-8', errors='replace'))
    
    client.close()
    print("\nDone!")
    
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
