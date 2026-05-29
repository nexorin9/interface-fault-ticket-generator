"""工单生成器 - 将分类结果转换为结构化工单文本"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
import json


@dataclass
class TicketTemplate:
    """工单模板数据结构"""
    title: str
    description: str
    priority: str  # HIGH / MEDIUM / LOW
    responsibility: str  # 责任方
    system: str  # 涉及系统
    check_steps: list[str] = field(default_factory=list)
    confidence: float = 1.0
    created_at: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    error_code: Optional[str] = None
    source_system: Optional[str] = None
    target_system: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "description": self.description,
            "priority": self.priority,
            "responsibility": self.responsibility,
            "system": self.system,
            "check_steps": self.check_steps,
            "confidence": self.confidence,
            "created_at": self.created_at,
            "error_code": self.error_code,
            "source_system": self.source_system,
            "target_system": self.target_system,
        }


class TicketGenerator:
    """工单生成器主类"""

    def __init__(self, classification_result: dict):
        """
        初始化工单生成器

        Args:
            classification_result: 规则引擎分类结果字典
        """
        self.classification = classification_result
        self.ticket = self._build_ticket()

    def _build_ticket(self) -> TicketTemplate:
        """从分类结果构建工单"""
        # 提取关键信息
        error_code = self.classification.get("error_code", "UNKNOWN")
        system = self.classification.get("system", "UNKNOWN")
        business_semantic = self.classification.get("business_semantic", "未分类")
        responsibility = self.classification.get("responsibility", "待确认")
        check_order = self.classification.get("check_order", [])

        # 确定优先级
        priority = self._determine_priority(error_code, self.classification.get("confidence", 0))

        # 构建工单标题
        title = f"[{system}] {error_code} - {business_semantic}"

        # 构建工单描述
        description = self._build_description(error_code, system, business_semantic, responsibility)

        return TicketTemplate(
            title=title,
            description=description,
            priority=priority,
            responsibility=responsibility,
            system=system,
            check_steps=[f"步骤{i+1}: {step}" for i, step in enumerate(check_order)],
            confidence=self.classification.get("confidence", 1.0),
            error_code=error_code,
            source_system=self.classification.get("source_system"),
            target_system=self.classification.get("target_system"),
        )

    def _determine_priority(self, error_code: str, confidence) -> str:
        """根据错误码和置信度确定优先级"""
        high_priority_codes = ["TIMEOUT", "AUTH_FAIL", "CONNECTION_LOST", "SCHEMA_MISMATCH"]
        medium_priority_codes = ["NULL_POINTER", "INVALID_DATA", "RETRIES_EXCEEDED"]

        if error_code in high_priority_codes:
            return "HIGH"
        elif error_code in medium_priority_codes:
            return "MEDIUM"
        else:
            # Handle string confidence
            if isinstance(confidence, str):
                if confidence.lower() == 'low':
                    return "LOW"
                return "MEDIUM"
            if confidence < 0.7:
                return "LOW"
            return "MEDIUM"

    def _build_description(self, error_code: str, system: str, business_semantic: str, responsibility: str) -> str:
        """构建工单详细描述"""
        confidence = self.classification.get('confidence', 'N/A')
        # Handle both string and numeric confidence
        if isinstance(confidence, str):
            confidence_str = confidence
        else:
            confidence_str = f"{confidence:.0%}"

        lines = [
            f"错误码: {error_code}",
            f"涉及系统: {system}",
            f"业务语义: {business_semantic}",
            f"可能责任方: {responsibility}",
            f"置信度: {confidence_str}",
            "",
            f"原始消息: {self.classification.get('original_message', 'N/A')}",
        ]

        if self.classification.get('matched_rule'):
            lines.append(f"匹配规则: {self.classification.get('matched_rule')}")

        if self.classification.get('suggestion'):
            lines.append(f"处理建议: {self.classification.get('suggestion')}")

        return "\n".join(lines)

    def format_json(self) -> str:
        """输出 JSON 格式工单"""
        return json.dumps(self.ticket.to_dict(), ensure_ascii=False, indent=2)

    def format_csv(self) -> str:
        """输出 CSV 格式工单（适合粘贴到 Excel）"""
        lines = [
            "标题,优先级,责任方,涉及系统,错误码,置信度,描述,排查步骤",
        ]

        ticket_dict = self.ticket.to_dict()
        confidence = ticket_dict["confidence"]
        if isinstance(confidence, str):
            confidence_str = confidence
        else:
            confidence_str = f'{confidence:.0%}'

        row = [
            f'"{ticket_dict["title"]}"',
            ticket_dict["priority"],
            ticket_dict["responsibility"],
            ticket_dict["system"],
            ticket_dict["error_code"] or "",
            confidence_str,
            f'"{ticket_dict["description"]}"',
            f'"{"; ".join(ticket_dict["check_steps"])}"',
        ]
        lines.append(",".join(row))
        return "\n".join(lines)

    def format_markdown(self) -> str:
        """输出 Markdown 格式工单（适合粘贴到钉钉/飞书）"""
        ticket_dict = self.ticket.to_dict()
        priority_emoji = {
            "HIGH": "🔴",
            "MEDIUM": "🟡",
            "LOW": "🟢",
        }

        confidence = ticket_dict['confidence']
        if isinstance(confidence, str):
            confidence_str = confidence
        else:
            confidence_str = f'{confidence:.0%}'

        lines = [
            f"## {ticket_dict['title']}",
            "",
            f"**优先级**: {priority_emoji.get(ticket_dict['priority'], '⚪')} {ticket_dict['priority']}",
            f"**责任方**: {ticket_dict['responsibility']}",
            f"**涉及系统**: {ticket_dict['system']}",
            f"**错误码**: {ticket_dict['error_code']}",
            f"**置信度**: {confidence_str}",
            "",
            "### 问题描述",
            "",
            "```",
            ticket_dict['description'],
            "```",
            "",
            "### 排查步骤",
            "",
        ]

        for step in ticket_dict["check_steps"]:
            lines.append(f"- {step}")

        confidence = ticket_dict['confidence']
        if isinstance(confidence, str):
            if confidence.lower() == 'low':
                lines.append("")
                lines.append("> ⚠️ 低置信度，建议人工复核")
        elif confidence < 0.7:
            lines.append("")
            lines.append("> ⚠️ 低置信度，建议人工复核")

        return "\n".join(lines)

    def format_plain_text(self) -> str:
        """输出纯文本格式（适合粘贴到工单系统）"""
        ticket_dict = self.ticket.to_dict()

        confidence = ticket_dict['confidence']
        if isinstance(confidence, str):
            confidence_str = confidence
        else:
            confidence_str = f'{confidence:.0%}'

        lines = [
            f"【工单】{ticket_dict['title']}",
            f"优先级: {ticket_dict['priority']}",
            f"责任方: {ticket_dict['responsibility']}",
            f"涉及系统: {ticket_dict['system']}",
            f"错误码: {ticket_dict['error_code']}",
            f"置信度: {confidence_str}",
            "",
            "--- 问题描述 ---",
            ticket_dict['description'],
            "",
            "--- 排查步骤 ---",
        ]

        for step in ticket_dict["check_steps"]:
            lines.append(step)

        return "\n".join(lines)


def create_ticket(classification_result: dict, output_format: str = "text") -> str:
    """
    快捷函数：从分类结果创建工单

    Args:
        classification_result: 规则引擎分类结果
        output_format: 输出格式 (json/csv/md/text)

    Returns:
        格式化后的工单字符串
    """
    generator = TicketGenerator(classification_result)

    format_map = {
        "json": generator.format_json,
        "csv": generator.format_csv,
        "md": generator.format_markdown,
        "markdown": generator.format_markdown,
        "text": generator.format_plain_text,
        "plain": generator.format_plain_text,
    }

    formatter = format_map.get(output_format.lower(), generator.format_plain_text)
    return formatter()