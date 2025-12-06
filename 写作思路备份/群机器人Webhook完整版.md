# 企业微信群机器人 Webhook 开发指南

> ✅ 本文档所有接口均已测试通过（2024-12-06）

## 概述

群机器人是企业微信群内的自动化消息推送工具，适合用于：
- 告警通知
- 定时提醒
- CI/CD 构建通知
- 数据报表推送

**优点：** 无需 access_token，直接用 Webhook URL 推送，简单快捷。

---

## 快速开始

### 1. 获取 Webhook 地址

1. 在企业微信群聊中，点击右上角 `...` → `添加群机器人`
2. 创建机器人后，复制 Webhook 地址

```
https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=YOUR_KEY
```

### 2. 接口地址

| 接口 | 地址 |
|------|------|
| 发送消息 | `https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=KEY` |
| 上传文件 | `https://qyapi.weixin.qq.com/cgi-bin/webhook/upload_media?key=KEY&type=file` |

---

## 消息类型

### 1. 文本消息 ✅

最基础的消息类型，支持 @成员。

**请求示例：**
```json
{
  "msgtype": "text",
  "text": {
    "content": "Hello World",
    "mentioned_list": ["userid1", "userid2", "@all"],
    "mentioned_mobile_list": ["13800138000", "@all"]
  }
}
```

**参数说明：**

| 参数 | 必填 | 说明 |
|------|------|------|
| content | 是 | 文本内容，最长 2048 字节，支持换行符 `\n` |
| mentioned_list | 否 | @成员的 userid 列表，`@all` 表示所有人 |
| mentioned_mobile_list | 否 | @成员的手机号列表，`@all` 表示所有人 |

**curl 示例：**
```bash
curl 'https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=YOUR_KEY' \
  -H 'Content-Type: application/json' \
  -d '{"msgtype": "text", "text": {"content": "Hello World"}}'
```

---

### 2. Markdown 消息 ✅

支持丰富的格式化文本，适合构建通知、报表等场景。

**请求示例：**
```json
{
  "msgtype": "markdown",
  "markdown": {
    "content": "# 项目构建通知\n> 状态：<font color=\"info\">成功</font>\n\n**分支：** master\n**提交者：** 张三\n**耗时：** 2分30秒"
  }
}
```

**支持的 Markdown 语法：**

| 语法 | 示例 | 效果 |
|------|------|------|
| 标题 | `# 一级` `## 二级` `### 三级` | 标题文字 |
| 加粗 | `**text**` | **text** |
| 链接 | `[text](url)` | 可点击链接 |
| 引用 | `> 引用内容` | 引用块 |
| 绿色字体 | `<font color="info">文字</font>` | 绿色 |
| 橙色字体 | `<font color="warning">文字</font>` | 橙色 |
| 灰色字体 | `<font color="comment">文字</font>` | 灰色 |

**实际测试效果：**
```markdown
# 📊 项目构建通知

> 构建状态：<font color="info">成功</font>

**项目名称：** 企业微信机器人
**分支：** master
**提交者：** 开发者
**构建耗时：** 2分30秒

---

### 变更内容
1. 新增消息推送功能
2. 优化图片上传逻辑
3. 修复已知问题

[点击查看详情](https://work.weixin.qq.com)
```

---

### 3. 图片消息 ✅

发送图片需要将图片转为 Base64 编码，并计算 MD5 值。

**请求示例：**
```json
{
  "msgtype": "image",
  "image": {
    "base64": "图片的Base64编码（不含前缀）",
    "md5": "图片的MD5值"
  }
}
```

**参数说明：**

| 参数 | 必填 | 说明 |
|------|------|------|
| base64 | 是 | 图片 Base64 编码，**不含** `data:image/png;base64,` 前缀 |
| md5 | 是 | 图片内容的 MD5 哈希值（32位小写） |

**图片限制：**
- 最大 2MB
- 支持 JPG、PNG 格式

**Python 示例：**
```python
import base64
import hashlib

with open("image.png", "rb") as f:
    image_data = f.read()

payload = {
    "msgtype": "image",
    "image": {
        "base64": base64.b64encode(image_data).decode(),
        "md5": hashlib.md5(image_data).hexdigest()
    }
}
```

