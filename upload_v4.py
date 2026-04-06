#!/usr/bin/env python3
import paramiko, sys

hostname = '156.238.242.16'
port = 22
username = 'root'
password = 'youxiYX0'

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client.connect(hostname, port=port, username=username, password=password, timeout=15)

sftp = client.open_sftp()
sftp.put(r'C:\Users\Administrator\openclaw\bt-project\price_monitor_bot_v4.py',
         '/www/wwwroot/bot.paidwork.cc/price_monitor_bot.py')
sftp.chmod('/www/wwwroot/bot.paidwork.cc/price_monitor_bot.py', 0o755)
sftp.close()
print("Uploaded v4!")

# Test
stdin, stdout, stderr = client.exec_command(
    'cd /www/wwwroot/bot.paidwork.cc && timeout 90 /usr/bin/python3 price_monitor_bot.py 2>&1',
    timeout=100
)
out = stdout.read().decode('utf-8', errors='replace')
err = stderr.read().decode('utf-8', errors='replace')
print(out[:3000])
if err:
    print("ERR:", err[:500])

client.close()
