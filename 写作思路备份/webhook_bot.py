"""
企业微信群机器人 Webhook 完整功能测试
"""

import requests
import hashlib
import base64
import json
from pathlib import Path

# Webhook 地址
WEBHOOK_URL = "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=e5d94b85-3964-4be5-84eb-121b0ea600a7"
UPLOAD_URL = "https://qyapi.weixin.qq.com/cgi-bin/webhook/upload_media?key=e5d94b85-3964-4be5-84eb-121b0ea600a7&type=file"


def send_request(data: dict) -> dict:
    """发送请求并返回结果"""
    resp = requests.post(WEBHOOK_URL, json=data)
    result = resp.json()
    print(f"响应: {json.dumps(result, ensure_ascii=False)}")
    return result


# ==================== 1. 文本消息 ====================
def send_text(content: str, mentioned_list: list = None, mentioned_mobile_list: list = None):
    """
    发送文本消息
    
    Args:
        content: 文本内容，最长 2048 字节
        mentioned_list: @成员的 userid 列表，@all 表示所有人
        mentioned_mobile_list: @成员的手机号列表
    """
    print("\n===== 发送文本消息 =====")
    data = {
        "msgtype": "text",
        "text": {"content": content}
    }
    if mentioned_list:
        data["text"]["mentioned_list"] = mentioned_list
    if mentioned_mobile_list:
        data["text"]["mentioned_mobile_list"] = mentioned_mobile_list
    return send_request(data)


# ==================== 2. Markdown 消息 ====================
def send_markdown(content: str):
    """
    发送 Markdown 消息
    
    支持的语法:
    - 标题: # ## ###
    - 加粗: **text**
    - 链接: [text](url)
    - 引用: > 引用内容
    - 字体颜色: <font color="info">绿色</font> <font color="warning">橙色</font> <font color="comment">灰色</font>
    """
    print("\n===== 发送 Markdown 消息 =====")
    data = {
        "msgtype": "markdown",
        "markdown": {"content": content}
    }
    return send_request(data)


# ==================== 3. 图片消息 ====================
def send_image(image_path: str):
    """
    发送图片消息
    
    Args:
        image_path: 图片文件路径，支持 JPG/PNG，最大 2MB
    """
    print("\n===== 发送图片消息 =====")
    with open(image_path, "rb") as f:
        image_data = f.read()
    
    data = {
        "msgtype": "image",
        "image": {
            "base64": base64.b64encode(image_data).decode(),
            "md5": hashlib.md5(image_data).hexdigest()
        }
    }
    return send_request(data)


def send_image_from_url(image_url: str):
    """
    从 URL 下载图片并发送
    
    Args:
        image_url: 图片 URL
    """
    print("\n===== 从 URL 发送图片 =====")
    resp = requests.get(image_url)
    image_data = resp.content
    
    data = {
        "msgtype": "image",
        "image": {
            "base64": base64.b64encode(image_data).decode(),
            "md5": hashlib.md5(image_data).hexdigest()
        }
    }
    return send_request(data)


# ==================== 4. 图文消息 ====================
def send_news(articles: list):
    """
    发送图文消息
    
    Args:
        articles: 图文列表，最多 8 条
            - title: 标题（必填）
            - url: 跳转链接（必填）
            - description: 描述（选填）
            - picurl: 图片链接（选填）
    """
    print("\n===== 发送图文消息 =====")
    data = {
        "msgtype": "news",
        "news": {"articles": articles}
    }
    return send_request(data)


# ==================== 5. 文件消息 ====================
def upload_file(file_path: str) -> str:
    """
    上传文件，返回 media_id
    
    Args:
        file_path: 文件路径，最大 20MB
    """
    print("\n===== 上传文件 =====")
    with open(file_path, "rb") as f:
        files = {"media": (Path(file_path).name, f)}
        resp = requests.post(UPLOAD_URL, files=files)
    
    result = resp.json()
    print(f"上传结果: {json.dumps(result, ensure_ascii=False)}")
    
    if result.get("errcode") == 0:
        return result["media_id"]
    return None


def send_file(media_id: str):
    """
    发送文件消息
    
    Args:
        media_id: 上传文件后获取的 media_id
    """
    print("\n===== 发送文件消息 =====")
    data = {
        "msgtype": "file",
        "file": {"media_id": media_id}
    }
    return send_request(data)


# ==================== 6. 模板卡片消息 ====================
def send_text_notice_card(
    main_title: str,
    main_desc: str = "",
    emphasis_title: str = None,
    emphasis_desc: str = None,
    sub_title: str = None,
    horizontal_list: list = None,
    jump_list: list = None,
    card_action_url: str = None
):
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
    print("\n===== 发送文本通知卡片 =====")
    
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
        card["card_action"] = {
            "type": 1,
            "url": card_action_url
        }
    
    data = {
        "msgtype": "template_card",
        "template_card": card
    }
    return send_request(data)


