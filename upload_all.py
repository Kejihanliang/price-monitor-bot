#!/usr/bin/env python3
"""上传所有修复后的Bot文件到服务器"""
import paramiko
import sys
import os

hostname = '156.238.242.16'
port = 22
username = 'root'
password = 'youxiYX0'

local_dir = r'C:\Users\Administrator\openclaw\bt-project'
remote_dir = '/www/wwwroot/bot.paidwork.cc'

files_map = {
    'price_monitor_bot_v2.py': 'price_monitor_bot.py',
    'deals_bot_v2.py': 'deals_bot.py',
}

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

try:
    client.connect(hostname, port=port, username=username, password=password, timeout=15)
    print("Connected!")
    
    sftp = client.open_sftp()
    
    for local_name, remote_name in files_map.items():
        local_path = os.path.join(local_dir, local_name)
        remote_path = os.path.join(remote_dir, remote_name)
        
        if not os.path.exists(local_path):
            print(f"File not found: {local_path}")
            continue
        
        # Backup old file
        try:
            sftp.stat(remote_path)
            sftp.rename(remote_path, remote_path + '.bak')
            print(f"Backed up: {remote_path}.bak")
        except:
            print(f"No existing file to backup: {remote_path}")
        
        # Upload new file
        sftp.put(local_path, remote_path)
        print(f"Uploaded: {local_name} -> {remote_path}")
        
        # Make it executable
        sftp.chmod(remote_path, 0o755)
        print(f"Set executable: {remote_path}")
    
    sftp.close()
    
    # Verify files
    stdin, stdout, stderr = client.exec_command(f'ls -la {remote_dir}/*.py')
    print("\nVerification - Python files:")
    print(stdout.read().decode('utf-8', errors='replace'))
    
    # Test run the price bot to verify it works
    print("\nTesting price_monitor_bot...")
    stdin, stdout, stderr = client.exec_command(f'cd {remote_dir} && /usr/bin/python3 price_monitor_bot.py 2>&1')
    out = stdout.read().decode('utf-8', errors='replace')
    err = stderr.read().decode('utf-8', errors='replace')
    print(out[:1000])
    if err:
        print("STDERR:", err[:500])
    
    client.close()
    print("\nAll uploads complete!")
    
except Exception as e:
    print(f"Error: {e}", file=sys.stderr)
    import traceback
    traceback.print_exc()
    sys.exit(1)
