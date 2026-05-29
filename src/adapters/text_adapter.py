"""
Plain text log parser using regular expressions.
Adaptable to common hospital interface log formats (HIS/EMR/LIS/PACS).
"""
import re
from datetime import datetime
from typing import List, Optional, Tuple
from .base import LogEntry


class TextAdapter:
    """Parser for plain text format interface logs using regex patterns."""

    # Common timestamp patterns in hospital interface logs
    TIMESTAMP_PATTERNS = [
        r'\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}',
        r'\d{4}/\d{2}/\d{2}\s+\d{2}:\d{2}:\d{2}',
        r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}',
        r'\[\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\]',
    ]

    # Common log level patterns
    LEVEL_PATTERNS = [
        r'\b(ERROR|WARN|WARNING|INFO|DEBUG|TRACE)\b',
        r'\[(ERROR|WARN|WARNING|INFO|DEBUG|TRACE)\]',
    ]

    # Common system identifiers in hospital interfaces
    SYSTEM_PATTERNS = [
        r'(HIS|EMR|LIS|PACS|RIS|药房|医保|RIS|体检|病案)',
        r'(?:from|source)[:\s]*(\w+)',
        r'(?:to|target)[:\s]*(\w+)',
    ]

    # Common error codes (English)
    ERROR_CODE_PATTERNS = [
        r'\[(E\d{4})\]',
        r'(TIMEOUT|AUTH_FAIL|SCHEMA_MISMATCH|NULL_POINTER|CONNECTION_REFUSED)',
        r'ERROR[:\s]+([A-Z_]+)',
        r'code[:\s]*([A-Z0-9_]+)',
    ]

    # Chinese error message patterns for multilingual support
    CHINESE_ERROR_PATTERNS = [
        r'超时',
        r'认证失败|身份认证失败',
        r'格式.*不匹配|数据格式.*错误',
        r'空指针',
        r'连接.*拒绝|连接被拒绝',
        r'连接超时',
        r'服务.*不可用|服务未启动',
        r'参数.*错误|参数错误',
        r'数据.*缺失|字段.*缺失|数据缺失',
        r'格式错误',
        r'主键冲突',
        r'外键.*错误|外键约束',
        r'权限.*不足|权限不足|无权',
        r'频率.*超限|请求频率',
        r'网络.*错误|网络通信',
    ]

    # Mapping from Chinese error patterns to error codes
    CHINESE_TO_ERROR_CODE = {
        r'超时': 'TIMEOUT',
        r'认证失败': 'AUTH_FAIL',
        r'身份认证失败': 'AUTH_FAIL',
        r'格式.*不匹配': 'SCHEMA_MISMATCH',
        r'数据格式.*错误': 'SCHEMA_MISMATCH',
        r'空指针': 'NULL_POINTER',
        r'连接.*拒绝': 'CONNECTION_REFUSED',
        r'连接被拒绝': 'CONNECTION_REFUSED',
        r'连接超时': 'CONNECTION_TIMEOUT',
        r'服务.*不可用': 'SERVICE_UNAVAILABLE',
        r'服务未启动': 'SERVICE_UNAVAILABLE',
        r'参数.*错误': 'INVALID_PARAM',
        r'参数错误': 'INVALID_PARAM',
        r'数据.*缺失': 'DATA_MISSING',
        r'字段.*缺失': 'DATA_MISSING',
        r'数据缺失': 'DATA_MISSING',
        r'格式错误': 'FORMAT_ERROR',
        r'主键冲突': 'DUPLICATE_KEY',
        r'外键.*错误': 'FOREIGN_KEY_VIOLATION',
        r'外键约束': 'FOREIGN_KEY_VIOLATION',
        r'权限.*不足': 'PERMISSION_DENIED',
        r'权限不足': 'PERMISSION_DENIED',
        r'无权': 'PERMISSION_DENIED',
        r'频率.*超限': 'RATE_LIMIT',
        r'请求频率': 'RATE_LIMIT',
        r'网络.*错误': 'NETWORK_ERROR',
        r'网络通信': 'NETWORK_ERROR',
    }

    def __init__(self, language: str = "en"):
        """
        Initialize the text adapter.

        Args:
            language: Language for error message parsing ('en', 'zh', or 'mixed')
        """
        self.timestamp_re = self._compile_timestamp_re()
        self.level_re = self._compile_level_re()
        self.language = language.lower()
        if self.language == "zh":
            self.error_re = self._compile_chinese_error_re()
        else:
            self.error_re = self._compile_error_re()

    def _compile_timestamp_re(self) -> re.Pattern:
        """Compile timestamp regex pattern."""
        pattern = '|'.join(self.TIMESTAMP_PATTERNS)
        return re.compile(pattern)

    def _compile_level_re(self) -> re.Pattern:
        """Compile log level regex pattern."""
        pattern = '|'.join(self.LEVEL_PATTERNS)
        return re.compile(pattern, re.IGNORECASE)

    def _compile_error_re(self) -> re.Pattern:
        """Compile English error code regex pattern."""
        pattern = '|'.join(self.ERROR_CODE_PATTERNS)
        return re.compile(pattern, re.IGNORECASE)

    def _compile_chinese_error_re(self) -> re.Pattern:
        """Compile Chinese error message regex pattern."""
        pattern = '|'.join(self.CHINESE_ERROR_PATTERNS)
        return re.compile(pattern)

    def set_language(self, language: str) -> None:
        """
        Set the language for error message parsing.

        Args:
            language: Language ('en', 'zh', or 'mixed')
        """
        self.language = language.lower()
        if self.language == "zh":
            self.error_re = self._compile_chinese_error_re()
        else:
            self.error_re = self._compile_error_re()

    def parse(self, content: str) -> List[LogEntry]:
        """
        Parse plain text log content into LogEntry objects.

        Args:
            content: Plain text log content

        Returns:
            List of LogEntry objects
        """
        entries = []
        lines = content.splitlines()

        for line in lines:
            line = line.strip()
            if not line:
                continue

            try:
                entry = self._parse_single_line(line)
                if entry:
                    entries.append(entry)
            except Exception:
                continue

        return entries

    def _parse_single_line(self, line: str) -> Optional[LogEntry]:
        """Parse a single line into a LogEntry."""
        timestamp = self._extract_timestamp(line)
        level = self._extract_level(line)
        error_code = self._extract_error_code(line)
        source, target = self._extract_systems(line)

        if not timestamp:
            timestamp = datetime.now()

        return LogEntry(
            timestamp=timestamp,
            level=level,
            error_code=error_code,
            source_system=source or 'UNKNOWN',
            target_system=target or 'UNKNOWN',
            message=line,
            raw_line=line
        )

    def _extract_timestamp(self, line: str) -> Optional[datetime]:
        """Extract timestamp from log line."""
        match = self.timestamp_re.search(line)
        if not match:
            return None

        ts_str = match.group()

        formats = [
            '%Y-%m-%d %H:%M:%S',
            '%Y/%m/%d %H:%M:%S',
            '%Y-%m-%dT%H:%M:%S',
        ]

        for fmt in formats:
            try:
                return datetime.strptime(ts_str.strip('[]'), fmt)
            except ValueError:
                continue

        return None

    def _extract_level(self, line: str) -> str:
        """Extract log level from line."""
        match = self.level_re.search(line)
        if match:
            return match.group(1).upper()
        return 'INFO'

    def _extract_error_code(self, line: str) -> Optional[str]:
        """Extract error code from line, supporting both English and Chinese patterns."""
        # Try English patterns first (or in mixed mode)
        if self.language != "zh":
            for pattern in self.ERROR_CODE_PATTERNS:
                match = re.search(pattern, line, re.IGNORECASE)
                if match:
                    return match.group(1).upper()

        # Try Chinese patterns (in zh or mixed mode)
        # Sort by pattern length (longest first) for specificity
        if self.language != "en":
            sorted_patterns = sorted(self.CHINESE_TO_ERROR_CODE.items(),
                                     key=lambda x: len(x[0]), reverse=True)
            for chinese_pattern, error_code in sorted_patterns:
                if re.search(chinese_pattern, line):
                    return error_code

        return None

    def _extract_systems(self, line: str) -> Tuple[Optional[str], Optional[str]]:
        """
        Extract source and target systems from line.

        Returns:
            Tuple of (source_system, target_system)
        """
        source = None
        target = None

        # Pattern for "system A -> system B" or "system A => system B"
        arrow_pattern = r'(\w+(?:系统|接口)?)\s*(?:->|=>|→|→)\s*(\w+(?:系统|接口)?)'
        arrow_match = re.search(arrow_pattern, line)
        if arrow_match:
            return arrow_match.group(1), arrow_match.group(2)

        # Pattern for common hospital system names
        for sys_pattern in ['HIS', 'EMR', 'LIS', 'PACS', 'RIS', '药房', '医保']:
            if sys_pattern in line.upper():
                if not source:
                    source = sys_pattern
                else:
                    target = sys_pattern

        # Pattern for "from X to Y"
        from_to_pattern = r'(?:from|source)[:\s]*(\w+).*?(?:to|target)[:\s]*(\w+)'
        from_to_match = re.search(from_to_pattern, line, re.IGNORECASE)
        if from_to_match:
            source = from_to_match.group(1)
            target = from_to_match.group(2)

        return source, target

    def add_custom_pattern(self, pattern_type: str, pattern: str) -> None:
        """
        Add a custom regex pattern for parsing.

        Args:
            pattern_type: Type of pattern ('timestamp', 'level', 'error_code', 'system')
            pattern: Regex pattern string
        """
        if pattern_type == 'timestamp':
            self.TIMESTAMP_PATTERNS.append(pattern)
            self.timestamp_re = self._compile_timestamp_re()
        elif pattern_type == 'level':
            self.LEVEL_PATTERNS.append(pattern)
            self.level_re = self._compile_level_re()