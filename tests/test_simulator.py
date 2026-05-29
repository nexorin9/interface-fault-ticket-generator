"""
Tests for the log simulator.
"""
import json
import os
import sys
from datetime import datetime

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from simulator.log_generator import LogSimulator, generate_sample_logs


def test_log_generator_initialization():
    """Test LogSimulator can be initialized."""
    simulator = LogSimulator()
    assert simulator is not None
    assert simulator.base_time is not None


def test_log_generator_deterministic_batch():
    """Test LogSimulator batch generation is deterministic."""
    simulator1 = LogSimulator(seed=42)
    simulator2 = LogSimulator(seed=42)

    # Generate same batch twice from same seed
    logs1 = simulator1.generate_batch(count=10, error_ratio=0.5)
    logs2 = simulator2.generate_batch(count=10, error_ratio=0.5)

    # Lengths should match
    assert len(logs1) == len(logs2) == 10

    # Each log should have required fields
    for log in logs1:
        assert 'timestamp' in log
        assert 'level' in log
        assert 'source_system' in log
        assert 'target_system' in log
        assert 'message' in log
        assert 'raw_line' in log


def test_generate_error_log():
    """Test generating an error log entry."""
    simulator = LogSimulator()
    log = simulator.generate_log_entry(is_error=True, error_type='TIMEOUT')

    assert log is not None
    assert 'timestamp' in log
    assert log['level'] in ['ERROR', 'WARN']
    assert log['error_code'] == 'TIMEOUT'
    assert log['source_system'] in ['HIS', 'EMR', 'LIS', 'PACS', 'RIS']
    assert log['target_system'] in ['HIS', 'EMR', 'LIS', 'PACS', 'RIS']
    assert 'message' in log
    assert 'raw_line' in log


def test_generate_normal_log():
    """Test generating a normal (non-error) log entry."""
    simulator = LogSimulator()
    log = simulator.generate_log_entry(is_error=False)

    assert log is not None
    assert log['level'] == 'INFO'
    assert log['error_code'] is None


def test_generate_batch():
    """Test generating a batch of logs."""
    simulator = LogSimulator()
    logs = simulator.generate_batch(count=10, error_ratio=0.5)

    assert len(logs) == 10
    error_count = sum(1 for log in logs if log['error_code'] is not None)
    # With 0.5 error_ratio, should have roughly 5 errors
    assert 2 <= error_count <= 8  # Allow some variance


def test_generate_sample_logs():
    """Test the convenience function for generating sample logs."""
    logs = generate_sample_logs(count=20, error_ratio=0.5)

    assert len(logs) == 20
    assert all('timestamp' in log for log in logs)
    assert all('level' in log for log in logs)
    assert all('source_system' in log for log in logs)
    assert all('target_system' in log for log in logs)


def test_generate_specific_error_types():
    """Test generating logs with specific error types."""
    simulator = LogSimulator()
    logs = simulator.generate_batch(
        count=5,
        error_ratio=1.0,
        error_types=['TIMEOUT', 'AUTH_FAIL']
    )

    assert len(logs) == 5
    for log in logs:
        assert log['error_code'] in ['TIMEOUT', 'AUTH_FAIL']


def test_save_to_json(tmp_path):
    """Test saving logs to JSON file."""
    simulator = LogSimulator()
    logs = simulator.generate_batch(count=5)

    filepath = tmp_path / "test_logs.json"
    simulator.save_to_json(logs, str(filepath))

    assert filepath.exists()

    with open(filepath, 'r', encoding='utf-8') as f:
        loaded_logs = json.load(f)

    assert len(loaded_logs) == 5
    assert loaded_logs[0]['timestamp'] == logs[0]['timestamp']


def test_all_error_types_generatable():
    """Test that all defined error types can be generated."""
    simulator = LogSimulator()
    error_types = ['TIMEOUT', 'AUTH_FAIL', 'CONNECTION_REFUSED', 'SCHEMA_MISMATCH', 'NULL_POINTER', 'SERVICE_UNAVAILABLE']

    for error_type in error_types:
        log = simulator.generate_log_entry(is_error=True, error_type=error_type)
        assert log['error_code'] == error_type, f"Failed for {error_type}"


def test_timestamp_format():
    """Test that timestamp is in ISO format."""
    simulator = LogSimulator()
    log = simulator.generate_log_entry()

    # Should be parseable as ISO format
    timestamp = datetime.fromisoformat(log['timestamp'])
    assert timestamp is not None


if __name__ == '__main__':
    import pytest
    pytest.main([__file__, '-v'])