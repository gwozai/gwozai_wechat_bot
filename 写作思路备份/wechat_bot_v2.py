"""
企业微信群机器人 SDK v2.0
功能完善版：重试机制、日志记录、异步支持、消息模板、批量发送
"""

import os
import time
import asyncio
import logging
import requests
import hashlib
import base64
from pathlib import Path
from typing import List, Dict, Optional, Union, Callable, Any, TypedDict
from dataclasses import dataclass, field
from datetime import datetime
from functools import wraps
from concurrent.futures import ThreadPoolExecutor
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# ==================== 日志配置 ====================
def setup_logger(name: str = "WeChatBot", level: int = logging.INFO) -> logging.Logger:
    """配置日志"""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)-7s | %(message)s",
            datefmt="%H:%M:%S"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    logger.setLevel(level)
    return logger


# ==================== 类型定义 ====================
class ArticleDict(TypedDict, total=False):
    """图文消息结构"""
    title: str
    url: str
    description: str
    picurl: str


class FieldDict(TypedDict):
    """字段结构"""
    keyname: str
    value: str


# ==================== 响应类 ====================
@dataclass
class BotResponse:
    """机器人响应"""
    success: bool
    errcode: int
    errmsg: str
    data: dict
    elapsed: float = 0.0  # 请求耗时(秒)
    retries: int = 0      # 重试次数
    
    @classmethod
    def from_dict(cls, data: dict, elapsed: float = 0, retries: int = 0) -> "BotResponse":
        return cls(
            success=data.get("errcode", -1) == 0,
            errcode=data.get("errcode", -1),
            errmsg=data.get("errmsg", ""),
            data=data,
            elapsed=elapsed,
            retries=retries
        )
    
    @classmethod
    def error(cls, message: str) -> "BotResponse":
        return cls(success=False, errcode=-1, errmsg=message, data={})
    
    def __bool__(self):
        return self.success
    
    def __repr__(self):
        status = "✓" if self.success else "✗"
        return f"[{status}] {self.errmsg} ({self.elapsed:.2f}s)"


