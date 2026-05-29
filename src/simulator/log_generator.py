"""
Log generator for creating synthetic hospital interface logs.

This module generates realistic interface logs for HIS, EMR, LIS, PACS systems
with various error patterns for testing and demonstration.
"""
import json
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

# Error patterns for different systems
ERROR_PATTERNS = {
    'TIMEOUT': {
        'weight': 30,
        'message_template': 'Connection to {target} timed out after {seconds}s',
        'source_systems': ['HIS', 'EMR', 'LIS'],
        'target_systems': ['PACS', 'LIS', 'EMR']
    },
    'AUTH_FAIL': {
        'weight': 20,
        'message_template': 'Authentication failed for interface {target}: invalid token',
        'source_systems': ['LIS', 'PACS', 'RIS'],
        'target_systems': ['EMR', 'HIS']
    },
    'CONNECTION_REFUSED': {
        'weight': 15,
        'message_template': 'Connection refused by {target} on port {port}',
        'source_systems': ['HIS', 'EMR'],
        'target_systems': ['LIS', 'PACS', 'RIS']
    },
    'SCHEMA_MISMATCH': {
        'weight': 15,
        'message_template': 'Schema mismatch: field {field} type {expected} != {actual}',
        'source_systems': ['LIS', 'PACS', 'RIS'],
        'target_systems': ['HIS', 'EMR']
    },
    'NULL_POINTER': {
        'weight': 10,
        'message_template': 'NullPointerException at {location}: {detail}',
        'source_systems': ['HIS', 'EMR', 'LIS'],
        'target_systems': ['PACS', 'LIS']
    },
    'SERVICE_UNAVAILABLE': {
        'weight': 10,
        'message_template': 'Service {target} is currently unavailable',
        'source_systems': ['EMR', 'LIS'],
        'target_systems': ['HIS', 'PACS']
    }
}

# Normal operation patterns
NORMAL_PATTERNS = {
    'SUCCESS': {
        'weight': 70,
        'message_template': 'Successfully sent {count} records to {target}',
        'source_systems': ['HIS', 'EMR', 'LIS', 'PACS', 'RIS'],
        'target_systems': ['HIS', 'EMR', 'LIS', 'PACS', 'RIS']
    },
    'HEARTBEAT': {
        'weight': 30,
        'message_template': 'Heartbeat check to {target} OK',
        'source_systems': ['HIS', 'EMR', 'LIS', 'PACS', 'RIS'],
        'target_systems': ['HIS', 'EMR', 'LIS', 'PACS', 'RIS']
    }
}

SYSTEMS = ['HIS', 'EMR', 'LIS', 'PACS', 'RIS', 'PHARMACY', 'MEDICAL_INSURANCE']
PORTS = {'LIS': 8081, 'PACS': 8082, 'RIS': 8083, 'EMR': 8084, 'HIS': 8080, 'PHARMACY': 8085}
FIELDS = ['patient_id', 'order_id', 'report_id', 'diagnosis_code', 'timestamp', 'amount']


class LogSimulator:
    """Simulator for generating hospital interface logs."""

    def __init__(self, seed: Optional[int] = None):
        """Initialize simulator with optional random seed."""
        if seed is not None:
            random.seed(seed)
        self.base_time = datetime.now()

    def generate_log_entry(
        self,
        is_error: bool = True,
        error_type: Optional[str] = None,
        source_system: Optional[str] = None,
        target_system: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate a single log entry.

        Args:
            is_error: Whether to generate an error log
            error_type: Specific error type (TIMEOUT, AUTH_FAIL, etc.)
            source_system: Override source system
            target_system: Override target system

        Returns:
            Dictionary representing a log entry
        """
        # Select pattern
        if is_error:
            if error_type and error_type in ERROR_PATTERNS:
                pattern = ERROR_PATTERNS[error_type]
            else:
                pattern = self._weighted_random(ERROR_PATTERNS)
        else:
            pattern = self._weighted_random(NORMAL_PATTERNS)

        # Select systems
        source = source_system or random.choice(pattern['source_systems'])
        target = target_system or random.choice(pattern['target_systems'])

        # Build message
        message = pattern['message_template']
        message = message.replace('{target}', target)
        message = message.replace('{seconds}', str(random.randint(30, 120)))
        message = message.replace('{port}', str(PORTS.get(target, 8080)))
        message = message.replace('{field}', random.choice(FIELDS))
        message = message.replace('{expected}', random.choice(['string', 'integer', 'date']))
        message = message.replace('{actual}', random.choice(['null', 'empty', 'invalid']))
        message = message.replace('{location}', f'com.hospital.{target.lower()}.service')
        message = message.replace('{detail}', 'response data missing required field')
        message = message.replace('{count}', str(random.randint(1, 100)))

        # Determine log level
        if is_error:
            level = 'ERROR' if random.random() > 0.1 else 'WARN'
        else:
            level = 'INFO'

        # Determine error code
        if is_error:
            error_code = error_type if error_type else pattern.get('code', 'UNKNOWN')
            # Find the key for this pattern
            for key, val in ERROR_PATTERNS.items():
                if val == pattern:
                    error_code = key
                    break
        else:
            error_code = None

        # Calculate timestamp with some jitter
        timestamp = self.base_time + timedelta(seconds=random.randint(-3600, 0))

        return {
            'timestamp': timestamp.isoformat(),
            'level': level,
            'error_code': error_code,
            'source_system': source,
            'target_system': target,
            'message': message,
            'raw_line': f'[{timestamp.isoformat()}] [{level}] [{source}->{target}] {error_code or ""} {message}'
        }

    def generate_batch(
        self,
        count: int,
        error_ratio: float = 0.5,
        error_types: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Generate a batch of log entries.

        Args:
            count: Number of logs to generate
            error_ratio: Ratio of error logs (0.0 to 1.0)
            error_types: List of specific error types to include

        Returns:
            List of log entry dictionaries
        """
        logs = []
        for _ in range(count):
            is_error = random.random() < error_ratio

            if is_error and error_types:
                error_type = random.choice(error_types)
            else:
                error_type = None

            logs.append(self.generate_log_entry(
                is_error=is_error,
                error_type=error_type
            ))

        return logs

    def _weighted_random(self, patterns: Dict[str, Dict]) -> Dict:
        """Select a pattern based on weight."""
        items = list(patterns.items())
        weights = [p[1]['weight'] for p in items]
        return random.choices(items, weights=weights, k=1)[0][1]

    def save_to_json(self, logs: List[Dict], filepath: str) -> None:
        """Save logs to JSON file."""
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(logs, f, ensure_ascii=False, indent=2)

    def save_to_csv(self, logs: List[Dict], filepath: str) -> None:
        """Save logs to CSV file."""
        import csv

        if not logs:
            return

        with open(filepath, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=logs[0].keys())
            writer.writeheader()
            writer.writerows(logs)


def generate_sample_logs(count: int = 20, error_ratio: float = 0.5) -> List[Dict[str, Any]]:
    """
    Generate sample logs for testing.

    Args:
        count: Number of logs to generate
        error_ratio: Ratio of error logs

    Returns:
        List of log dictionaries
    """
    simulator = LogSimulator(seed=42)  # Fixed seed for reproducibility
    return simulator.generate_batch(count, error_ratio)


if __name__ == '__main__':
    # Demo: generate sample logs
    simulator = LogSimulator()
    logs = simulator.generate_batch(20, error_ratio=0.5)

    print("Generated 20 sample logs:")
    print(json.dumps(logs[:5], ensure_ascii=False, indent=2))