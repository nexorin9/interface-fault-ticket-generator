"""
Tests for confidence evaluation.
"""
import pytest
from datetime import datetime

from src.adapters.base import LogEntry
from src.rules.confidence import (
    ConfidenceEvaluator,
    evaluate_confidence,
    ConfidenceLevel
)
from src.rules.error_code_map import get_error_code_info, ERROR_CODE_DEFINITIONS


class TestConfidenceEvaluator:
    """Tests for the confidence evaluator."""

    @pytest.fixture
    def evaluator(self):
        """Create a confidence evaluator instance."""
        return ConfidenceEvaluator()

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

    def test_high_confidence_exact_match(self, evaluator, sample_log_entry):
        """Test high confidence when error code and system are known."""
        error_info = get_error_code_info('TIMEOUT')
        result = evaluator.evaluate(
            log_entry=sample_log_entry,
            error_info=error_info,
            resp_info=None,
            system_known=True,
            has_fuzzy_match=False
        )

        assert result.level == 'high'
        assert result.score >= 0.8
        assert '错误码精确匹配' in result.reasons
        assert '系统已知拓扑' in result.reasons

    def test_medium_confidence_unknown_system(self, evaluator, sample_log_entry):
        """Test medium confidence when system is unknown."""
        error_info = get_error_code_info('TIMEOUT')
        result = evaluator.evaluate(
            log_entry=sample_log_entry,
            error_info=error_info,
            resp_info=None,
            system_known=False,
            has_fuzzy_match=False
        )

        assert result.level == 'medium'
        assert result.score >= 0.4
        assert '错误码精确匹配' in result.reasons
        assert '系统不在拓扑图中' in result.reasons

    def test_low_confidence_unknown_error(self, evaluator, sample_log_entry):
        """Test low confidence when error code is unknown."""
        # Use 'UNKNOWN' which is a defined code but represents unknown errors
        sample_log_entry.error_code = 'UNKNOWN'
        error_info = get_error_code_info('UNKNOWN')
        result = evaluator.evaluate(
            log_entry=sample_log_entry,
            error_info=error_info,
            resp_info=None,
            system_known=True,
            has_fuzzy_match=False
        )

        assert result.level == 'low'
        assert result.score < 0.4
        assert '错误码未知' in result.reasons
        # Check that suggestions contain '人工复核' (partial match is fine)
        assert any('人工复核' in s for s in result.suggestions)

    def test_fuzzy_match_lower_confidence(self, evaluator, sample_log_entry):
        """Test that fuzzy match gives lower confidence."""
        error_info = get_error_code_info('TIMEOUT')
        result = evaluator.evaluate(
            log_entry=sample_log_entry,
            error_info=error_info,
            resp_info=None,
            system_known=True,
            has_fuzzy_match=True
        )

        assert result.level == 'medium' or result.level == 'high'
        # With fuzzy match, should still be reasonable
        assert result.score >= 0.3
        assert '错误码模糊匹配' in result.reasons

    def test_no_error_info(self, evaluator, sample_log_entry):
        """Test handling when no error info is provided."""
        result = evaluator.evaluate(
            log_entry=sample_log_entry,
            error_info=None,
            resp_info=None,
            system_known=True,
            has_fuzzy_match=False
        )

        # Should still return a result with low-ish score
        assert result.level in ['high', 'medium', 'low']
        assert 0.0 <= result.score <= 1.0
        assert '未找到错误码定义' in result.reasons

    def test_evaluate_from_error_info_only(self, evaluator, sample_log_entry):
        """Test simplified evaluation from error info only."""
        error_info = get_error_code_info('TIMEOUT')
        result = evaluator.evaluate_from_error_info_only(
            log_entry=sample_log_entry,
            error_info=error_info
        )

        assert result.level in ['high', 'medium', 'low']
        assert 0.0 <= result.score <= 1.0

    def test_confidence_result_to_dict(self, evaluator, sample_log_entry):
        """Test converting confidence result to dictionary."""
        error_info = get_error_code_info('TIMEOUT')
        result = evaluator.evaluate(
            log_entry=sample_log_entry,
            error_info=error_info,
            resp_info=None,
            system_known=True,
            has_fuzzy_match=False
        )

        d = result.to_dict()
        assert 'level' in d
        assert 'score' in d
        assert 'reasons' in d
        assert 'suggestions' in d
        assert isinstance(d['reasons'], list)
        assert isinstance(d['suggestions'], list)


class TestEvaluateConfidenceFunction:
    """Tests for the convenience evaluate_confidence function."""

    def test_evaluate_confidence_known_error(self):
        """Test evaluate_confidence with known error code."""
        log_entry = LogEntry(
            timestamp=datetime.now(),
            level='ERROR',
            error_code='AUTH_FAIL',
            source_system='HIS',
            target_system='EMR',
            message='Auth failed',
            raw_line='Auth failed'
        )
        error_info = get_error_code_info('AUTH_FAIL')

        result = evaluate_confidence(
            log_entry=log_entry,
            error_info=error_info,
            system_known=True
        )

        assert result.level == 'high'
        assert result.score >= 0.8

    def test_evaluate_confidence_unknown_error(self):
        """Test evaluate_confidence with unknown error code."""
        log_entry = LogEntry(
            timestamp=datetime.now(),
            level='ERROR',
            error_code='STRANGE_ERROR_XYZ',
            source_system='PACS',
            target_system='HIS',
            message='Strange error',
            raw_line='Strange error'
        )
        error_info = get_error_code_info('STRANGE_ERROR_XYZ')

        result = evaluate_confidence(
            log_entry=log_entry,
            error_info=error_info,
            system_known=True
        )

        assert result.level == 'low'
        assert result.score < 0.4


class TestConfidenceLevelConstants:
    """Tests for confidence level constants."""

    def test_confidence_level_constants(self):
        """Test that confidence level constants are defined."""
        assert ConfidenceLevel.HIGH == 'high'
        assert ConfidenceLevel.MEDIUM == 'medium'
        assert ConfidenceLevel.LOW == 'low'

    def test_all_error_codes_have_confidence_impact(self):
        """Test that all known error codes can be evaluated."""
        evaluator = ConfidenceEvaluator()

        for code, error_info in ERROR_CODE_DEFINITIONS.items():
            log_entry = LogEntry(
                timestamp=datetime.now(),
                level='ERROR',
                error_code=code,
                source_system='HIS',
                target_system='EMR',
                message=f'Test {code}',
                raw_line=f'Test {code}'
            )

            result = evaluator.evaluate_from_error_info_only(log_entry, error_info)
            assert result.level in ['high', 'medium', 'low']
            assert 0.0 <= result.score <= 1.0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])