# ==================== 装饰器 ====================
def retry(max_retries: int = 3, delay: float = 1.0, backoff: float = 2.0):
    """重试装饰器"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            current_delay = delay
            
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs, _retry_attempt=attempt)
                except Exception as e:
                    last_exception = e
                    if attempt < max_retries:
                        time.sleep(current_delay)
                        current_delay *= backoff
            
            raise last_exception
        return wrapper
    return decorator


# ==================== 主类 ====================
class WeChatBot:
    """
    企业微信群机器人 SDK v2.0
    
    特性:
        - 自动重试机制
        - 日志记录
        - 异步支持
        - 消息模板
        - 批量发送（频率控制）
        - 类型提示完善
    
    使用示例:
        bot = WeChatBot()
        bot.text("Hello World")
        
        # 异步
        await bot.async_text("Hello")
        
        # 模板
        bot.alert("服务器宕机", level="error")
    """
    
    BASE_URL = "https://qyapi.weixin.qq.com/cgi-bin/webhook"
    RATE_LIMIT = 20  # 每分钟最大消息数
    
    def __init__(
        self, 
        key: str = None,
        max_retries: int = 3,
        retry_delay: float = 1.0,
        timeout: int = 10,
        log_level: int = logging.INFO,
        enable_log: bool = True
    ):
        """
        初始化机器人
        
        Args:
            key: Webhook key，不传则从环境变量读取
            max_retries: 最大重试次数
            retry_delay: 重试间隔(秒)
            timeout: 请求超时时间(秒)
            log_level: 日志级别
            enable_log: 是否启用日志
        """
        self.key = key or os.getenv("WECHAT_WEBHOOK_KEY")
        if not self.key:
            raise ValueError("未配置 Webhook Key")
        
        self.send_url = f"{self.BASE_URL}/send?key={self.key}"
        self.upload_url = f"{self.BASE_URL}/upload_media?key={self.key}&type=file"
        
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.timeout = timeout
        
        # 日志
        self.logger = setup_logger(level=log_level) if enable_log else logging.getLogger("null")
        
        # 频率控制
        self._message_times: List[float] = []
        
        # 异步执行器
        self._executor = ThreadPoolExecutor(max_workers=5)
        
        self.logger.info(f"WeChatBot 初始化完成 (retries={max_retries}, timeout={timeout}s)")
    
    # ==================== 核心方法 ====================
    def _post(self, data: dict, _retry_attempt: int = 0) -> BotResponse:
        """发送请求（带重试）"""
        start_time = time.time()
        last_error = None
        
        for attempt in range(_retry_attempt, self.max_retries + 1):
            try:
                # 频率控制
                self._check_rate_limit()
                
                resp = requests.post(self.send_url, json=data, timeout=self.timeout)
                elapsed = time.time() - start_time
                result = BotResponse.from_dict(resp.json(), elapsed=elapsed, retries=attempt)
                
                if result.success:
                    self.logger.info(f"发送成功: {data.get('msgtype')} {result}")
                    return result
                else:
                    self.logger.warning(f"发送失败: {result.errmsg}")
                    if attempt < self.max_retries:
                        time.sleep(self.retry_delay * (attempt + 1))
                    last_error = result
                    
            except requests.exceptions.Timeout:
                self.logger.warning(f"请求超时 (attempt {attempt + 1}/{self.max_retries + 1})")
                last_error = BotResponse.error("请求超时")
                if attempt < self.max_retries:
                    time.sleep(self.retry_delay * (attempt + 1))
                    
            except Exception as e:
                self.logger.error(f"请求异常: {e}")
                last_error = BotResponse.error(str(e))
                if attempt < self.max_retries:
                    time.sleep(self.retry_delay * (attempt + 1))
        
        return last_error or BotResponse.error("未知错误")
    
    def _check_rate_limit(self):
        """检查频率限制"""
        now = time.time()
        # 清理 60 秒前的记录
        self._message_times = [t for t in self._message_times if now - t < 60]
        
        if len(self._message_times) >= self.RATE_LIMIT:
            wait_time = 60 - (now - self._message_times[0])
            if wait_time > 0:
                self.logger.warning(f"触发频率限制，等待 {wait_time:.1f}s")
                time.sleep(wait_time)
        
        self._message_times.append(now)
    
    # ==================== 异步方法 ====================
    async def _async_post(self, data: dict) -> BotResponse:
        """异步发送"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(self._executor, self._post, data)
    
    async def async_text(self, content: str, **kwargs) -> BotResponse:
        """异步发送文本"""
        return await self._async_post(self._build_text_payload(content, **kwargs))
    
    async def async_markdown(self, content: str) -> BotResponse:
        """异步发送 Markdown"""
        return await self._async_post({"msgtype": "markdown", "markdown": {"content": content}})
    
    async def async_image(self, source: Union[str, bytes]) -> BotResponse:
        """异步发送图片"""
        payload = self._build_image_payload(source)
        return await self._async_post(payload)
    
    # ==================== 构建 Payload ====================
    def _build_text_payload(
        self, 
        content: str, 
        mentioned: List[str] = None,
        mentioned_mobile: List[str] = None,
        at_all: bool = False
    ) -> dict:
        """构建文本消息 payload"""
        payload = {"msgtype": "text", "text": {"content": content}}
        
        mention_list = list(mentioned) if mentioned else []
        if at_all and "@all" not in mention_list:
            mention_list.append("@all")
        if mention_list:
            payload["text"]["mentioned_list"] = mention_list
        if mentioned_mobile:
            payload["text"]["mentioned_mobile_list"] = mentioned_mobile
            
        return payload
    
    def _build_image_payload(self, source: Union[str, bytes]) -> dict:
        """构建图片消息 payload"""
        if isinstance(source, bytes):
            image_data = source
        elif source.startswith(("http://", "https://")):
            resp = requests.get(source, timeout=30)
            resp.raise_for_status()
            image_data = resp.content
        else:
            with open(source, "rb") as f:
                image_data = f.read()
        
        return {
            "msgtype": "image",
            "image": {
                "base64": base64.b64encode(image_data).decode(),
                "md5": hashlib.md5(image_data).hexdigest()
            }
        }
    
    # ==================== 基础消息 ====================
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
            content: 文本内容
            mentioned: @成员 userid 列表
            mentioned_mobile: @成员手机号列表
            at_all: 是否 @所有人
        """
        return self._post(self._build_text_payload(content, mentioned, mentioned_mobile, at_all))
    
    def markdown(self, content: str) -> BotResponse:
        """发送 Markdown 消息"""
        return self._post({"msgtype": "markdown", "markdown": {"content": content}})
    
    def image(self, source: Union[str, bytes]) -> BotResponse:
        """
        发送图片
        
        Args:
            source: 文件路径 / URL / 字节数据
        """
        return self._post(self._build_image_payload(source))
    
    def news(self, articles: List[ArticleDict]) -> BotResponse:
        """发送图文消息"""
        return self._post({"msgtype": "news", "news": {"articles": articles}})
    
    def news_single(self, title: str, url: str, description: str = "", picurl: str = "") -> BotResponse:
        """发送单条图文"""
        return self.news([{"title": title, "url": url, "description": description, "picurl": picurl}])
    
    def file(self, file_path: str) -> BotResponse:
        """发送文件"""
        try:
            with open(file_path, "rb") as f:
                files = {"media": (Path(file_path).name, f)}
                resp = requests.post(self.upload_url, files=files, timeout=60)
            
            result = resp.json()
            if result.get("errcode") != 0:
                return BotResponse.error(f"上传失败: {result.get('errmsg')}")
            
            return self._post({"msgtype": "file", "file": {"media_id": result["media_id"]}})
        except Exception as e:
            return BotResponse.error(str(e))
    
    # ==================== 卡片消息 ====================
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
        """发送文本通知卡片"""
        card_data = {
            "card_type": "text_notice",
            "main_title": {"title": title, "desc": desc}
        }
        
        if emphasis:
            card_data["emphasis_content"] = {"title": str(emphasis[0]), "desc": emphasis[1] if len(emphasis) > 1 else ""}
        if sub_title:
            card_data["sub_title_text"] = sub_title
        if fields:
            card_data["horizontal_content_list"] = [{"keyname": k, "value": v} for k, v in fields]
        if buttons:
            card_data["jump_list"] = [{"type": 1, "title": t, "url": u} for t, u in buttons]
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
        """发送图文展示卡片"""
        card_data = {
            "card_type": "news_notice",
            "main_title": {"title": title, "desc": desc}
        }
        
        if image_url:
            card_data["card_image"] = {"url": image_url, "aspect_ratio": 1.3}
        if items:
            card_data["vertical_content_list"] = [{"title": t, "desc": d} for t, d in items]
        if fields:
            card_data["horizontal_content_list"] = [{"keyname": k, "value": v} for k, v in fields]
        if buttons:
            card_data["jump_list"] = [{"type": 1, "title": t, "url": u} for t, u in buttons]
        if url:
            card_data["card_action"] = {"type": 1, "url": url}
        
        return self._post({"msgtype": "template_card", "template_card": card_data})
    
    # ==================== 消息模板 ====================
    def alert(
        self, 
        message: str, 
        level: str = "warning",
        source: str = None,
        details: Dict[str, str] = None,
        at_all: bool = False
    ) -> BotResponse:
        """
        告警消息模板
        
        Args:
            message: 告警内容
            level: 告警级别 (info/warning/error/critical)
            source: 告警来源
            details: 详细信息字典
            at_all: 是否 @所有人
        """
        level_config = {
            "info": ("ℹ️", "info"),
            "warning": ("⚠️", "warning"),
            "error": ("❌", "warning"),
            "critical": ("🚨", "warning")
        }
        
        icon, color = level_config.get(level, ("⚠️", "warning"))
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        content = f"""{icon} **告警通知**