**从 URL 发送图片：**
```python
import requests
import base64
import hashlib

# 下载图片
resp = requests.get("https://example.com/image.png")
image_data = resp.content

payload = {
    "msgtype": "image",
    "image": {
        "base64": base64.b64encode(image_data).decode(),
        "md5": hashlib.md5(image_data).hexdigest()
    }
}
```

---

### 4. 图文消息 ✅

带图片和链接的卡片消息，适合新闻、公告等场景。

**请求示例：**
```json
{
  "msgtype": "news",
  "news": {
    "articles": [
      {
        "title": "🎉 企业微信机器人测试",
        "description": "这是一条图文消息测试，点击可跳转到企业微信官网",
        "url": "https://work.weixin.qq.com",
        "picurl": "https://wwcdn.weixin.qq.com/node/wework/images/202103261813.png"
      }
    ]
  }
}
```

**参数说明：**

| 参数 | 必填 | 说明 |
|------|------|------|
| title | 是 | 标题，不超过 128 字节 |
| description | 否 | 描述，不超过 512 字节 |
| url | 是 | 点击跳转链接 |
| picurl | 否 | 图片链接，支持 JPG/PNG，建议 1068x455 |

**限制：** 最多 8 条图文

**多条图文示例：**
```json
{
  "msgtype": "news",
  "news": {
    "articles": [
      {
        "title": "图文消息标题1",
        "description": "图文消息描述1",
        "url": "https://work.weixin.qq.com",
        "picurl": "https://example.com/image1.png"
      },
      {
        "title": "图文消息标题2",
        "description": "图文消息描述2",
        "url": "https://work.weixin.qq.com",
        "picurl": "https://example.com/image2.png"
      }
    ]
  }
}
```

---

### 5. 文件消息 ✅

发送文件需要先上传获取 `media_id`，再发送消息。

#### Step 1: 上传文件

**接口地址：**
```
POST https://qyapi.weixin.qq.com/cgi-bin/webhook/upload_media?key=YOUR_KEY&type=file
```

**curl 示例：**
```bash
curl 'https://qyapi.weixin.qq.com/cgi-bin/webhook/upload_media?key=YOUR_KEY&type=file' \
  -F media=@/path/to/file.zip
```

**返回示例：**
```json
{
  "errcode": 0,
  "errmsg": "ok",
  "type": "file",
  "media_id": "3WQrTRvOMvW9LBNVAj2X3f6s6NV9x4UJTmGAmFm99GiieII1Um3NTihktEfaoBbBa",
  "created_at": "1764996688"
}
```

**文件限制：**
- 最大 20MB
- 文件名不能含有 `\` 和 `:`

#### Step 2: 发送文件

**请求示例：**
```json
{
  "msgtype": "file",
  "file": {
    "media_id": "3WQrTRvOMvW9LBNVAj2X3f6s6NV9x4UJTmGAmFm99GiieII1Um3NTihktEfaoBbBa"
  }
}
```

**Python 完整示例：**
```python
import requests

WEBHOOK_KEY = "YOUR_KEY"
UPLOAD_URL = f"https://qyapi.weixin.qq.com/cgi-bin/webhook/upload_media?key={WEBHOOK_KEY}&type=file"
SEND_URL = f"https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key={WEBHOOK_KEY}"

def send_file(file_path: str):
    # 1. 上传文件
    with open(file_path, "rb") as f:
        files = {"media": (file_path.split("/")[-1], f)}
        resp = requests.post(UPLOAD_URL, files=files)
    
    result = resp.json()
    if result.get("errcode") != 0:
        raise Exception(f"上传失败: {result}")
    
    media_id = result["media_id"]
    
    # 2. 发送文件
    payload = {
        "msgtype": "file",
        "file": {"media_id": media_id}
    }
    return requests.post(SEND_URL, json=payload).json()

