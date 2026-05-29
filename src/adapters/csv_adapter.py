"""
CSV format log parser.
"""
import csv
from datetime import datetime
from io import StringIO
from typing import List, Optional
from .base import LogEntry


class CSVAdapter:
    """Parser for CSV format interface logs."""

    def __init__(self):
        self.required_fields = ['timestamp', 'level', 'source_system', 'target_system', 'message']
        self.default_fields = ['timestamp', 'level', 'error_code', 'source_system', 'target_system', 'message']

    def parse(self, content: str) -> List[LogEntry]:
        """
        Parse CSV log content into LogEntry objects.

        Args:
            content: CSV string containing log entries

        Returns:
            List of LogEntry objects
        """
        entries = []
        reader = csv.DictReader(StringIO(content))

        # Get field names
        if not reader.fieldnames:
            raise ValueError("CSV file must have headers")

        # Validate required fields
        for field in self.required_fields:
            if field not in reader.fieldnames:
                # Try common variations
                if field == 'timestamp' and 'time' in reader.fieldnames:
                    continue
                if field == 'source_system' and 'source' in reader.fieldnames:
                    continue
                if field == 'target_system' and 'target' in reader.fieldnames:
                    continue
                raise ValueError(f"Missing required field: {field}")

        for row in reader:
            try:
                entry = self._parse_single(row)
                if entry:
                    entries.append(entry)
            except Exception:
                continue

        return entries

    def _parse_single(self, row: dict) -> Optional[LogEntry]:
        """Parse a single CSV row into a LogEntry."""
        # Map common field variations
        timestamp = row.get('timestamp') or row.get('time', '')
        level = row.get('level', 'INFO').upper()
        error_code = row.get('error_code', '') or None
        source = row.get('source_system') or row.get('source', 'UNKNOWN')
        target = row.get('target_system') or row.get('target', 'UNKNOWN')
        message = row.get('message', '')

        # Parse timestamp
        timestamp_obj = self._parse_timestamp(timestamp)

        # Extract error code from message if not present
        if not error_code and message:
            error_code = self._extract_error_code(message)

        return LogEntry(
            timestamp=timestamp_obj,
            level=level,
            error_code=error_code,
            source_system=source,
            target_system=target,
            message=message,
            raw_line=str(row)
        )

    def _parse_timestamp(self, timestamp_str: str) -> datetime:
        """Parse timestamp string to datetime object."""
        if not timestamp_str:
            return datetime.now()

        formats = [
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%dT%H:%M:%S',
            '%Y-%m-%dT%H:%M:%S.%f',
            '%Y-%m-%d %H:%M:%S.%f',
            '%Y/%m/%d %H:%M:%S',
        ]

        for fmt in formats:
            try:
                return datetime.strptime(timestamp_str, fmt)
            except ValueError:
                continue

        return datetime.now()

    def _extract_error_code(self, message: str) -> Optional[str]:
        """Extract error code from message if present."""
        if not message:
            return None

        import re
        patterns = [
            r'\[(E\d{4})\]',
            r'ERROR[:\s]+([A-Z_]+)',
            r'code[:\s]*([A-Z0-9_]+)',
            r'(TIMEOUT|AUTH_FAIL|SCHEMA_MISMATCH|NULL_POINTER|CONNECTION_REFUSED)',
        ]

        for pattern in patterns:
            match = re.search(pattern, message, re.IGNORECASE)
            if match:
                return match.group(1).upper()

        return None