> 级别：<font color="{color}">{level.upper()}</font>

**告警内容：** {message}
**告警时间：** {now}"""
        
        if source:
            content += f"\n**告警来源：** {source}"
        
        if details:
            content += "\n\n---\n**详细信息：**"
            for k, v in details.items():
                content += f"\n- {k}：{v}"
        
        if at_all:
            content += "\n\n<@all>"
        
        return self.markdown(content)
    
    def build_notify(
        self,
        project: str = "Unknown",
        status: str = "success",
        branch: str = "master",
        commit: str = None,
        author: str = None,
        duration: str = None,
        url: str = None
    ) -> BotResponse:
        """
        构建通知模板
        
        Args:
            project: 项目名称
            status: 构建状态 (success/failed/running)
            branch: 分支名
            commit: 提交信息
            author: 提交者
            duration: 构建耗时
            url: 详情链接
        """
        status_config = {
            "success": ("✅", "info", "成功"),
            "failed": ("❌", "warning", "失败"),
            "running": ("🔄", "comment", "进行中")
        }
        
        icon, color, text = status_config.get(status, ("❓", "comment", status))
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        content = f"""# {icon} 构建通知

> 状态：<font color="{color}">{text}</font>

**项目：** {project}
**分支：** {branch}
**时间：** {now}"""
        
        if author:
            content += f"\n**提交者：** {author}"
        if commit:
            content += f"\n**提交信息：** {commit}"
        if duration:
            content += f"\n**构建耗时：** {duration}"
        if url:
            content += f"\n\n[查看详情]({url})"
        
        return self.markdown(content)
    
    def deploy_notify(
        self,
        project: str,
        env: str = "production",
        version: str = None,
        status: str = "success",
        changes: List[str] = None,
        url: str = None
    ) -> BotResponse:
        """
        部署通知模板
        
        Args:
            project: 项目名称
            env: 部署环境
            version: 版本号
            status: 部署状态
            changes: 变更列表
            url: 详情链接
        """
        status_icon = "🚀" if status == "success" else "❌"
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        content = f"""# {status_icon} 部署通知

