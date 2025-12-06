# 企业微信群机器人 SDK

> 简单易用的企业微信群机器人 Python SDK，支持所有消息类型、自动重试、异步发送、消息模板等功能。

## 快速开始

### 1. 安装依赖

```bash
pip install requests python-dotenv
```

### 2. 配置 Webhook Key

在项目目录创建 `.env` 文件：

```env
WECHAT_WEBHOOK_KEY=你的机器人key
```

> **获取 Key：** 企业微信群 → 右上角 `...` → 添加群机器人 → 复制 Webhook 地址中的 key 参数

### 3. 发送第一条消息

```python
from wechat_bot_v2 import WeChatBot

bot = WeChatBot()
bot.text("Hello World!")
```

---

## 基础用法

### 初始化

```python
from wechat_bot_v2 import WeChatBot

# 方式1: 从环境变量读取 key（推荐）
bot = WeChatBot()

# 方式2: 直接传入 key
bot = WeChatBot(key="your-webhook-key")

# 方式3: 自定义配置
bot = WeChatBot(
    max_retries=3,      # 失败重试次数
    retry_delay=1.0,    # 重试间隔(秒)
    timeout=10,         # 请求超时(秒)
    enable_log=True     # 启用日志
)
```

### 文本消息

```python
# 普通文本
bot.text("Hello World")

# @所有人
bot.text("紧急通知！", at_all=True)

# @指定成员（userid）
bot.text("请查收", mentioned=["zhangsan", "lisi"])

# @指定手机号
bot.text("请查收", mentioned_mobile=["13800138000"])
```

### Markdown 消息

```python
bot.markdown("""
# 标题

> 引用文字

**加粗** 和 普通文字

- 列表项 1
- 列表项 2

<font color="info">绿色</font>
<font color="warning">橙色</font>
<font color="comment">灰色</font>

[链接文字](https://example.com)
""")
```

### 图片消息

```python
# 本地图片
bot.image("/path/to/image.png")

# 网络图片
bot.image("https://example.com/image.png")

# 字节数据
bot.image(image_bytes)
```

### 图文消息

```python
# 单条图文
bot.news_single(
    title="文章标题",
    url="https://example.com",
    description="文章描述",
    picurl="https://example.com/cover.png"
)

# 多条图文（最多8条）
bot.news([
    {"title": "标题1", "url": "https://example.com/1"},
    {"title": "标题2", "url": "https://example.com/2"},
])
```

### 文件消息

```python
# 发送文件（自动上传）
bot.file("/path/to/report.pdf")
bot.file("/path/to/data.zip")
```

### 卡片消息

```python
# 文本通知卡片
bot.card(
    title="审批通知",
    desc="您有待处理的审批",
    emphasis=("3", "待审批"),           # 大字显示
    sub_title="请及时处理",
    fields=[                            # 字段列表
        ("申请人", "张三"),
        ("类型", "请假申请"),
        ("时间", "2024-12-06")
    ],
    buttons=[("查看详情", "https://example.com")],
    url="https://example.com"           # 卡片点击跳转
)

# 图文展示卡片
bot.card_with_image(
    title="新版本发布",
    desc="v2.0.0",
    image_url="https://example.com/banner.png",
    items=[                             # 垂直内容
        ("新功能", "支持 Markdown"),
        ("优化", "提升发送速度")
    ],
    fields=[("版本", "v2.0.0")],
    buttons=[("立即更新", "https://example.com")]
)
```

---

## 消息模板

SDK 内置了常用的消息模板，开箱即用。

### 告警通知

```python
bot.alert(
    message="数据库连接超时",
    level="error",              # info/warning/error/critical
    source="订单服务",
    details={
        "主机": "db-master-01",
        "端口": "3306",
        "错误码": "2003"
    },
    at_all=True                 # @所有人
)
```

效果：
```
❌ 告警通知

> 级别：ERROR

告警内容：数据库连接超时
告警时间：2024-12-06 13:00:00
告警来源：订单服务

---
详细信息：
- 主机：db-master-01
- 端口：3306
- 错误码：2003
```

### 构建通知

