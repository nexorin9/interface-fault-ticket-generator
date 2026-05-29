"""
Tests for the rules engine.
"""
import pytest
from datetime import datetime

from src.adapters.base import LogEntry
from src.rules.engine import RulesEngine, ClassificationResult
from src.rules.topology_sorter import SystemTopologySorter as KahnSorter
from src.rules.error_code_map import get_error_code_info, ERROR_CODE_DEFINITIONS
from src.rules.responsibility_map import get_responsibility, SYSTEM_RESPONSIBILITY
from src.rules.topology import (
    get_system_node,
    get_upstream_systems,
    get_downstream_systems,
    is_leaf_system,
    is_root_system
)


class TestErrorCodeMap:
    """Tests for error code mapping."""

    def test_get_known_error_code(self):
        """Test getting info for a known error code."""
        info = get_error_code_info('TIMEOUT')
        assert info is not None
        assert info.code == 'TIMEOUT'
        assert info.business_semantic == '接口响应超时'

    def test_get_unknown_error_code(self):
        """Test getting info for an unknown error code returns None."""
        info = get_error_code_info('NOT_A_REAL_CODE')
        assert info is None

    def test_case_insensitive(self):
        """Test that error code lookup is case-insensitive."""
        info = get_error_code_info('timeout')
        assert info is not None
        assert info.code == 'TIMEOUT'


class TestResponsibilityMap:
    """Tests for responsibility mapping."""

    def test_get_his_responsibility(self):
        """Test getting responsibility for HIS."""
        info = get_responsibility('HIS')
        assert info.party == '信息科'
        assert info.team == 'HIS维护组'

    def test_get_lis_responsibility(self):
        """Test getting responsibility for LIS."""
        info = get_responsibility('LIS')
        assert '信息科' in info.party
        assert 'LIS' in info.team

    def test_unknown_system_defaults(self):
        """Test that unknown system returns default responsibility."""
        info = get_responsibility('RANDOM_SYSTEM_XYZ')
        assert info.party == '信息科'


class TestTopology:
    """Tests for system topology."""

    def test_get_system_node(self):
        """Test getting system node info."""
        node = get_system_node('HIS')
        assert node.name == 'HIS'
        assert 'MEDICAL_INSURANCE' in node.depends_on

    def test_upstream_systems(self):
        """Test getting upstream systems."""
        upstream = get_upstream_systems('EMR')
        assert 'HIS' in upstream

    def test_downstream_systems(self):
        """Test getting downstream systems."""
        downstream = get_downstream_systems('HIS')
        assert 'EMR' in downstream
        assert 'LIS' in downstream
        assert 'PACS' in downstream

    def test_is_leaf_system(self):
        """Test leaf system detection."""
        # MEDICAL_INSURANCE is a root system (no upstream dependencies)
        assert is_root_system('MEDICAL_INSURANCE')
        # A leaf system has no downstream dependencies
        assert not is_leaf_system('HIS')  # HAS downstream

    def test_unknown_system_handling(self):
        """Test handling of unknown systems."""
        node = get_system_node('NONEXISTENT')
        assert node.name == 'NONEXISTENT'
        assert node.depends_on == []


class TestKahnSorter:
    """Tests for topological sorting."""

    def test_sort_simple_list(self):
        """Test sorting a simple list of systems."""
        from src.rules.topology import SYSTEM_TOPOLOGY
        sorter = KahnSorter(SYSTEM_TOPOLOGY)
        result = sorter.sort(['LIS', 'EMR', 'HIS'])
        # Root systems should come first
        assert 'MEDICAL_INSURANCE' not in result or result.index('MEDICAL_INSURANCE') < result.index('HIS')

    def test_sort_empty_list(self):
        """Test sorting empty list."""
        from src.rules.topology import SYSTEM_TOPOLOGY
        sorter = KahnSorter(SYSTEM_TOPOLOGY)
        result = sorter.sort([])
        assert result == []

    def test_detect_no_cycles(self):
        """Test that normal topology has no cycles."""
        from src.rules.topology import SYSTEM_TOPOLOGY
        sorter = KahnSorter(SYSTEM_TOPOLOGY)
        cycles = sorter.detect_cycles()
        # Normal topology should not have cycles
        assert len(cycles) == 0 or all(len(c) == 1 for c in cycles)