# 使用
send_file("report.pdf")
send_file("data.zip")
```

**支持的文件类型（已测试）：**
- ✅ `.txt` 文本文件
- ✅ `.json` JSON 文件
- ✅ `.zip` 压缩包
- ✅ `.pdf` PDF 文档
- ✅ `.xlsx` Excel 文件
- ✅ `.docx` Word 文档

---

### 6. 文本通知模板卡片 ✅

精美的卡片样式，适合审批通知、数据展示等场景。

**请求示例：**
```json
{
  "msgtype": "template_card",
  "template_card": {
    "card_type": "text_notice",
    "main_title": {
      "title": "📋 审批通知",
      "desc": "您有一条待处理的审批"
    },
    "emphasis_content": {
      "title": "3",
      "desc": "待审批数量"
    },
    "sub_title_text": "请及时处理，避免影响业务流程",
    "horizontal_content_list": [
      {"keyname": "申请人", "value": "张三"},
      {"keyname": "申请类型", "value": "请假申请"},
      {"keyname": "申请时间", "value": "2024-12-06 12:00"}
    ],
    "jump_list": [
      {"type": 1, "url": "https://work.weixin.qq.com", "title": "查看详情"}
    ],
    "card_action": {
      "type": 1,
      "url": "https://work.weixin.qq.com"
    }
  }
}
```

**参数说明：**

| 参数 | 必填 | 说明 |
|------|------|------|
| card_type | 是 | 固定为 `text_notice` |
| main_title.title | 是 | 主标题，建议不超过 26 字 |
| main_title.desc | 否 | 主标题描述，建议不超过 44 字 |
| emphasis_content.title | 否 | 关键数据（大字显示） |
| emphasis_content.desc | 否 | 关键数据描述 |
| sub_title_text | 否 | 副标题 |
| horizontal_content_list | 否 | 二级标题列表，最多 6 个 |
| jump_list | 否 | 跳转按钮列表，最多 3 个 |
| card_action | 否 | 整个卡片的点击跳转 |

---

### 7. 图文展示模板卡片 ✅

带大图的卡片样式，适合新版本发布、活动通知等场景。

**请求示例：**
```json
{
  "msgtype": "template_card",
  "template_card": {
    "card_type": "news_notice",
    "main_title": {
      "title": "🚀 新版本发布",
      "desc": "v2.0.0 正式上线"
    },
    "card_image": {
      "url": "https://wwcdn.weixin.qq.com/node/wework/images/202103261813.png",
      "aspect_ratio": 1.3
    },
    "vertical_content_list": [
      {"title": "新功能", "desc": "支持 Markdown 消息格式"},
      {"title": "优化", "desc": "提升消息发送速度"}
    ],
    "horizontal_content_list": [
      {"keyname": "版本号", "value": "v2.0.0"},
      {"keyname": "发布时间", "value": "2024-12-06"}
    ],
    "jump_list": [
      {"type": 1, "url": "https://work.weixin.qq.com", "title": "立即更新"}
    ],
    "card_action": {
      "type": 1,
      "url": "https://work.weixin.qq.com"
    }
  }
}
```

**参数说明：**

| 参数 | 必填 | 说明 |
|------|------|------|
| card_type | 是 | 固定为 `news_notice` |
| card_image.url | 否 | 图片链接 |
| card_image.aspect_ratio | 否 | 图片宽高比，默认 1.3 |
| vertical_content_list | 否 | 垂直内容列表，最多 4 个 |

---

## 完整 Python SDK

```python
"""
企业微信群机器人 Webhook SDK
已测试通过的完整功能封装
"""

import requests
import hashlib
import base64
import json
from pathlib import Path
from typing import List, Dict, Optional


