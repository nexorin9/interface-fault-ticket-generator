"""
Factory for creating log adapters based on format.
"""
from typing import List
from .base import LogEntry
from .json_adapter import JSONAdapter
from .csv_adapter import CSVAdapter
from .text_adapter import TextAdapter


def get_adapter(file_path: str = None, content: str = None, language: str = "en"):
    """
    Factory function to get the appropriate log adapter.

    Args:
        file_path: Path to the log file (used for extension detection)
        content: Log content string (used for format detection)
        language: Language for text adapter ('en', 'zh', or 'mixed')

    Returns:
        Appropriate adapter instance for the log format

    Raises:
        ValueError: If format cannot be detected
    """
    # Try JSON first
    if content:
        content_stripped = content.strip()
        if content_stripped.startswith('{') or content_stripped.startswith('['):
            try:
                import json
                json.loads(content_stripped)
                return JSONAdapter()
            except json.JSONDecodeError:
                pass

    # Detect by file extension if path provided
    if file_path:
        ext = file_path.lower().split('.')[-1]
        if ext == 'json':
            return JSONAdapter()
        elif ext in ('csv', 'tsv'):
            return CSVAdapter()

    # Default to text adapter (with language support)
    return TextAdapter(language=language)


def parse_log_file(file_path: str, encoding: str = 'utf-8', language: str = "en") -> List[LogEntry]:
    """
    Parse a log file and return LogEntry objects.

    Args:
        file_path: Path to the log file
        encoding: File encoding (default: utf-8)
        language: Language for text adapter ('en', 'zh', or 'mixed')

    Returns:
        List of LogEntry objects
    """
    with open(file_path, 'r', encoding=encoding) as f:
        content = f.read()

    adapter = get_adapter(file_path=file_path, content=content, language=language)
    return adapter.parse(content)


def parse_log_content(content: str, language: str = "en") -> List[LogEntry]:
    """
    Parse log content string and return LogEntry objects.

    Args:
        content: Log content string
        language: Language for text adapter ('en', 'zh', or 'mixed')

    Returns:
        List of LogEntry objects
    """
    adapter = get_adapter(content=content, language=language)
    return adapter.parse(content)