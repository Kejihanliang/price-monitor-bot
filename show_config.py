#!/usr/bin/env python3
import json, sys
sys.stdout.reconfigure(encoding='utf-8')

with open(r'C:\Users\Administrator\openclaw\bt-project\config.json', 'r', encoding='utf-8', errors='replace') as f:
    c = json.load(f)
print('TG Token:', c.get('telegram_bot_token',''))
print('TG ChatID:', c.get('telegram_chat_id',''))
print('Items:', len(c.get('items',[])))
for item in c.get('items',[]):
    print('  -', item.get('name',''), '| enabled=', item.get('enabled',''), '| last_price=', item.get('last_price',''))
