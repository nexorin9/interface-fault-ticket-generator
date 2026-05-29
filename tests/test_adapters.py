"""
Tests for log adapters.
"""
import json
import pytest
from datetime import datetime
from src.adapters.base import LogEntry
from src.adapters.json_adapter import JSONAdapter
from src.adapters.csv_adapter import CSVAdapter
from src.adapters.text_adapter import TextAdapter
from src.adapters.factory import get_adapter, parse_log_content


class TestJSONAdapter:
    """Tests for JSON log adapter."""

    def test_parse_single_json_object(self):
        """Test parsing a single JSON object."""
        adapter = JSONAdapter()
        content = json.dumps({
            'timestamp': '2024-01-15 10:30:00',
            'level': 'ERROR',
            'error_code': 'TIMEOUT',
            'source_system': 'HIS',
            'target_system': 'EMR',
            'message': 'Connection timeout to EMR system'
        })
        entries = adapter.parse(content)

        assert len(entries) == 1
        assert entries[0].level == 'ERROR'
        assert entries[0].error_code == 'TIMEOUT'
        assert entries[0].source_system == 'HIS'
        assert entries[0].target_system == 'EMR'

    def test_parse_json_array(self):
        """Test parsing JSON array of log entries."""
        adapter = JSONAdapter()
        content = json.dumps([
            {
                'timestamp': '2024-01-15 10:30:00',
                'level': 'ERROR',
                'source_system': 'HIS',
                'target_system': 'EMR',
                'message': 'Error 1'
            },
            {
                'timestamp': '2024-01-15 10:31:00',
                'level': 'WARN',
                'source_system': 'LIS',
                'target_system': 'HIS',
                'message': 'Error 2'
            }
        ])
        entries = adapter.parse(content)

        assert len(entries) == 2
        assert entries[0].level == 'ERROR'
        assert entries[1].level == 'WARN'

    def test_parse_invalid_json(self):
        """Test that invalid JSON raises ValueError."""
        adapter = JSONAdapter()
        with pytest.raises(ValueError, match="Invalid JSON"):
            adapter.parse("not valid json")


class TestCSVAdapter:
    """Tests for CSV log adapter."""

    def test_parse_csv_content(self):
        """Test parsing CSV content."""
        adapter = CSVAdapter()
        content = """timestamp,level,error_code,source_system,target_system,message
2024-01-15 10:30:00,ERROR,TIMEOUT,HIS,EMR,Connection timeout
2024-01-15 10:31:00,WARN,,LIS,HIS,Warning message"""

        entries = adapter.parse(content)

        assert len(entries) == 2
        assert entries[0].level == 'ERROR'
        assert entries[0].error_code == 'TIMEOUT'
        assert entries[1].level == 'WARN'

    def test_parse_csv_with_field_variations(self):
        """Test parsing CSV with field name variations."""
        adapter = CSVAdapter()
        content = """time,level,source,target,message
2024-01-15 10:30:00,ERROR,HIS,EMR,Error"""

        entries = adapter.parse(content)
        assert len(entries) == 1


class TestTextAdapter:
    """Tests for plain text log adapter."""

    def test_parse_text_with_timestamp(self):
        """Test parsing text with timestamp."""
        adapter = TextAdapter()
        content = "[2024-01-15 10:30:00] ERROR [E0001] HIS -> EMR: Connection timeout"
        entries = adapter.parse(content)

        assert len(entries) == 1
        assert entries[0].level == 'ERROR'
        assert entries[0].error_code == 'E0001'

    def test_parse_text_without_timestamp(self):
        """Test parsing text without explicit timestamp."""
        adapter = TextAdapter()
        content = "ERROR: LIS system returned SCHEMA_MISMATCH"
        entries = adapter.parse(content)

        assert len(entries) == 1
        assert entries[0].level == 'ERROR'
        assert entries[0].error_code == 'SCHEMA_MISMATCH'

    def test_parse_multi_line(self):
        """Test parsing multiple lines."""
        adapter = TextAdapter()
        content = """
[2024-01-15 10:30:00] ERROR [E0001] HIS -> EMR: Connection timeout
[2024-01-15 10:31:00] WARN PACS system slow response
[2024-01-15 10:32:00] INFO Normal operation
"""
        entries = adapter.parse(content)
        assert len(entries) == 3


class TestFactory:
    """Tests for adapter factory."""

    def test_get_adapter_for_json(self):
        """Test factory returns JSON adapter for .json files."""
        adapter = get_adapter(file_path='logs/test.json')
        assert isinstance(adapter, JSONAdapter)

    def test_get_adapter_for_csv(self):
        """Test factory returns CSV adapter for .csv files."""
        adapter = get_adapter(file_path='logs/test.csv')
        assert isinstance(adapter, CSVAdapter)

    def test_get_adapter_for_text_by_content(self):
        """Test factory detects JSON content."""
        content = '{"timestamp": "2024-01-15"}'
        adapter = get_adapter(content=content)
        assert isinstance(adapter, JSONAdapter)

    def test_get_adapter_default_to_text(self):
        """Test factory defaults to text adapter."""
        adapter = get_adapter(file_path='logs/test.log')
        assert isinstance(adapter, TextAdapter)

    def test_parse_log_content_json(self):
        """Test convenience function for parsing JSON content."""
        content = json.dumps([{'timestamp': '2024-01-15 10:30:00', 'level': 'ERROR',
                               'source_system': 'HIS', 'target_system': 'EMR',
                               'message': 'Error'}])
        entries = parse_log_content(content)
        assert len(entries) == 1
        assert entries[0].level == 'ERROR'


class TestLogEntry:
    """Tests for LogEntry data class."""

    def test_log_entry_to_dict(self):
        """Test LogEntry serialization."""
        entry = LogEntry(
            timestamp=datetime(2024, 1, 15, 10, 30, 0),
            level='ERROR',
            error_code='TIMEOUT',
            source_system='HIS',
            target_system='EMR',
            message='Test message',
            raw_line='raw line'
        )
        d = entry.to_dict()
        assert d['level'] == 'ERROR'
        assert d['error_code'] == 'TIMEOUT'
        assert d['source_system'] == 'HIS'