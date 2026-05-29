"""
JSON format log parser.
"""
import json
from datetime import datetime
from typing import List, Optional
from .base import LogEntry


class JSONAdapter:
    """Parser for JSON format interface logs."""

    def __init__(self):
        self.required_fields = ['timestamp', 'level', 'source_system', 'target_system', 'message']

    def parse(self, content: str) -> List[LogEntry]:
        """
        Parse JSON log content into LogEntry objects.

        Args:
            content: JSON string containing log entries

        Returns:
            List of LogEntry objects
        """
        entries = []
        try:
            data = json.loads(content)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON format: {e}")

        # Handle both single object and list of objects
        if isinstance(data, dict):
            data = [data]

        for item in data:
            try:
                entry = self._parse_single(item)
                if entry:
                    entries.append(entry)
            except Exception:
                continue

        return entries

    def _parse_single(self, item: dict) -> Optional[LogEntry]:
        """Parse a single JSON object into a LogEntry."""
        # Check required fields
        for field in self.required_fields:
            if field not in item:
                return None

        # Parse timestamp
        timestamp = self._parse_timestamp(item.get('timestamp'))

        # Extract error code if present
        error_code = item.get('error_code') or self._extract_error_code(item.get('message', ''))

        return LogEntry(
            timestamp=timestamp,
            level=item.get('level', 'INFO').upper(),
            error_code=error_code,
            source_system=item.get('source_system', 'UNKNOWN'),
            target_system=item.get('target_system', 'UNKNOWN'),
            message=item.get('message', ''),
            raw_line=json.dumps(item)
        )

    def _parse_timestamp(self, timestamp_str: Optional[str]) -> datetime:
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

        # Default to current time if parsing fails
        return datetime.now()

    def _extract_error_code(self, message: str) -> Optional[str]:
        """Extract error code from message if present."""
        if not message:
            return None

        # Common error code patterns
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