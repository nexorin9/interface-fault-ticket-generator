"""工单生成器测试"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from ticket_generator import TicketGenerator, create_ticket


class TestTicketGenerator:
    """测试工单生成器"""

    def test_build_ticket_from_classification(self):
        """测试从分类结果构建工单"""
        classification = {
            "error_code": "TIMEOUT",
            "system": "HIS",
            "business_semantic": "HIS→EMR 连接超时",
            "responsibility": "信息科-网络组",
            "check_order": ["检查网络连通性", "检查HIS服务状态", "检查EMR接口服务"],
            "confidence": 0.95,
            "source_system": "HIS",
            "target_system": "EMR",
            "original_message": "Connection timeout after 30s",
            "matched_rule": "his_emr_timeout",
        }

        generator = TicketGenerator(classification)
        ticket = generator.ticket

        assert ticket.title == "[HIS] TIMEOUT - HIS→EMR 连接超时"
        assert ticket.priority == "HIGH"
        assert ticket.responsibility == "信息科-网络组"
        assert any("检查网络连通性" in step for step in ticket.check_steps)

    def test_format_json(self):
        """测试 JSON 格式输出"""
        classification = {
            "error_code": "AUTH_FAIL",
            "system": "LIS",
            "business_semantic": "认证失败",
            "responsibility": "厂商-检验科系统",
            "check_order": ["检查API密钥", "验证权限配置"],
            "confidence": 0.88,
        }

        generator = TicketGenerator(classification)
        json_output = generator.format_json()

        assert '"title"' in json_output
        assert '"priority"' in json_output
        assert "AUTH_FAIL" in json_output

    def test_format_csv(self):
        """测试 CSV 格式输出"""
        classification = {
            "error_code": "SCHEMA_MISMATCH",
            "system": "PACS",
            "business_semantic": "字段结构不匹配",
            "responsibility": "信息科-集成平台",
            "check_order": ["检查字段映射", "核对版本号"],
            "confidence": 0.75,
            "original_message": "Field 'patient_id' not found in target schema",
        }

        generator = TicketGenerator(classification)
        csv_output = generator.format_csv()

        assert "标题" in csv_output
        assert "SCHEMA_MISMATCH" in csv_output

    def test_format_markdown(self):
        """测试 Markdown 格式输出"""
        classification = {
            "error_code": "NULL_POINTER",
            "system": "EMR",
            "business_semantic": "空指针异常",
            "responsibility": "厂商-病历系统",
            "check_order": ["查看堆栈信息", "定位空值来源"],
            "confidence": 0.92,
        }

        generator = TicketGenerator(classification)
        md_output = generator.format_markdown()

        assert "##" in md_output
        assert "🔴" in md_output or "🟡" in md_output
        assert "NULL_POINTER" in md_output

    def test_format_plain_text(self):
        """测试纯文本格式输出"""
        classification = {
            "error_code": "CONNECTION_LOST",
            "system": "药房",
            "business_semantic": "连接断开",
            "responsibility": "信息科-网络组",
            "check_order": ["检查物理连接", "重启服务"],
            "confidence": 1.0,
        }

        generator = TicketGenerator(classification)
        text_output = generator.format_plain_text()

        assert "【工单】" in text_output
        assert "CONNECTION_LOST" in text_output

    def test_create_ticket_function(self):
        """测试快捷函数"""
        classification = {
            "error_code": "INVALID_DATA",
            "system": "HIS",
            "business_semantic": "无效数据",
            "responsibility": "业务科室-挂号室",
            "check_order": ["核对数据格式"],
            "confidence": 0.8,
        }

        # 测试不同格式
        assert "INVALID_DATA" in create_ticket(classification, "json")
        assert "INVALID_DATA" in create_ticket(classification, "text")
        assert "INVALID_DATA" in create_ticket(classification, "markdown")

    def test_priority_determination(self):
        """测试优先级判定逻辑"""
        # 高优先级错误码
        high_priority = TicketGenerator({
            "error_code": "TIMEOUT", "system": "HIS", "business_semantic": "test",
            "responsibility": "test", "check_order": [], "confidence": 0.9
        }).ticket
        assert high_priority.priority == "HIGH"

        # 中优先级错误码
        medium_priority = TicketGenerator({
            "error_code": "NULL_POINTER", "system": "HIS", "business_semantic": "test",
            "responsibility": "test", "check_order": [], "confidence": 0.9
        }).ticket
        assert medium_priority.priority == "MEDIUM"

        # 低置信度降级
        low_conf = TicketGenerator({
            "error_code": "UNKNOWN_CODE", "system": "HIS", "business_semantic": "test",
            "responsibility": "test", "check_order": [], "confidence": 0.5
        }).ticket
        assert low_conf.priority == "LOW"

    def test_low_confidence_warning_in_markdown(self):
        """测试低置信度时 Markdown 输出包含警告"""
        classification = {
            "error_code": "UNKNOWN",
            "system": "UNKNOWN",
            "business_semantic": "未知错误",
            "responsibility": "待确认",
            "check_order": ["请人工排查"],
            "confidence": 0.4,  # 低置信度
        }

        generator = TicketGenerator(classification)
        md_output = generator.format_markdown()

        assert "低置信度" in md_output or "人工复核" in md_output


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])