**项目：** {project}
**环境：** {env}
**时间：** {now}"""
        
        if version:
            content += f"\n**版本：** {version}"
        
        if changes:
            content += "\n\n**变更内容：**"
            for change in changes[:5]:  # 最多显示5条
                content += f"\n- {change}"
        
        if url:
            content += f"\n\n[查看详情]({url})"
        
        return self.markdown(content)
    
    def daily_report(
        self,
        title: str,
        metrics: Dict[str, Union[str, int, float]],
        summary: str = None,
        trend: str = None
    ) -> BotResponse:
        """
        日报模板
        
        Args:
            title: 报告标题
            metrics: 指标字典
            summary: 总结
            trend: 趋势说明
        """
        now = datetime.now().strftime("%Y-%m-%d")
        
        content = f"""# 📊 {title}

> 日期：{now}

**核心指标：**"""
        
        for k, v in metrics.items():
            content += f"\n- **{k}：** {v}"
        
        if summary:
            content += f"\n\n**总结：** {summary}"
        
        if trend:
            content += f"\n**趋势：** {trend}"
        
        return self.markdown(content)
    
    def task_notify(
        self,
        title: str,
        assignee: str = None,
        deadline: str = None,
        priority: str = "normal",
        description: str = None,
        url: str = None
    ) -> BotResponse:
        """
        任务通知模板
        
        Args:
            title: 任务标题
            assignee: 负责人
            deadline: 截止时间
            priority: 优先级 (low/normal/high/urgent)
            description: 任务描述
            url: 详情链接
        """
        priority_config = {
            "low": ("🟢", "低"),
            "normal": ("🟡", "中"),
            "high": ("🟠", "高"),
            "urgent": ("🔴", "紧急")
        }
        
        icon, text = priority_config.get(priority, ("🟡", "中"))
        
        fields = [("优先级", f"{icon} {text}")]
        if assignee:
            fields.append(("负责人", assignee))
        if deadline:
            fields.append(("截止时间", deadline))
        
        return self.card(
            title=f"📋 {title}",
            desc=description or "",
            fields=fields,
            buttons=[("查看详情", url)] if url else None,
            url=url
        )
    
    # ==================== 批量发送 ====================
    def batch(
        self, 
        messages: List[tuple],
        interval: float = 0.5
    ) -> List[BotResponse]:
        """
        批量发送消息（自动控制频率）
        
        Args:
            messages: 消息列表 [(类型, 内容, kwargs), ...]
                类型: text/markdown/image/news/file/card
            interval: 消息间隔(秒)
            
        Examples:
            bot.batch([
                ("text", "消息1"),
                ("text", "消息2", {"at_all": True}),
                ("markdown", "# 标题"),
            ])
        """
        results = []
        method_map = {
            "text": self.text,
            "markdown": self.markdown,
            "image": self.image,
            "news": self.news,
            "file": self.file,
            "card": self.card,
            "alert": self.alert,
        }
        
        for i, msg in enumerate(messages):
            msg_type = msg[0]
            content = msg[1]
            kwargs = msg[2] if len(msg) > 2 else {}
            
            method = method_map.get(msg_type)
            if not method:
                self.logger.warning(f"未知消息类型: {msg_type}")
                results.append(BotResponse.error(f"未知消息类型: {msg_type}"))
                continue
            
            result = method(content, **kwargs) if kwargs else method(content)
            results.append(result)
            
            # 间隔控制
            if i < len(messages) - 1:
                time.sleep(interval)
        
        self.logger.info(f"批量发送完成: {len(results)} 条消息")
        return results
    
    async def async_batch(
        self, 
        messages: List[tuple],
        concurrency: int = 3
    ) -> List[BotResponse]:
        """
        异步批量发送
        
        Args:
            messages: 消息列表
            concurrency: 并发数
        """
        semaphore = asyncio.Semaphore(concurrency)
        
        async def send_one(msg):
            async with semaphore:
                msg_type = msg[0]
                content = msg[1]
                
                if msg_type == "text":
                    return await self.async_text(content)
                elif msg_type == "markdown":
                    return await self.async_markdown(content)
                elif msg_type == "image":
                    return await self.async_image(content)
                else:
                    # 其他类型用同步方法
                    loop = asyncio.get_event_loop()
                    method_map = {"news": self.news, "file": self.file, "card": self.card}
                    method = method_map.get(msg_type)
                    if method:
                        return await loop.run_in_executor(self._executor, method, content)
                    return BotResponse.error(f"未知消息类型: {msg_type}")
        
        tasks = [send_one(msg) for msg in messages]
        return await asyncio.gather(*tasks)
    
    # ==================== 上下文管理器 ====================
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self._executor.shutdown(wait=False)
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        self._executor.shutdown(wait=False)


# ==================== 便捷函数 ====================
_default_bot: WeChatBot = None

def get_bot(**kwargs) -> WeChatBot:
    """获取默认机器人实例"""
    global _default_bot
    if _default_bot is None:
        _default_bot = WeChatBot(**kwargs)
    return _default_bot


def send_text(content: str, **kwargs) -> BotResponse:
    return get_bot().text(content, **kwargs)

def send_markdown(content: str) -> BotResponse:
    return get_bot().markdown(content)

def send_image(source: Union[str, bytes]) -> BotResponse:
    return get_bot().image(source)

def send_file(file_path: str) -> BotResponse:
    return get_bot().file(file_path)

def send_alert(message: str, **kwargs) -> BotResponse:
    return get_bot().alert(message, **kwargs)


# ==================== 测试 ====================
async def test_async():
    """异步测试"""
    bot = WeChatBot()
    
    print("\n[异步测试] 并发发送 3 条消息...")
    results = await bot.async_batch([
        ("text", "异步消息 1"),
        ("text", "异步消息 2"),
        ("text", "异步消息 3"),
    ])
    for r in results:
        print(f"  {r}")


def main():
    """主测试函数"""
    print("=" * 60)
    print("企业微信群机器人 SDK v2.0 测试")
    print("=" * 60)
    
    # 创建机器人
    bot = WeChatBot(max_retries=2, timeout=10)
    
    # 1. 基础消息测试
    print("\n[1] 文本消息")
    print(bot.text("🤖 SDK v2.0 测试 - 文本消息"))
    
    print("\n[2] Markdown 消息")
    print(bot.markdown("""# 📊 SDK v2.0 测试

