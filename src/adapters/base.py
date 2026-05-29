"""
Base data models for log entries.
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class LogEntry:
    """
    Unified log entry data model for interface logs.

    Attributes:
        timestamp: When the log entry was recorded
        level: Log level (ERROR, WARN, INFO, DEBUG)
        error_code: Error code if applicable (e.g., TIMEOUT, AUTH_FAIL)
        source_system: System that generated the log (e.g., HIS, LIS, PACS)
        target_system: Target system for the interface call
        message: Raw log message content
        raw_line: Original raw line from the log file
    """
    timestamp: datetime
    level: str
    error_code: Optional[str]
    source_system: str
    target_system: str
    message: str
    raw_line: str

    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        return {
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'level': self.level,
            'error_code': self.error_code,
            'source_system': self.source_system,
            'target_system': self.target_system,
            'message': self.message,
            'raw_line': self.raw_line
        }