```python
bot.build_notify(
    project="my-project",
    status="success",           # success/failed/running
    branch="main",
    author="张三",
    commit="修复登录问题",
    duration="2m 30s",
    url="https://ci.example.com/build/123"
)
```

### 部署通知

```python
bot.deploy_notify(
    project="my-project",
    env="production",           # 部署环境
    version="v1.2.0",
    status="success",
    changes=[
        "新增用户管理功能",
        "优化首页加载速度",
        "修复已知问题"
    ],
    url="https://example.com"
)
```

### 任务通知

```python
bot.task_notify(
    title="完成 API 文档编写",
    assignee="张三",
    deadline="2024-12-10 18:00",
    priority="high",            # low/normal/high/urgent
    description="编写完整的接口文档",
    url="https://task.example.com/123"
)
```

### 日报模板

```python
bot.daily_report(
    title="系统运行日报",
    metrics={
        "请求总量": "1,234,567",
        "成功率": "99.9%",
        "平均响应": "23ms",
        "活跃用户": "8,888"
    },
    summary="系统运行稳定",
    trend="较昨日请求量增长 5%"
)
```

---

## 高级功能

### 批量发送

```python
# 同步批量发送（自动控制频率）
results = bot.batch([
    ("text", "消息1"),
    ("text", "消息2", {"at_all": True}),
    ("markdown", "# 标题"),
    ("alert", "告警内容", {"level": "error"}),
], interval=0.5)  # 消息间隔0.5秒

for result in results:
    print(result)
```

### 异步发送

```python
import asyncio

async def main():
    bot = WeChatBot()
    
    # 单条异步发送
    await bot.async_text("异步消息")
    await bot.async_markdown("# 异步 Markdown")
    await bot.async_image("image.png")
    
    # 异步批量发送（并发）
    results = await bot.async_batch([
        ("text", "消息1"),
        ("text", "消息2"),
        ("text", "消息3"),
    ], concurrency=3)

asyncio.run(main())
```

### 重试机制

```python
# 配置重试
bot = WeChatBot(
    max_retries=3,      # 最多重试3次
    retry_delay=1.0     # 每次重试间隔1秒，递增
)

# 发送失败会自动重试
result = bot.text("Hello")
print(result.retries)   # 查看重试次数
```

### 响应处理

```python
result = bot.text("Hello")

# 检查是否成功
if result.success:
    print("发送成功")
else:
    print(f"发送失败: {result.errmsg}")

# 查看详细信息
print(result.errcode)   # 错误码
print(result.errmsg)    # 错误信息
print(result.elapsed)   # 请求耗时(秒)
print(result.retries)   # 重试次数
print(result.data)      # 原始响应数据
```

### 上下文管理器

```python
# 自动清理资源
with WeChatBot() as bot:
    bot.text("Hello")
    bot.markdown("# 标题")

# 异步上下文
async with WeChatBot() as bot:
    await bot.async_text("Hello")
```

---

## 便捷函数

不需要创建实例，直接调用：

```python
from wechat_bot_v2 import send_text, send_markdown, send_image, send_file, send_alert

# 自动使用默认实例
send_text("Hello World")
send_markdown("# 标题")
send_image("image.png")
send_file("report.pdf")
send_alert("服务器告警", level="error")
```

---

## 完整示例

### CI/CD 集成

```python
#!/usr/bin/env python3
"""CI/CD 构建通知脚本"""

import os
import sys
from wechat_bot_v2 import WeChatBot

def notify_build_result():
    bot = WeChatBot()
    
    # 从环境变量获取构建信息
    project = os.getenv("CI_PROJECT_NAME", "Unknown")
    branch = os.getenv("CI_COMMIT_BRANCH", "main")
    author = os.getenv("CI_COMMIT_AUTHOR", "Unknown")
    commit = os.getenv("CI_COMMIT_MESSAGE", "")
    build_url = os.getenv("CI_BUILD_URL", "")
    status = sys.argv[1] if len(sys.argv) > 1 else "success"
    
    bot.build_notify(
        project=project,
        status=status,
        branch=branch,
        author=author,
        commit=commit[:50],  # 截取前50字符
        url=build_url
    )

if __name__ == "__main__":
    notify_build_result()
```

### 定时监控告警