class TestRulesEngine:
    """Tests for the rules engine."""

    @pytest.fixture
    def engine(self):
        """Create a rules engine instance."""
        return RulesEngine()

    @pytest.fixture
    def sample_log_entry(self):
        """Create a sample log entry for testing."""
        return LogEntry(
            timestamp=datetime(2024, 1, 15, 10, 30, 0),
            level='ERROR',
            error_code='TIMEOUT',
            source_system='LIS',
            target_system='HIS',
            message='Connection timeout when calling HIS API',
            raw_line='2024-01-15 10:30:00 ERROR [LIS] Connection timeout when calling HIS API'
        )

    def test_classify_known_error(self, engine, sample_log_entry):
        """Test classifying a log entry with a known error code."""
        result = engine.classify(sample_log_entry)

        assert result.business_semantic == '接口响应超时'
        assert result.priority == 'P2'
        assert 'LIS' in result.responsibility_party or '信息科' in result.responsibility_party
        assert len(result.troubleshooting_steps) > 0
        assert result.confidence == 'high'

    def test_classify_unknown_error(self, engine):
        """Test classifying a log entry with an unknown error code."""
        log_entry = LogEntry(
            timestamp=datetime(2024, 1, 15, 10, 30, 0),
            level='ERROR',
            error_code='RANDOM_ERROR_XYZ',
            source_system='PACS',
            target_system='HIS',
            message='Some unknown error',
            raw_line='2024-01-15 10:30:00 ERROR [PACS] Some unknown error'
        )
        result = engine.classify(log_entry)

        assert result.business_semantic == '未知错误'
        assert result.confidence == 'low'
        assert any('建议人工复核' in note for note in result.notes)

    def test_classify_batch(self, engine):
        """Test batch classification."""
        log_entries = [
            LogEntry(
                timestamp=datetime(2024, 1, 15, 10, i * 10, 0),
                level='ERROR',
                error_code='TIMEOUT' if i % 2 == 0 else 'AUTH_FAIL',
                source_system='LIS' if i % 2 == 0 else 'EMR',
                target_system='HIS',
                message=f'Error at {i}',
                raw_line=f'Log line {i}'
            )
            for i in range(4)
        ]

        results = engine.classify_batch(log_entries)

        assert len(results) == 4
        # Results should be sorted by diagnosis_order
        for i in range(len(results) - 1):
            assert results[i].diagnosis_order <= results[i + 1].diagnosis_order

    def test_troubleshooting_steps_generated(self, engine, sample_log_entry):
        """Test that troubleshooting steps are generated."""
        result = engine.classify(sample_log_entry)

        assert len(result.troubleshooting_steps) > 0
        # Should contain target system check
        step_text = '\n'.join(result.troubleshooting_steps)
        assert 'HIS' in step_text or 'target_system' in step_text.lower()

    def test_priority_assignment(self, engine):
        """Test that correct priority is assigned based on error code."""
        # P1 errors
        auth_fail = LogEntry(
            timestamp=datetime.now(),
            level='ERROR',
            error_code='AUTH_FAIL',
            source_system='HIS',
            target_system='EMR',
            message='Auth failed',
            raw_line='Auth failed'
        )
        result = engine.classify(auth_fail)
        assert result.priority == 'P1'

        # P3 errors
        schema_mismatch = LogEntry(
            timestamp=datetime.now(),
            level='ERROR',
            error_code='SCHEMA_MISMATCH',
            source_system='HIS',
            target_system='EMR',
            message='Schema mismatch',
            raw_line='Schema mismatch'
        )
        result = engine.classify(schema_mismatch)
        assert result.priority == 'P3'

    def test_to_dict_method(self, engine, sample_log_entry):
        """Test ClassificationResult.to_dict() method."""
        result = engine.classify(sample_log_entry)
        d = result.to_dict()

        assert 'business_semantic' in d
        assert 'priority' in d
        assert 'responsibility_party' in d
        assert 'troubleshooting_steps' in d
        assert isinstance(d['troubleshooting_steps'], list)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])