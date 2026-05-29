"""
Webhook pusher for sending ticket notifications to external systems.
Supports DingTalk, Feishu, and WeCom webhook formats.
"""
import json
import re
from typing import Dict, List, Optional, Any
from enum import Enum
import urllib.request
import urllib.error


class WebhookPlatform(Enum):
    """Supported webhook platforms."""
    DINGTALK = "dingtalk"
    FEISHU = "feishu"
    WECOM = "wecom"
    GENERIC = "generic"


class WebhookPusher:
    """
    Webhook pusher for external notification systems.
    Supports DingTalk, Feishu (Lark), and WeCom (WeChat Work).
    """

    def __init__(self, webhook_url: str):
        """
        Initialize WebhookPusher.

        Args:
            webhook_url: Full webhook URL from the external system
        """
        self.webhook_url = webhook_url
        self.platform = self._detect_platform(webhook_url)

    def _detect_platform(self, url: str) -> WebhookPlatform:
        """Detect webhook platform from URL."""
        if "oapi.dingtalk.com" in url or "dingtalk.com" in url:
            return WebhookPlatform.DINGTALK
        elif "open.feishu.cn" in url or "feishu.cn" in url:
            return WebhookPlatform.FEISHU
        elif "qyapi.weixin.qq.com" in url or "work.weixin.qq.com" in url:
            return WebhookPlatform.WECOM
        return WebhookPlatform.GENERIC

    def _build_dingtalk_message(self, tickets: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Build DingTalk webhook message format."""
        content_parts = []
        for ticket in tickets[:10]:  # Limit to 10 tickets per message
            title = ticket.get("title", ticket.get("matched_rule", "未知工单"))
            system = ticket.get("system", "未知系统")
            priority = ticket.get("priority", "P4")
            resp = ticket.get("responsibility", ticket.get("responsibility_party", "未知"))

            content_parts.append(
                f"📋 {title}\n"
                f"   系统: {system}\n"
                f"   优先级: {priority}\n"
                f"   责任方: {resp}"
            )

        if len(tickets) > 10:
            content_parts.append(f"\n...还有 {len(tickets) - 10} 条工单")

        content = "\n\n".join(content_parts)

        return {
            "msgtype": "text",
            "text": {
                "content": f"🚨 接口故障工单通知\n\n{content}"
            }
        }

    def _build_feishu_message(self, tickets: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Build Feishu/Lark webhook message format."""
        cards = []
        for ticket in tickets[:10]:
            title = ticket.get("title", ticket.get("matched_rule", "未知工单"))
            system = ticket.get("system", "未知系统")
            priority = ticket.get("priority", "P4")
            resp = ticket.get("responsibility", ticket.get("responsibility_party", "未知"))
            error_desc = ticket.get("error_description", "")
            suggestion = ticket.get("suggestion", "")

            card = {
                "elements": [
                    {
                        "tag": "markdown",
                        "content": f"**📋 {title}**"
                    },
                    {
                        "tag": "div",
                        "fields": [
                            {"is_short": True, "text": f"**系统**\n{system}"},
                            {"is_short": True, "text": f"**优先级**\n{priority}"},
                            {"is_short": True, "text": f"**责任方**\n{resp}"},
                        ]
                    },
                    {
                        "tag": "markdown",
                        "content": f"**问题描述**: {error_desc}" if error_desc else ""
                    },
                    {
                        "tag": "markdown",
                        "content": f"**处理建议**: {suggestion}" if suggestion else ""
                    },
                    {"tag": "hr"},
                ]
            }
            cards.append(card)

        return {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {"tag": "plain_text", "content": "🚨 接口故障工单通知"},
                    "template": "red"
                },
                "elements": cards if len(cards) == 1 else [
                    {
                        "tag": "markdown",
                        "content": f"共 {len(tickets)} 条工单，点击查看详情"
                    },
                    {"tag": "hr"},
                    *[card["elements"][0] for card in cards]  # Just titles
                ]
            }
        }

    def _build_wecom_message(self, tickets: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Build WeCom webhook message format."""
        content_parts = []
        for ticket in tickets[:10]:
            title = ticket.get("title", ticket.get("matched_rule", "未知工单"))
            system = ticket.get("system", "未知系统")
            priority = ticket.get("priority", "P4")

            content_parts.append(
                f"📋 {title}\n"
                f"系统: {system} | 优先级: {priority}"
            )

        if len(tickets) > 10:
            content_parts.append(f"\n...还有 {len(tickets) - 10} 条工单")

        content = "\n\n".join(content_parts)

        return {
            "msgtype": "text",
            "text": {
                "content": f"🚨 接口故障工单通知\n\n{content}"
            }
        }

    def _build_generic_message(self, tickets: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Build generic webhook message format."""
        return {
            "msgtype": "text",
            "text": {
                "content": json.dumps(tickets, ensure_ascii=False, indent=2)
            }
        }

    def push(self, tickets: List[Dict[str, Any]]) -> bool:
        """
        Push tickets to webhook.

        Args:
            tickets: List of ticket dictionaries to send

        Returns:
            True if successful, False otherwise
        """
        if not tickets:
            return True

        if self.platform == WebhookPlatform.DINGTALK:
            message = self._build_dingtalk_message(tickets)
        elif self.platform == WebhookPlatform.FEISHU:
            message = self._build_feishu_message(tickets)
        elif self.platform == WebhookPlatform.WECOM:
            message = self._build_wecom_message(tickets)
        else:
            message = self._build_generic_message(tickets)

        return self._send_webhook(message)

    def _send_webhook(self, message: Dict[str, Any]) -> bool:
        """
        Send webhook request.

        Args:
            message: Message payload dict

        Returns:
            True if successful, False otherwise
        """
        try:
            data = json.dumps(message).encode("utf-8")
            req = urllib.request.Request(
                self.webhook_url,
                data=data,
                headers={"Content-Type": "application/json"}
            )

            with urllib.request.urlopen(req, timeout=10) as response:
                result = json.loads(response.read().decode("utf-8"))

                if self.platform == WebhookPlatform.DINGTALK:
                    return result.get("errcode", 0) == 0
                elif self.platform == WebhookPlatform.FEISHU:
                    return result.get("code", 0) == 0
                elif self.platform == WebhookPlatform.WECOM:
                    return result.get("errcode", 0) == 0
                else:
                    return response.status == 200

        except urllib.error.URLError as e:
            print(f"Webhook URL error: {e}")
            return False
        except Exception as e:
            print(f"Webhook error: {e}")
            return False


def test_webhook():
    """Test webhook functionality with sample data."""
    # This is a dry-run test, not actually sending to external services
    sample_tickets = [
        {
            "title": "[HIS→EMR] TIMEOUT - 超时",
            "system": "HIS→EMR",
            "priority": "P1",
            "responsibility": "信息科",
            "error_description": "接口调用超时",
            "suggestion": "检查EMR服务状态和网络连通性"
        },
        {
            "title": "[LIS→HIS] AUTH_FAIL - 认证失败",
            "system": "LIS→HIS",
            "priority": "P2",
            "responsibility": "LIS维护组",
            "error_description": "认证令牌无效",
            "suggestion": "检查接口调用凭证"
        }
    ]

    # Test message building (without actual network call)
    pusher = WebhookPusher("https://httpbin.org/post")
    message = pusher._build_dingtalk_message(sample_tickets)
    print("DingTalk message:")
    print(json.dumps(message, ensure_ascii=False, indent=2))

    message = pusher._build_feishu_message(sample_tickets)
    print("\nFeishu message:")
    print(json.dumps(message, ensure_ascii=False, indent=2))

    message = pusher._build_wecom_message(sample_tickets)
    print("\nWeCom message:")
    print(json.dumps(message, ensure_ascii=False, indent=2))

    print("\nWebhook test completed (no actual request sent)")


if __name__ == "__main__":
    test_webhook()