class WeChatWorkWebhook:
    """企业微信群机器人 Webhook"""
    
    def __init__(self, key: str):
        """
        初始化
        
        Args:
            key: Webhook 地址中的 key 参数
        """
        self.key = key
        self.send_url = f"https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key={key}"
        self.upload_url = f"https://qyapi.weixin.qq.com/cgi-bin/webhook/upload_media?key={key}&type=file"
    
    def _post(self, data: dict) -> dict:
        """发送请求"""
        resp = requests.post(self.send_url, json=data)
        return resp.json()
    
    # ==================== 文本消息 ====================
    def send_text(
        self, 
        content: str, 
        mentioned_list: List[str] = None,
        mentioned_mobile_list: List[str] = None
    ) -> dict:
        """
        发送文本消息
        
        Args:
            content: 文本内容，最长 2048 字节
            mentioned_list: @成员的 userid 列表，@all 表示所有人
            mentioned_mobile_list: @成员的手机号列表
        """
        data = {
            "msgtype": "text",
            "text": {"content": content}
        }
        if mentioned_list:
            data["text"]["mentioned_list"] = mentioned_list
        if mentioned_mobile_list:
            data["text"]["mentioned_mobile_list"] = mentioned_mobile_list
        return self._post(data)
    
    # ==================== Markdown 消息 ====================
    def send_markdown(self, content: str) -> dict:
        """
        发送 Markdown 消息
        
        Args:
            content: Markdown 内容
        """
        data = {
            "msgtype": "markdown",
            "markdown": {"content": content}
        }
        return self._post(data)
    
    # ==================== 图片消息 ====================
    def send_image(self, image_path: str) -> dict:
        """
        发送本地图片
        
        Args:
            image_path: 图片文件路径，支持 JPG/PNG，最大 2MB
        """
        with open(image_path, "rb") as f:
            image_data = f.read()
        
        data = {
            "msgtype": "image",
            "image": {
                "base64": base64.b64encode(image_data).decode(),
                "md5": hashlib.md5(image_data).hexdigest()
            }
        }
        return self._post(data)
    
    def send_image_from_url(self, image_url: str) -> dict:
        """
        从 URL 下载图片并发送
        
        Args:
            image_url: 图片 URL
        """
        resp = requests.get(image_url)
        image_data = resp.content
        
        data = {
            "msgtype": "image",
            "image": {
                "base64": base64.b64encode(image_data).decode(),
                "md5": hashlib.md5(image_data).hexdigest()
            }
        }
        return self._post(data)
    
    def send_image_from_bytes(self, image_data: bytes) -> dict:
        """
        发送图片字节数据
        
        Args:
            image_data: 图片二进制数据
        """
        data = {
            "msgtype": "image",
            "image": {
                "base64": base64.b64encode(image_data).decode(),
                "md5": hashlib.md5(image_data).hexdigest()
            }
        }
        return self._post(data)
    
    # ==================== 图文消息 ====================
    def send_news(self, articles: List[Dict]) -> dict:
        """
        发送图文消息
        
        Args:
            articles: 图文列表，最多 8 条
                - title: 标题（必填）
                - url: 跳转链接（必填）
                - description: 描述（选填）
                - picurl: 图片链接（选填）
        """
        data = {
            "msgtype": "news",
            "news": {"articles": articles}
        }
        return self._post(data)
    
    def send_news_single(
        self, 
        title: str, 
        url: str, 
        description: str = "", 
        picurl: str = ""
    ) -> dict:
        """
        发送单条图文消息
        
        Args:
            title: 标题
            url: 跳转链接
            description: 描述
            picurl: 图片链接
        """
        return self.send_news([{
            "title": title,
            "description": description,
            "url": url,
            "picurl": picurl
        }])
    
    # ==================== 文件消息 ====================
    def upload_file(self, file_path: str) -> str:
        """
        上传文件，返回 media_id
        
        Args:
            file_path: 文件路径，最大 20MB
        """
        with open(file_path, "rb") as f:
            files = {"media": (Path(file_path).name, f)}
            resp = requests.post(self.upload_url, files=files)
        
        result = resp.json()
        if result.get("errcode") != 0:
            raise Exception(f"上传文件失败: {result}")
        
        return result["media_id"]
    
    def send_file(self, file_path: str) -> dict:
        """
        发送文件（自动上传）
        
        Args:
            file_path: 文件路径
        """
        media_id = self.upload_file(file_path)
        data = {
            "msgtype": "file",
            "file": {"media_id": media_id}
        }
        return self._post(data)
    
    def send_file_by_media_id(self, media_id: str) -> dict:
        """
        通过 media_id 发送文件
        
        Args:
            media_id: 上传文件后获取的 media_id
        """
        data = {
            "msgtype": "file",
            "file": {"media_id": media_id}
        }
        return self._post(data)
    
    # ==================== 模板卡片消息 ====================
    def send_text_notice_card(
        self,
        main_title: str,
        main_desc: str = "",
        emphasis_title: str = None,
        emphasis_desc: str = None,
        sub_title: str = None,
        horizontal_list: List[Dict] = None,
        jump_list: List[Dict] = None,
        card_action_url: str = None
    ) -> dict:
        """
        发送文本通知模板卡片
        
        Args:
            main_title: 主标题
            main_desc: 主标题描述
            emphasis_title: 关键数据（大字）
            emphasis_desc: 关键数据描述
            sub_title: 副标题
            horizontal_list: 二级标题列表 [{"keyname": "邀请人", "value": "张三"}, ...]
            jump_list: 跳转列表 [{"type": 1, "url": "https://...", "title": "查看详情"}, ...]
            card_action_url: 卡片点击跳转链接
        """
        card = {
            "card_type": "text_notice",
            "main_title": {
                "title": main_title,
                "desc": main_desc
            }
        }
        
        if emphasis_title:
            card["emphasis_content"] = {
                "title": emphasis_title,
                "desc": emphasis_desc or ""
            }
        
        if sub_title:
            card["sub_title_text"] = sub_title
        
        if horizontal_list:
            card["horizontal_content_list"] = horizontal_list
        
        if jump_list:
            card["jump_list"] = jump_list
        
        if card_action_url:
            card["card_action"] = {"type": 1, "url": card_action_url}
        
        return self._post({"msgtype": "template_card", "template_card": card})
    
    def send_news_notice_card(
        self,
        main_title: str,
        main_desc: str = "",
        image_url: str = None,
        vertical_list: List[Dict] = None,
        horizontal_list: List[Dict] = None,
        jump_list: List[Dict] = None,
        card_action_url: str = None
    ) -> dict:
        """
        发送图文展示模板卡片
        
        Args:
            main_title: 主标题
            main_desc: 主标题描述
            image_url: 图片链接
            vertical_list: 垂直内容列表 [{"title": "标题", "desc": "描述"}, ...]
            horizontal_list: 二级标题列表
            jump_list: 跳转列表
            card_action_url: 卡片点击跳转链接
        """
        card = {
            "card_type": "news_notice",
            "main_title": {
                "title": main_title,
                "desc": main_desc
            }
        }
        
        if image_url:
            card["card_image"] = {"url": image_url, "aspect_ratio": 1.3}
        
        if vertical_list:
            card["vertical_content_list"] = vertical_list
        
        if horizontal_list:
            card["horizontal_content_list"] = horizontal_list
        
        if jump_list:
            card["jump_list"] = jump_list
        
        if card_action_url:
            card["card_action"] = {"type": 1, "url": card_action_url}
        
        return self._post({"msgtype": "template_card", "template_card": card})


