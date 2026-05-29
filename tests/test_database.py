"""Tests for database module"""
import pytest
import tempfile
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.database import TicketDatabase, get_default_db_path


class TestTicketDatabase:
    """Test cases for TicketDatabase"""

    @pytest.fixture
    def temp_db(self):
        """Create a temporary database for testing"""
        tmpdb = tempfile.mktemp(suffix='.db')
        db = TicketDatabase(tmpdb)
        yield db
        if os.path.exists(tmpdb):
            os.remove(tmpdb)

    def test_init_creates_db_file(self, temp_db):
        """Test that database initialization creates the db file"""
        assert os.path.exists(temp_db.db_path)

    def test_save_ticket_returns_row_id(self, temp_db):
        """Test saving a ticket returns the row ID"""
        data = {
            'timestamp': '2024-01-15 10:30:00',
            'error_code': 'TIMEOUT',
            'system': 'HIS→EMR',
            'responsibility': '信息科',
            'responsibility_team': '信息科-接口组',
            'confidence': 0.95,
            'priority': 'P2',
            'business_semantic': '接口超时',
            'original_message': 'Connection timeout',
            'ticket_text': '工单内容...',
            'matched_rule': 'TIMEOUT_ERROR',
            'suggestion': '检查网络连接',
            'check_order': ['step1', 'step2']
        }
        row_id = temp_db.save_ticket(data)
        assert row_id == 1

    def test_query_tickets_returns_list(self, temp_db):
        """Test querying tickets returns a list"""
        data = {
            'timestamp': '2024-01-15 10:30:00',
            'error_code': 'TIMEOUT',
            'system': 'HIS→EMR',
        }
        temp_db.save_ticket(data)
        results = temp_db.query_tickets(limit=10)
        assert isinstance(results, list)
        assert len(results) == 1

    def test_query_tickets_filter_by_error_code(self, temp_db):
        """Test querying tickets with error_code filter"""
        data1 = {
            'timestamp': '2024-01-15 10:30:00',
            'error_code': 'TIMEOUT',
            'system': 'HIS→EMR',
        }
        data2 = {
            'timestamp': '2024-01-15 10:31:00',
            'error_code': 'AUTH_FAIL',
            'system': 'HIS→EMR',
        }
        temp_db.save_ticket(data1)
        temp_db.save_ticket(data2)
        results = temp_db.query_tickets(error_code='TIMEOUT')
        assert len(results) == 1
        assert results[0]['error_code'] == 'TIMEOUT'

    def test_query_tickets_filter_by_system(self, temp_db):
        """Test querying tickets with system filter"""
        data1 = {
            'timestamp': '2024-01-15 10:30:00',
            'error_code': 'TIMEOUT',
            'system': 'HIS→EMR',
        }
        data2 = {
            'timestamp': '2024-01-15 10:31:00',
            'error_code': 'AUTH_FAIL',
            'system': 'LIS→HIS',
        }
        temp_db.save_ticket(data1)
        temp_db.save_ticket(data2)
        results = temp_db.query_tickets(system='HIS')
        assert len(results) == 2

    def test_query_tickets_filter_by_time_range(self, temp_db):
        """Test querying tickets with time range filter"""
        data1 = {
            'timestamp': '2024-01-15 10:30:00',
            'error_code': 'TIMEOUT',
            'system': 'HIS→EMR',
        }
        data2 = {
            'timestamp': '2024-01-15 12:31:00',
            'error_code': 'AUTH_FAIL',
            'system': 'HIS→EMR',
        }
        temp_db.save_ticket(data1)
        temp_db.save_ticket(data2)
        results = temp_db.query_tickets(
            start_time='2024-01-15 10:00:00',
            end_time='2024-01-15 11:59:59'
        )
        assert len(results) == 1

    def test_get_statistics(self, temp_db):
        """Test getting statistics"""
        data1 = {
            'timestamp': '2024-01-15 10:30:00',
            'error_code': 'TIMEOUT',
            'system': 'HIS→EMR',
            'priority': 'P1',
        }
        data2 = {
            'timestamp': '2024-01-15 10:31:00',
            'error_code': 'AUTH_FAIL',
            'system': 'LIS→HIS',
            'priority': 'P2',
        }
        temp_db.save_ticket(data1)
        temp_db.save_ticket(data2)
        stats = temp_db.get_statistics()
        assert stats['total'] == 2
        assert 'TIMEOUT' in stats['by_error_code']
        assert 'AUTH_FAIL' in stats['by_error_code']
        assert 'HIS→EMR' in stats['by_system']
        assert 'LIS→HIS' in stats['by_system']

    def test_clear_all(self, temp_db):
        """Test clearing all tickets"""
        data = {
            'timestamp': '2024-01-15 10:30:00',
            'error_code': 'TIMEOUT',
            'system': 'HIS→EMR',
        }
        temp_db.save_ticket(data)
        temp_db.save_ticket(data)
        count = temp_db.clear_all()
        assert count == 2
        stats = temp_db.get_statistics()
        assert stats['total'] == 0


def test_get_default_db_path():
    """Test default database path getter"""
    path = get_default_db_path()
    assert path == "data/tickets.db"