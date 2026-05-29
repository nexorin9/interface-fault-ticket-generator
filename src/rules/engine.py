"""
Rules engine for classifying interface fault logs.

This module implements the core classification logic that maps error codes
to business semantics, determines responsibility, and generates troubleshooting steps.
"""
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any

from ..adapters.base import LogEntry
from .error_code_map import get_error_code_info, ErrorCodeInfo, ERROR_CODE_DEFINITIONS
from .responsibility_map import get_responsibility, ResponsibilityInfo
from .topology import (
    get_system_node,
    get_upstream_systems,
    get_downstream_systems,
    is_leaf_system,
    is_root_system,
    SYSTEM_TOPOLOGY
)
from .topology_sorter import SystemTopologySorter
from .confidence import evaluate_confidence, ConfidenceResult as ConfidenceInfo
from .loader import get_global_loader, merge_error_codes


@dataclass
class ClassificationResult:
    """Result of a log entry classification."""
    log_entry: LogEntry
    business_semantic: str
    error_description: str
    priority: str  # P1, P2, P3, P4
    responsibility_party: str
    responsibility_team: str
    responsibility_contact: str
    troubleshooting_steps: List[str] = field(default_factory=list)
    confidence: str = 'high'  # high, medium, low
    diagnosis_order: int = 0
    notes: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        return {
            'timestamp': self.log_entry.timestamp.isoformat() if self.log_entry.timestamp else None,
            'level': self.log_entry.level,
            'error_code': self.log_entry.error_code,
            'source_system': self.log_entry.source_system,
            'target_system': self.log_entry.target_system,
            'business_semantic': self.business_semantic,
            'error_description': self.error_description,
            'priority': self.priority,
            'responsibility_party': self.responsibility_party,
            'responsibility_team': self.responsibility_team,
            'responsibility_contact': self.responsibility_contact,
            'troubleshooting_steps': self.troubleshooting_steps,
            'confidence': self.confidence,
            'diagnosis_order': self.diagnosis_order,
            'notes': self.notes
        }