# ==================== 使用示例 ====================
if __name__ == "__main__":
    # 初始化
    bot = WeChatWorkWebhook("YOUR_KEY")
    
    # 1. 发送文本
    bot.send_text("Hello World")
    bot.send_text("紧急通知！", mentioned_list=["@all"])
    
    # 2. 发送 Markdown
    bot.send_markdown("""
# 构建通知
> 状态：<font color="info">成功</font>

**分支：** master
**耗时：** 2分30秒
    """)
    
    # 3. 发送图片
    bot.send_image("/path/to/image.png")
    bot.send_image_from_url("https://example.com/image.png")
    
    # 4. 发送图文
    bot.send_news_single(
        title="新版本发布",
        url="https://work.weixin.qq.com",
        description="v2.0.0 正式上线",
        picurl="https://example.com/banner.png"
    )
    
    # 5. 发送文件
    bot.send_file("/path/to/report.pdf")
    
    # 6. 发送卡片
    bot.send_text_notice_card(
        main_title="审批通知",
        main_desc="您有一条待处理的审批",
        emphasis_title="3",
        emphasis_desc="待审批数量",
        horizontal_list=[
            {"keyname": "申请人", "value": "张三"},
            {"keyname": "类型", "value": "请假申请"}
        ],
        card_action_url="https://work.weixin.qq.com"
    )
```

---

## Node.js SDK

```javascript
const axios = require('axios');
const fs = require('fs');
const crypto = require('crypto');
const FormData = require('form-data');
const path = require('path');

class WeChatWorkWebhook {
  constructor(key) {
    this.key = key;
    this.sendUrl = `https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=${key}`;
    this.uploadUrl = `https://qyapi.weixin.qq.com/cgi-bin/webhook/upload_media?key=${key}&type=file`;
  }

