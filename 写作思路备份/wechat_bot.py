"""
企业微信群机器人 SDK
面向对象封装，支持所有消息类型
"""

import os
import requests
import hashlib
import base64
from pathlib import Path
from typing import List, Dict, Optional, Union
from dataclasses import dataclass
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()


@dataclass
class BotResponse:
    """机器人响应"""
    success: bool
    errcode: int
    errmsg: str
    data: dict
    
    @classmethod
    def from_dict(cls, data: dict) -> "BotResponse":
        return cls(
            success=data.get("errcode", -1) == 0,
            errcode=data.get("errcode", -1),
            errmsg=data.get("errmsg", ""),
            data=data
        )
    
    def __bool__(self):
        return self.success


class WeChatBot:
    """
    企业微信群机器人
    
    使用示例:
        bot = WeChatBot()  # 从环境变量读取 key
        bot = WeChatBot(key="your_key")  # 直接传入 key
        
        bot.text("Hello World")
        bot.markdown("# 标题")
        bot.image("path/to/image.png")
    """
    
    BASE_URL = "https://qyapi.weixin.qq.com/cgi-bin/webhook"
    
    def __init__(self, key: str = None):
        """
        初始化机器人
        
        Args:
            key: Webhook key，不传则从环境变量 WECHAT_WEBHOOK_KEY 读取
        """
        self.key = key or os.getenv("WECHAT_WEBHOOK_KEY")
        if not self.key:
            raise ValueError("未配置 Webhook Key，请设置环境变量 WECHAT_WEBHOOK_KEY 或传入 key 参数")
        
        self.send_url = f"{self.BASE_URL}/send?key={self.key}"
        self.upload_url = f"{self.BASE_URL}/upload_media?key={self.key}&type=file"
    
    def _post(self, data: dict) -> BotResponse:
        """发送请求"""
        try:
            resp = requests.post(self.send_url, json=data, timeout=10)
            return BotResponse.from_dict(resp.json())
        except Exception as e:
            return BotResponse(success=False, errcode=-1, errmsg=str(e), data={})
    
    # ==================== 文本消息 ====================
    def text(
        self, 
        content: str, 
        mentioned: List[str] = None,
        mentioned_mobile: List[str] = None,
        at_all: bool = False
    ) -> BotResponse:
        """
        发送文本消息
        
        Args:
            content: 文本内容，最长 2048 字节
            mentioned: @成员的 userid 列表
            mentioned_mobile: @成员的手机号列表
            at_all: 是否 @所有人
            
        Examples:
            bot.text("Hello")
            bot.text("紧急通知", at_all=True)
            bot.text("提醒", mentioned=["zhangsan", "lisi"])
        """
        payload = {
            "msgtype": "text",
            "text": {"content": content}
        }
        
        mention_list = mentioned or []
        if at_all:
            mention_list.append("@all")
        if mention_list:
            payload["text"]["mentioned_list"] = mention_list
            
        if mentioned_mobile:
            payload["text"]["mentioned_mobile_list"] = mentioned_mobile
            
        return self._post(payload)
    
    # ==================== Markdown 消息 ====================
    def markdown(self, content: str) -> BotResponse:
        """
        发送 Markdown 消息
        
        支持的语法:
            - 标题: # ## ###
            - 加粗: **text**
            - 链接: [text](url)
            - 引用: > 内容
            - 颜色: <font color="info|warning|comment">文字</font>
            
        Examples:
            bot.markdown("# 标题\\n**加粗**")
            bot.markdown('''
                # 构建通知
                > 状态：<font color="info">成功</font>
                
                **分支：** master
            ''')
        """
        return self._post({
            "msgtype": "markdown",
            "markdown": {"content": content}
        })
    
    # ==================== 图片消息 ====================
    def image(self, source: Union[str, bytes]) -> BotResponse:
        """
        发送图片
        
        Args:
            source: 图片来源，支持:
                - 本地文件路径
                - 网络 URL (http/https)
                - 图片字节数据
                
        Examples:
            bot.image("/path/to/image.png")
            bot.image("https://example.com/image.png")
            bot.image(image_bytes)
        """
        if isinstance(source, bytes):
            image_data = source
        elif source.startswith(("http://", "https://")):
            resp = requests.get(source, timeout=30)
            resp.raise_for_status()
            image_data = resp.content
        else:
            with open(source, "rb") as f:
                image_data = f.read()
        
        return self._post({
            "msgtype": "image",
            "image": {
                "base64": base64.b64encode(image_data).decode(),
                "md5": hashlib.md5(image_data).hexdigest()
            }
        })
    
    # ==================== 图文消息 ====================
    def news(self, articles: List[Dict]) -> BotResponse:
        """
        发送图文消息
        
        Args:
            articles: 图文列表，最多 8 条
                - title: 标题（必填）
                - url: 跳转链接（必填）
                - description: 描述（选填）
                - picurl: 图片链接（选填）
                
        Examples:
            bot.news([{
                "title": "新闻标题",
                "url": "https://example.com",
                "description": "新闻描述",
                "picurl": "https://example.com/image.png"
            }])
        """
        return self._post({
            "msgtype": "news",
            "news": {"articles": articles}
        })
    
    def news_single(
        self, 
        title: str, 
        url: str, 
        description: str = "", 
        picurl: str = ""
    ) -> BotResponse:
        """
        发送单条图文消息
        
        Args:
            title: 标题
            url: 跳转链接
            description: 描述
            picurl: 图片链接
            
        Examples:
            bot.news_single("标题", "https://example.com")
        """
        return self.news([{
            "title": title,
            "url": url,
            "description": description,
            "picurl": picurl
        }])
    
    # ==================== 文件消息 ====================
    def upload(self, file_path: str) -> str:
        """
        上传文件，返回 media_id
        
        Args:
            file_path: 文件路径，最大 20MB
            
        Returns:
            media_id: 文件 ID，3 天有效
        """
        with open(file_path, "rb") as f:
            files = {"media": (Path(file_path).name, f)}
            resp = requests.post(self.upload_url, files=files, timeout=60)
        
        result = resp.json()
        if result.get("errcode") != 0:
            raise Exception(f"上传失败: {result}")
        
        return result["media_id"]
    
    def file(self, file_path: str) -> BotResponse:
        """
        发送文件（自动上传）
        
        Args:
            file_path: 文件路径
            
        Examples:
            bot.file("/path/to/report.pdf")
            bot.file("/path/to/data.zip")
        """
        media_id = self.upload(file_path)
        return self._post({
            "msgtype": "file",
            "file": {"media_id": media_id}
        })
    
    def file_by_media_id(self, media_id: str) -> BotResponse:
        """通过 media_id 发送文件"""
        return self._post({
            "msgtype": "file",
            "file": {"media_id": media_id}
        })
    
    # ==================== 模板卡片消息 ====================
    def card(
        self,
        title: str,
        desc: str = "",
        emphasis: tuple = None,
        sub_title: str = None,
        fields: List[tuple] = None,
        buttons: List[tuple] = None,
        url: str = None
    ) -> BotResponse:
        """
        发送文本通知卡片
        
        Args:
            title: 主标题
            desc: 主标题描述
            emphasis: 关键数据 (数值, 描述)，如 ("100", "待处理")
            sub_title: 副标题
            fields: 字段列表 [(名称, 值), ...]
            buttons: 按钮列表 [(标题, URL), ...]
            url: 卡片点击跳转链接
            
        Examples:
            bot.card(
                title="审批通知",
                desc="您有待处理的审批",
                emphasis=("3", "待审批"),
                fields=[("申请人", "张三"), ("类型", "请假")],
                buttons=[("查看详情", "https://example.com")],
                url="https://example.com"
            )
        """
        card_data = {
            "card_type": "text_notice",
            "main_title": {"title": title, "desc": desc}
        }
        
        if emphasis:
            card_data["emphasis_content"] = {
                "title": str(emphasis[0]),
                "desc": emphasis[1] if len(emphasis) > 1 else ""
            }
        
        if sub_title:
            card_data["sub_title_text"] = sub_title
        
        if fields:
            card_data["horizontal_content_list"] = [
                {"keyname": k, "value": v} for k, v in fields
            ]
        
        if buttons:
            card_data["jump_list"] = [
                {"type": 1, "title": t, "url": u} for t, u in buttons
            ]
        
        if url:
            card_data["card_action"] = {"type": 1, "url": url}
        
        return self._post({"msgtype": "template_card", "template_card": card_data})
    
    def card_with_image(
        self,
        title: str,
        desc: str = "",
        image_url: str = None,
        items: List[tuple] = None,
        fields: List[tuple] = None,
        buttons: List[tuple] = None,
        url: str = None
    ) -> BotResponse:
        """
        发送图文展示卡片
        
        Args:
            title: 主标题
            desc: 主标题描述
            image_url: 图片链接
            items: 垂直内容列表 [(标题, 描述), ...]
            fields: 字段列表 [(名称, 值), ...]
            buttons: 按钮列表 [(标题, URL), ...]
            url: 卡片点击跳转链接
            
        Examples:
            bot.card_with_image(
                title="新版本发布",
                desc="v2.0.0",
                image_url="https://example.com/banner.png",
                items=[("新功能", "支持 Markdown")],
                buttons=[("立即更新", "https://example.com")]
            )
        """
        card_data = {
            "card_type": "news_notice",
            "main_title": {"title": title, "desc": desc}
        }
        
        if image_url:
            card_data["card_image"] = {"url": image_url, "aspect_ratio": 1.3}
        
        if items:
            card_data["vertical_content_list"] = [
                {"title": t, "desc": d} for t, d in items
            ]
        
        if fields:
            card_data["horizontal_content_list"] = [
                {"keyname": k, "value": v} for k, v in fields
            ]
        
        if buttons:
            card_data["jump_list"] = [
                {"type": 1, "title": t, "url": u} for t, u in buttons
            ]
        
        if url:
            card_data["card_action"] = {"type": 1, "url": url}
        
        return self._post({"msgtype": "template_card", "template_card": card_data})