class RulesEngine:
    """
    Core rules engine for classifying interface fault logs.

    The engine takes a LogEntry and returns a ClassificationResult with:
    - Business semantic mapping
    - Responsibility assignment
    - Troubleshooting steps
    - Priority
    - Confidence level
    """

    def __init__(self):
        self.topology_sorter = SystemTopologySorter(SYSTEM_TOPOLOGY)
        self._check_circular_deps()

    def _check_circular_deps(self):
        """Log warning if circular dependencies detected."""
        cycles = self.topology_sorter.detect_cycles()
        if cycles:
            print(f"Warning: Circular dependencies detected in topology: {cycles}")

    def _get_merged_error_codes(self) -> Dict[str, Any]:
        """Get error codes merged with custom rules."""
        custom_loader = get_global_loader()
        custom_codes = custom_loader.get_custom_error_codes()
        if custom_codes:
            # Convert custom codes to ErrorCodeInfo format
            builtin_codes = {}
            for code, info in ERROR_CODE_DEFINITIONS.items():
                builtin_codes[code] = {
                    'code': info.code,
                    'business_semantic': info.business_semantic,
                    'description': info.description,
                    'default_priority': info.default_priority
                }
            merged = merge_error_codes(builtin_codes, custom_codes)
            return merged
        else:
            # Return default format
            return {code: {
                'code': info.code,
                'business_semantic': info.business_semantic,
                'description': info.description,
                'default_priority': info.default_priority
            } for code, info in ERROR_CODE_DEFINITIONS.items()}

    def classify(self, log_entry: LogEntry) -> ClassificationResult:
        """
        Classify a log entry and return a structured result.

        Args:
            log_entry: The log entry to classify

        Returns:
            ClassificationResult with business semantics, responsibility, and troubleshooting steps
        """
        # Get merged error codes (builtin + custom)
        all_error_codes = self._get_merged_error_codes()

        # Get error code info using merged codes
        code_upper = (log_entry.error_code or 'UNKNOWN').upper()
        error_info_raw = all_error_codes.get(code_upper)

        if error_info_raw:
            business_semantic = error_info_raw.get('business_semantic', '未知错误')
            error_description = error_info_raw.get('description', '无法识别的错误类型')
            priority = error_info_raw.get('default_priority', 'P4')
        else:
            business_semantic = '未知错误'
            error_description = '无法识别的错误类型'
            priority = 'P4'

        # Get error code info
        error_info = get_error_code_info(log_entry.error_code or 'UNKNOWN')

        # Get responsibility info for source system
        resp_info = get_responsibility(log_entry.source_system)

        # Generate troubleshooting steps
        steps = self._generate_troubleshooting_steps(log_entry, error_info, resp_info)

        # Calculate confidence
        confidence = self._calculate_confidence(log_entry, error_info)

        # Determine diagnosis order
        diagnosis_order = self._determine_diagnosis_order(log_entry)

        # Generate notes
        notes = self._generate_notes(log_entry, error_info, resp_info)

        return ClassificationResult(
            log_entry=log_entry,
            business_semantic=business_semantic,
            error_description=error_description,
            priority=priority,
            responsibility_party=resp_info.party,
            responsibility_team=resp_info.team,
            responsibility_contact=resp_info.contact,
            troubleshooting_steps=steps,
            confidence=confidence,
            diagnosis_order=diagnosis_order,
            notes=notes
        )

    def classify_batch(self, log_entries: List[LogEntry]) -> List[ClassificationResult]:
        """
        Classify multiple log entries and sort them by diagnosis order.

        Args:
            log_entries: List of log entries to classify

        Returns:
            List of ClassificationResults sorted by diagnosis order
        """
        results = [self.classify(entry) for entry in log_entries]

        # Group by diagnosis order
        results.sort(key=lambda r: (r.diagnosis_order, r.priority))

        return results

    def classify_batch_parallel(
        self,
        log_entries: List[LogEntry],
        max_workers: int = 4
    ) -> List[ClassificationResult]:
        """
        Classify multiple log entries in parallel using multiprocessing.

        Args:
            log_entries: List of log entries to classify
            max_workers: Maximum number of worker processes (default: 4)

        Returns:
            List of ClassificationResults sorted by diagnosis order
        """
        if len(log_entries) < 100:
            # For small batches, use sequential processing
            return self.classify_batch(log_entries)

        def classify_single(entry: LogEntry) -> ClassificationResult:
            """Helper function to classify a single entry (must be top-level for pickling)."""
            engine = RulesEngine()
            return engine.classify(entry)

        results = []
        with ProcessPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(classify_single, entry): entry for entry in log_entries}
            for future in as_completed(futures):
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    # Fall back to sequential on error
                    entry = futures[future]
                    result = self.classify(entry)
                    results.append(result)

        # Sort by diagnosis order and priority
        results.sort(key=lambda r: (r.diagnosis_order, r.priority))

        return results

    def _generate_troubleshooting_steps(
        self,
        log_entry: LogEntry,
        error_info: Optional[ErrorCodeInfo],
        resp_info: ResponsibilityInfo
    ) -> List[str]:
        """Generate troubleshooting steps based on error type and system."""
        steps = []

        # Get upstream systems for context
        upstream = get_upstream_systems(log_entry.source_system)

        # Add error-specific steps based on error code
        error_code = (log_entry.error_code or '').upper()

        if error_code == 'TIMEOUT':
            steps.append(f"1. 检查 {log_entry.target_system} 服务是否正常运行")
            steps.append("2. 检查网络连通性（ping/telnet）")
            steps.append("3. 检查目标系统负载和响应时间")
            steps.append("4. 查看目标系统日志确认超时原因")
            if upstream:
                steps.append(f"5. 检查上游系统 {', '.join(upstream)} 是否有异常")
        elif error_code == 'AUTH_FAIL':
            steps.append("1. 检查接口调用凭证（token/key/证书）是否有效")
            steps.append("2. 确认接口权限配置是否正确")
            steps.append("3. 检查目标系统是否更新了认证策略")
            steps.append("4. 确认时间同步服务是否正常（证书校验依赖时间）")
        elif error_code == 'CONNECTION_REFUSED':
            steps.append(f"1. 确认 {log_entry.target_system} 服务已启动")
            steps.append("2. 检查端口监听状态")
            steps.append("3. 检查防火墙规则是否阻断")
            steps.append("4. 确认目标系统访问白名单配置")
        elif error_code == 'SCHEMA_MISMATCH':
            steps.append("1. 对比接口文档确认字段定义")
            steps.append("2. 检查数据发送方字段格式是否合规")
            steps.append("3. 确认双方接口版本是否一致")
            steps.append("4. 检查是否有字段类型或长度不匹配")
        elif error_code == 'NULL_POINTER':
            steps.append("1. 查看完整堆栈信息定位空指针位置")
            steps.append("2. 检查接口请求参数是否完整")
            steps.append("3. 确认目标系统版本是否有已知Bug")
            steps.append("4. 联系厂商技术支持协助排查")
        elif error_code == 'SERVICE_UNAVAILABLE':
            steps.append(f"1. 确认 {log_entry.target_system} 服务状态")
            steps.append("2. 检查是否有计划内维护公告")
            steps.append("3. 检查服务进程和资源使用情况")
            steps.append("4. 确认是否达到并发上限或熔断阈值")
        else:
            steps.append(f"1. 收集完整日志和时间戳信息")
            steps.append("2. 检查 {log_entry.source_system} 与 {log_entry.target_system} 通信状态")
            steps.append("3. 查看双方系统最近变更记录")
            steps.append("4. 如持续出现，联系厂商技术支持")

        # Add responsibility-specific steps
        steps.append(f"【责任方】{resp_info.party} - {resp_info.team}")
        if resp_info.contact:
            steps.append(f"【联系方式】{resp_info.contact}")

        return steps

    def _calculate_confidence(
        self,
        log_entry: LogEntry,
        error_info: Optional[ErrorCodeInfo]
    ) -> str:
        """Calculate classification confidence using the confidence evaluator."""
        confidence_result = evaluate_confidence(
            log_entry=log_entry,
            error_info=error_info,
            resp_info=None,
            system_known=log_entry.source_system.upper() in SYSTEM_TOPOLOGY,
            has_fuzzy_match=False
        )
        return confidence_result.level

    def _determine_diagnosis_order(self, log_entry: LogEntry) -> int:
        """
        Determine diagnosis order for this log entry.

        Returns:
            Integer indicating priority (lower = check first)
        """
        # Leaf systems (no downstream dependencies) should be checked first
        # as problems there won't cascade to other systems

        source = log_entry.source_system.upper()
        target = log_entry.target_system.upper()

        # Systems not in topology get highest order (checked last)
        if source not in SYSTEM_TOPOLOGY:
            return 100
        if target not in SYSTEM_TOPOLOGY:
            return 100

        # Root systems (like MEDICAL_INSURANCE) checked first
        if is_root_system(source):
            return 1
        if is_leaf_system(source):
            return 50  # Leaf systems checked later

        # Central systems like HIS checked after edge systems
        if source == 'HIS':
            return 80

        # Default order
        return 30

    def _generate_notes(
        self,
        log_entry: LogEntry,
        error_info: Optional[ErrorCodeInfo],
        resp_info: ResponsibilityInfo
    ) -> List[str]:
        """Generate additional notes for the classification."""
        notes = []

        # Add note if error code is unknown
        if not error_info or error_info.code == 'UNKNOWN':
            notes.append('无法识别的错误码，建议人工复核')

        # Add note about low confidence
        if not error_info or error_info.code == 'UNKNOWN':
            notes.append('建议收集更多日志信息以便准确定位')

        # Add note about system dependency context
        upstream = get_upstream_systems(log_entry.source_system)
        downstream = get_downstream_systems(log_entry.source_system)

        if upstream:
            notes.append(f'上游系统: {", ".join(upstream)}，故障可能向上游追溯')
        if downstream:
            notes.append(f'下游系统: {", ".join(downstream)}，故障可能影响下游')

        # Add note about priority escalation
        if error_info and error_info.default_priority == 'P1':
            notes.append('P1级问题，建议立即处理并通知负责人')

        return notes