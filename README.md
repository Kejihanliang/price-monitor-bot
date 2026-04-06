# 📊 价格监控 Bot

> 7×24 小时自动监控商品价格，降价时通过 Telegram 即时推送通知。支持京东、淘宝、天猫、苏宁、拼多多等多平台。

**网站**: https://bot.paidwork.cc  
**Telegram Bot**: @your_bot

---

## 🚀 功能特性

- ✅ **多平台价格监控** - 京东、天猫、苏宁、拼多多等
- 🔔 **Telegram 即时推送** - 价格变化第一时间通知
- ⏰ **自动定时检查** - 每30分钟自动运行
- 📊 **历史价格记录** - 记录每次检查的价格
- 💰 **订阅收费模式** - ¥99/月，¥899/年

---

## 💳 价格

| 套餐 | 价格 | 说明 |
|------|------|------|
| 月卡 | ¥99/月 | 30天完整访问 |
| 年卡 | ¥899/年 | 365天，相当于¥75/月 |

**支付方式**: USDT (TRC20)

**收款地址**: `TWQrpsD54JH8TGYHcqNBfvVCWxxYNuqn5Z`

---

## 🤖 Bot 命令

```
/start - 显示欢迎信息
/subscribe - 订阅服务
/unsubscribe - 取消订阅
/status - 查看订阅状态
/price - 价格说明
/products - 查看监控商品
/addproduct <链接> - 添加监控商品
```

---

## 🛠 部署

### 服务器要求
- Linux (CentOS 7+ / Ubuntu 18+)
- Python 3.6+
- 网络可访问京东/淘宝等电商平台

### 安装

```bash
# 克隆项目
git clone https://github.com/Kejihanliang/price-monitor-bot.git
cd price-monitor-bot

# 安装依赖
pip install requests

# 配置
cp config.json.example config.json
# 编辑 config.json 填入你的 Telegram Bot Token

# 运行
python price_monitor_bot.py
```

### Cron 定时任务

```bash
*/30 * * * * cd /path/to/price-monitor-bot && /usr/bin/python3 price_monitor_bot.py >> bot.log 2>&1
```

---

## 📁 项目结构

```
bot.paidwork.cc/
├── price_monitor_bot.py   # 价格监控主程序
├── deals_bot.py           # 优惠聚合程序
├── subscribe_bot.py       # 订阅管理Bot
├── bot_web.py            # Web状态页面
├── config.json           # 配置文件
└── deals_config.json    # 优惠聚合配置
```

---

## 🔒 配置文件说明

`config.json`:
```json
{
  "items": [
    {
      "name": "商品名称",
      "url": "https://item.jd.com/100012043.html",
      "type": "price",
      "last_hash": "",
      "last_price": null,
      "enabled": true
    }
  ],
  "telegram_bot_token": "YOUR_BOT_TOKEN",
  "telegram_chat_id": "YOUR_CHAT_ID"
}
```

---

## 📈 商业计划

### 目标用户
- 🛒 购物达人 - 等待降价再出手
- 💰 黄牛党 - 监控限量商品价格波动
- 📦 代购商 - 追踪进货成本

### 变现计划
- 月卡 ¥99 → 年卡 ¥899
- 目标：6个月内 20-30 付费订阅用户
- 月收入目标：¥2,000 - ¥3,000

---

## 🤝 联系方式

- **Telegram**: @your_admin_bot
- **收款**: USDT TRC20 `TWQrpsD54JH8TGYHcqNBfvVCWxxYNuqn5Z`

---

## 📄 许可证

MIT License
