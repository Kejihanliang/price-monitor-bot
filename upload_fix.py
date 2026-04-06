#!/usr/bin/env python3
"""上传修复后的Bot文件到服务器"""
import paramiko
import sys
import os

hostname = '156.238.242.16'
port = 22
username = 'root'
password = 'youxiYX0'

local_dir = r'C:\Users\Administrator\openclaw\bt-project'
remote_dir = '/www/wwwroot/bot.paidwork.cc'

files_to_upload = [
    'price_monitor_bot_v2.py',
]

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

try:
    client.connect(hostname, port=port, username=username, password=password, timeout=15)
    print("Connected!")
    
    sftp = client.open_sftp()
    
    for filename in files_to_upload:
        local_path = os.path.join(local_dir, filename)
        remote_path = os.path.join(remote_dir, filename.replace('_v2', ''))  # Remove _v2 suffix
        
        # Upload the file
        sftp.put(local_path, remote_path)
        print(f"Uploaded: {filename} -> {remote_path}")
        
        # Make it executable
        sftp.chmod(remote_path, 0o755)
        print(f"Set executable: {remote_path}")
    
    sftp.close()
    
    # Verify the upload
    stdin, stdout, stderr = client.exec_command(f'ls -la {remote_dir}/price_monitor_bot*.py')
    print("\nVerification:")
    print(stdout.read().decode('utf-8', errors='replace'))
    
    # Show the new version
    stdin, stdout, stderr = client.exec_command(f'head -20 {remote_dir}/price_monitor_bot.py')
    print("\nNew file head:")
    print(stdout.read().decode('utf-8', errors='replace'))
    
    client.close()
    print("\nDone!")
except Exception as e:
    print(f"Error: {e}", file=sys.stderr)
    import traceback
    traceback.print_exc()
    sys.exit(1)