> 版本：<font color="info">2.0.0</font>

**新特性：**
- ✅ 重试机制
- ✅ 日志记录
- ✅ 异步支持
- ✅ 消息模板
- ✅ 批量发送"""))
    
    # 2. 模板测试
    print("\n[3] 告警模板")
    print(bot.alert(
        message="数据库连接超时",
        level="error",
        source="订单服务",
        details={
            "主机": "db-master-01",
            "端口": "3306",
            "错误码": "2003"
        }
    ))
    
    print("\n[4] 构建通知模板")
    print(bot.build_notify(
        project="wechat-bot-sdk",
        status="success",
        branch="main",
        author="开发者",
        duration="1m 30s",
        url="https://github.com"
    ))
    
    print("\n[5] 部署通知模板")
    print(bot.deploy_notify(
        project="wechat-bot-sdk",
        env="production",
        version="v2.0.0",
        status="success",
        changes=[
            "新增重试机制",
            "新增异步支持",
            "新增消息模板"
        ],
        url="https://github.com"
    ))
    
    print("\n[6] 任务通知模板")
    print(bot.task_notify(
        title="完成 SDK 文档编写",
        assignee="张三",
        deadline="2024-12-10 18:00",
        priority="high",
        description="编写完整的 API 文档和使用示例",
        url="https://github.com"
    ))
    
    print("\n[7] 日报模板")
    print(bot.daily_report(
        title="系统运行日报",
        metrics={
            "请求总量": "1,234,567",
            "成功率": "99.9%",
            "平均响应": "23ms",
            "活跃用户": "8,888"
        },
        summary="系统运行稳定",
        trend="较昨日请求量增长 5%"
    ))
    
    # 3. 批量发送测试
    print("\n[8] 批量发送测试")
    results = bot.batch([
        ("text", "批量消息 1/3"),
        ("text", "批量消息 2/3"),
        ("text", "批量消息 3/3"),
    ], interval=0.3)
    for r in results:
        print(f"  {r}")
    
    # 4. 异步测试
    print("\n[9] 异步发送测试")
    asyncio.run(test_async())
    
    print("\n" + "=" * 60)
    print("✅ 所有测试完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