```python
#!/usr/bin/env python3
"""服务器监控告警脚本"""

import psutil
from wechat_bot_v2 import WeChatBot

def check_server():
    bot = WeChatBot()
    
    cpu = psutil.cpu_percent()
    memory = psutil.virtual_memory().percent
    disk = psutil.disk_usage('/').percent
    
    alerts = []
    
    if cpu > 90:
        alerts.append(f"CPU 使用率过高: {cpu}%")
    if memory > 90:
        alerts.append(f"内存使用率过高: {memory}%")
    if disk > 90:
        alerts.append(f"磁盘使用率过高: {disk}%")
    
    if alerts:
        bot.alert(
            message="\n".join(alerts),
            level="critical",
            source="服务器监控",
            details={
                "CPU": f"{cpu}%",
                "内存": f"{memory}%",
                "磁盘": f"{disk}%"
            },
            at_all=True
        )
    else:
        # 每天发送一次正常报告
        bot.daily_report(
            title="服务器状态报告",
            metrics={
                "CPU": f"{cpu}%",
                "内存": f"{memory}%",
                "磁盘": f"{disk}%"
            },
            summary="服务器运行正常"
        )

if __name__ == "__main__":
    check_server()
```

### 数据报表推送

```python
#!/usr/bin/env python3
"""每日数据报表推送"""

from datetime import datetime
from wechat_bot_v2 import WeChatBot

def send_daily_report():
    bot = WeChatBot()
    
    # 假设从数据库获取数据
    data = {
        "订单数": 1234,
        "销售额": "¥123,456",
        "新用户": 567,
        "活跃用户": 8901
    }
    
    bot.daily_report(
        title="电商平台日报",
        metrics=data,
        summary="业务数据正常",
        trend="订单量较昨日增长 12%"
    )

if __name__ == "__main__":
    send_daily_report()
```

---

## API 参考

### WeChatBot 类

| 方法 | 说明 |
|------|------|
| `text(content, mentioned, at_all)` | 发送文本消息 |
| `markdown(content)` | 发送 Markdown 消息 |
| `image(source)` | 发送图片（路径/URL/字节） |
| `news(articles)` | 发送图文消息 |
| `news_single(title, url, ...)` | 发送单条图文 |
| `file(file_path)` | 发送文件 |
| `card(title, ...)` | 发送文本通知卡片 |
| `card_with_image(title, ...)` | 发送图文展示卡片 |
| `alert(message, level, ...)` | 告警模板 |
| `build_notify(project, status, ...)` | 构建通知模板 |
| `deploy_notify(project, env, ...)` | 部署通知模板 |
| `task_notify(title, ...)` | 任务通知模板 |
| `daily_report(title, metrics, ...)` | 日报模板 |
| `batch(messages, interval)` | 批量发送 |
| `async_text(content)` | 异步发送文本 |
| `async_markdown(content)` | 异步发送 Markdown |
| `async_image(source)` | 异步发送图片 |
| `async_batch(messages, concurrency)` | 异步批量发送 |

### BotResponse 类

| 属性 | 类型 | 说明 |
|------|------|------|
| `success` | bool | 是否成功 |
| `errcode` | int | 错误码 |
| `errmsg` | str | 错误信息 |
| `elapsed` | float | 请求耗时(秒) |
| `retries` | int | 重试次数 |
| `data` | dict | 原始响应 |

---

## 常见问题

### Q: 消息发送频率限制？

每个机器人每分钟最多发送 20 条消息。SDK 内置频率控制，超限会自动等待。

### Q: 图片发送失败？

- 检查图片大小是否超过 2MB
- 确认图片格式为 JPG 或 PNG

### Q: 文件发送失败？

- 检查文件大小是否超过 20MB
- 文件名不能包含 `\` 和 `:`

### Q: 如何获取成员的 userid？

在企业微信管理后台 → 通讯录 → 点击成员 → 查看账号

---

## 文件结构

```
企业微信/
├── .env                    # 环境变量配置
├── wechat_bot_v2.py        # SDK 主文件
├── README.md               # 使用教程
└── 群机器人Webhook完整版.md  # API 文档
```

---

## License

MIT