# ==================== 便捷函数 ====================
_default_bot: WeChatBot = None

def get_bot() -> WeChatBot:
    """获取默认机器人实例"""
    global _default_bot
    if _default_bot is None:
        _default_bot = WeChatBot()
    return _default_bot


def send_text(content: str, **kwargs) -> BotResponse:
    """快捷发送文本"""
    return get_bot().text(content, **kwargs)


def send_markdown(content: str) -> BotResponse:
    """快捷发送 Markdown"""
    return get_bot().markdown(content)


def send_image(source: Union[str, bytes]) -> BotResponse:
    """快捷发送图片"""
    return get_bot().image(source)


def send_file(file_path: str) -> BotResponse:
    """快捷发送文件"""
    return get_bot().file(file_path)


# ==================== 测试 ====================
if __name__ == "__main__":
    # 创建机器人实例
    bot = WeChatBot()
    
    print("=" * 50)
    print("企业微信群机器人测试")
    print("=" * 50)
    
    # 1. 文本消息
    print("\n[1] 发送文本消息...")
    result = bot.text("🤖 机器人 SDK 测试 - 文本消息")
    print(f"结果: {result}")
    
    # 2. @所有人
    print("\n[2] 发送 @所有人...")
    result = bot.text("📢 这是一条测试通知", at_all=True)
    print(f"结果: {result}")
    
    # 3. Markdown
    print("\n[3] 发送 Markdown...")
    result = bot.markdown("""# 📊 SDK 测试报告

> 测试状态：<font color="info">通过</font>

**测试时间：** 2024-12-06
**测试项目：** 企业微信机器人 SDK

---

### 测试结果
- ✅ 文本消息
- ✅ Markdown 消息
- ✅ 图片消息
- ✅ 文件消息
- ✅ 卡片消息

[查看详情](https://work.weixin.qq.com)""")
    print(f"结果: {result}")
    
    # 4. 图文消息
    print("\n[4] 发送图文消息...")
    result = bot.news_single(
        title="🎉 企业微信机器人 SDK",
        url="https://work.weixin.qq.com",
        description="面向对象封装，简单易用",
        picurl="https://wwcdn.weixin.qq.com/node/wework/images/202103261813.png"
    )
    print(f"结果: {result}")
    
    # 5. 文本通知卡片
    print("\n[5] 发送文本通知卡片...")
    result = bot.card(
        title="📋 任务提醒",
        desc="您有待处理的任务",
        emphasis=("5", "待处理任务"),
        sub_title="请及时处理，避免超时",
        fields=[
            ("任务类型", "代码审核"),
            ("截止时间", "2024-12-07 18:00"),
            ("优先级", "高")
        ],
        buttons=[("查看详情", "https://work.weixin.qq.com")],
        url="https://work.weixin.qq.com"
    )
    print(f"结果: {result}")
    
    # 6. 图文展示卡片
    print("\n[6] 发送图文展示卡片...")
    result = bot.card_with_image(
        title="🚀 新版本发布",
        desc="v2.0.0 正式上线",
        image_url="https://wwcdn.weixin.qq.com/node/wework/images/202103261813.png",
        items=[
            ("新功能", "支持模板卡片消息"),
            ("优化", "提升消息发送速度")
        ],
        fields=[
            ("版本号", "v2.0.0"),
            ("发布日期", "2024-12-06")
        ],
        buttons=[("立即更新", "https://work.weixin.qq.com")],
        url="https://work.weixin.qq.com"
    )
    print(f"结果: {result}")
    
    print("\n" + "=" * 50)
    print("✅ 所有测试完成！")
    print("=" * 50)