  async _post(data) {
    const resp = await axios.post(this.sendUrl, data);
    return resp.data;
  }

  // 发送文本
  async sendText(content, mentionedList = [], mentionedMobileList = []) {
    const data = {
      msgtype: 'text',
      text: { content }
    };
    if (mentionedList.length) data.text.mentioned_list = mentionedList;
    if (mentionedMobileList.length) data.text.mentioned_mobile_list = mentionedMobileList;
    return this._post(data);
  }

  // 发送 Markdown
  async sendMarkdown(content) {
    return this._post({
      msgtype: 'markdown',
      markdown: { content }
    });
  }

  // 发送图片
  async sendImage(imagePath) {
    const imageData = fs.readFileSync(imagePath);
    return this._post({
      msgtype: 'image',
      image: {
        base64: imageData.toString('base64'),
        md5: crypto.createHash('md5').update(imageData).digest('hex')
      }
    });
  }

  // 发送图文
  async sendNews(articles) {
    return this._post({
      msgtype: 'news',
      news: { articles }
    });
  }

  // 上传文件
  async uploadFile(filePath) {
    const form = new FormData();
    form.append('media', fs.createReadStream(filePath), path.basename(filePath));
    
    const resp = await axios.post(this.uploadUrl, form, {
      headers: form.getHeaders()
    });
    
    if (resp.data.errcode !== 0) {
      throw new Error(`上传失败: ${JSON.stringify(resp.data)}`);
    }
    return resp.data.media_id;
  }

  // 发送文件
  async sendFile(filePath) {
    const mediaId = await this.uploadFile(filePath);
    return this._post({
      msgtype: 'file',
      file: { media_id: mediaId }
    });
  }

  // 发送文本通知卡片
  async sendTextNoticeCard(options) {
    const card = {
      card_type: 'text_notice',
      main_title: {
        title: options.mainTitle,
        desc: options.mainDesc || ''
      }
    };
    
    if (options.emphasisTitle) {
      card.emphasis_content = {
        title: options.emphasisTitle,
        desc: options.emphasisDesc || ''
      };
    }
    if (options.subTitle) card.sub_title_text = options.subTitle;
    if (options.horizontalList) card.horizontal_content_list = options.horizontalList;
    if (options.jumpList) card.jump_list = options.jumpList;
    if (options.cardActionUrl) card.card_action = { type: 1, url: options.cardActionUrl };
    
    return this._post({ msgtype: 'template_card', template_card: card });
  }
}

// 使用示例
const bot = new WeChatWorkWebhook('YOUR_KEY');

bot.sendText('Hello World');
bot.sendMarkdown('# 标题\n**加粗**');
bot.sendImage('/path/to/image.png');
bot.sendFile('/path/to/file.zip');
```

---

## 频率限制

| 限制项 | 限制值 |
|--------|--------|
| 消息发送频率 | 20 条/分钟/机器人 |
| 文件上传大小 | 20 MB |
| 图片上传大小 | 2 MB |

---

## 错误码

| errcode | 说明 | 解决方案 |
|---------|------|----------|
| 0 | 成功 | - |
| 93000 | Webhook URL 不合法或机器人已被删除 | 检查 key 是否正确 |
| 93004 | 机器人被停用 | 在群设置中启用机器人 |
| 93008 | 不在群里或群已解散 | 确认机器人还在群中 |
| 45033 | 消息发送频率超限 | 降低发送频率 |

---

## 常见问题

### Q: 如何获取文件的公网链接？

群机器人不支持获取文件公网链接。如需公网链接，建议使用第三方对象存储（如阿里云 OSS、腾讯云 COS）。

### Q: 图片发送失败？

1. 检查图片大小是否超过 2MB
2. 确认 Base64 编码不含 `data:image/png;base64,` 前缀
3. 确认 MD5 值计算正确（32位小写）

### Q: 如何 @指定成员？

使用 `mentioned_list` 传入成员的 userid，或使用 `mentioned_mobile_list` 传入手机号。`@all` 表示所有人。

### Q: media_id 有效期多久？

上传文件返回的 media_id 有效期为 3 天。