def send_news_notice_card(
    main_title: str,
    main_desc: str = "",
    image_url: str = None,
    vertical_list: list = None,
    horizontal_list: list = None,
    jump_list: list = None,
    card_action_url: str = None
):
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
    print("\n===== 发送图文展示卡片 =====")
    
    card = {
        "card_type": "news_notice",
        "main_title": {
            "title": main_title,
            "desc": main_desc
        }
    }
    
    if image_url:
        card["card_image"] = {
            "url": image_url,
            "aspect_ratio": 1.3
        }
    
    if vertical_list:
        card["vertical_content_list"] = vertical_list
    
    if horizontal_list:
        card["horizontal_content_list"] = horizontal_list
    
    if jump_list:
        card["jump_list"] = jump_list
    
    if card_action_url:
        card["card_action"] = {
            "type": 1,
            "url": card_action_url
        }
    
    data = {
        "msgtype": "template_card",
        "template_card": card
    }
    return send_request(data)


# ==================== 测试函数 ====================
def test_all():
    """测试所有消息类型"""
    
    print("\n" + "=" * 50)
    print("开始测试企业微信群机器人所有功能")
    print("=" * 50)
    
    # 1. 测试文本消息
    send_text("🤖 机器人测试消息 - 文本")
    
    # 2. 测试 @所有人
    send_text("📢 这是一条 @所有人 的测试消息", mentioned_list=["@all"])
    
    # 3. 测试 Markdown
    send_markdown("""# 📊 项目构建通知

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

[点击查看详情](https://work.weixin.qq.com)""")
    
    # 4. 测试图文消息
    send_news([
        {
            "title": "🎉 企业微信机器人测试",
            "description": "这是一条图文消息测试，点击可跳转到企业微信官网",
            "url": "https://work.weixin.qq.com",
            "picurl": "https://wwcdn.weixin.qq.com/node/wework/images/202103261813.png"
        }
    ])
    
    # 5. 测试文本通知卡片
    send_text_notice_card(
        main_title="📋 审批通知",
        main_desc="您有一条待处理的审批",
        emphasis_title="3",
        emphasis_desc="待审批数量",
        sub_title="请及时处理，避免影响业务流程",
        horizontal_list=[
            {"keyname": "申请人", "value": "张三"},
            {"keyname": "申请类型", "value": "请假申请"},
            {"keyname": "申请时间", "value": "2024-12-06 12:00"}
        ],
        jump_list=[
            {"type": 1, "url": "https://work.weixin.qq.com", "title": "查看详情"}
        ],
        card_action_url="https://work.weixin.qq.com"
    )
    
    # 6. 测试图文展示卡片
    send_news_notice_card(
        main_title="🚀 新版本发布",
        main_desc="v2.0.0 正式上线",
        image_url="https://wwcdn.weixin.qq.com/node/wework/images/202103261813.png",
        vertical_list=[
            {"title": "新功能", "desc": "支持 Markdown 消息格式"},
            {"title": "优化", "desc": "提升消息发送速度"}
        ],
        horizontal_list=[
            {"keyname": "版本号", "value": "v2.0.0"},
            {"keyname": "发布时间", "value": "2024-12-06"}
        ],
        jump_list=[
            {"type": 1, "url": "https://work.weixin.qq.com", "title": "立即更新"}
        ],
        card_action_url="https://work.weixin.qq.com"
    )
    
    print("\n" + "=" * 50)
    print("✅ 所有测试完成！")
    print("=" * 50)


def test_text():
    """只测试文本消息"""
    send_text("🤖 Hello! 这是一条测试消息")


def test_markdown():
    """只测试 Markdown 消息"""
    send_markdown("""# 测试标题

> 这是引用

**加粗文字** 和 普通文字

- 列表项 1
- 列表项 2

<font color="info">绿色文字</font>
<font color="warning">橙色文字</font>
<font color="comment">灰色文字</font>

[链接文字](https://work.weixin.qq.com)""")


def test_image():
    """测试发送网络图片"""
    send_image_from_url("https://wwcdn.weixin.qq.com/node/wework/images/202103261813.png")


def test_news():
    """测试图文消息"""
    send_news([
        {
            "title": "图文消息标题",
            "description": "图文消息描述",
            "url": "https://work.weixin.qq.com",
            "picurl": "https://wwcdn.weixin.qq.com/node/wework/images/202103261813.png"
        },
        {
            "title": "第二条图文",
            "description": "支持多条图文",
            "url": "https://work.weixin.qq.com",
            "picurl": "https://wwcdn.weixin.qq.com/node/wework/images/202103261813.png"
        }
    ])


def test_card():
    """测试模板卡片"""
    send_text_notice_card(
        main_title="卡片标题",
        main_desc="卡片描述",
        emphasis_title="100",
        emphasis_desc="关键数据",
        horizontal_list=[
            {"keyname": "字段1", "value": "值1"},
            {"keyname": "字段2", "value": "值2"}
        ],
        card_action_url="https://work.weixin.qq.com"
    )


# ==================== 主程序 ====================
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        if cmd == "all":
            test_all()
        elif cmd == "text":
            test_text()
        elif cmd == "markdown":
            test_markdown()
        elif cmd == "image":
            test_image()
        elif cmd == "news":
            test_news()
        elif cmd == "card":
            test_card()
        else:
            print(f"未知命令: {cmd}")
            print("可用命令: all, text, markdown, image, news, card")
    else:
        # 默认运行所有测试
        test_all()
