"""
System health score calculator.

Calculates health scores (0-100) for systems based on:
- Error rate
- Response time (if available)
- Success rate

Health score interpretation:
- 90-100: Excellent
- 80-89: Good
- 70-79: Fair
- 60-69: Poor
- Below 60: Critical
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from collections import defaultdict

from .adapters.base import LogEntry
from .rules.engine import ClassificationResult


@dataclass
class HealthMetric:
    """Metrics for a single system."""
    system_name: str
    total_requests: int = 0
    error_count: int = 0
    success_count: int = 0
    timeout_count: int = 0
    avg_response_time_ms: Optional[float] = None
    response_times_ms: List[float] = field(default_factory=list)

    @property
    def error_rate(self) -> float:
        """Calculate error rate (0-1)."""
        if self.total_requests == 0:
            return 0.0
        return self.error_count / self.total_requests

    @property
    def success_rate(self) -> float:
        """Calculate success rate (0-1)."""
        if self.total_requests == 0:
            return 1.0
        return self.success_count / self.total_requests

    @property
    def timeout_rate(self) -> float:
        """Calculate timeout rate (0-1)."""
        if self.total_requests == 0:
            return 0.0
        return self.timeout_count / self.total_requests


@dataclass
class SystemHealthScore:
    """Health score result for a system."""
    system_name: str
    score: int  # 0-100
    grade: str  # Excellent/Good/Fair/Poor/Critical
    metrics: HealthMetric
    issues: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        return {
            'system_name': self.system_name,
            'score': self.score,
            'grade': self.grade,
            'total_requests': self.metrics.total_requests,
            'error_rate': round(self.metrics.error_rate * 100, 2),
            'success_rate': round(self.metrics.metrics.success_rate * 100, 2),
            'timeout_rate': round(self.metrics.timeout_rate * 100, 2),
            'issues': self.issues,
            'recommendations': self.recommendations
        }


class HealthScoreCalculator:
    """
    Calculator for system health scores.

    Takes classification results and computes health scores per system.
    """

    # Score weights
    ERROR_RATE_WEIGHT = 0.4
    SUCCESS_RATE_WEIGHT = 0.4
    TIMEOUT_PENALTY_WEIGHT = 0.2

    def __init__(self):
        self.system_metrics: Dict[str, HealthMetric] = defaultdict(
            lambda: HealthMetric(system_name="")
        )

    def add_log_entry(self, log_entry: LogEntry) -> None:
        """Add a log entry to calculate metrics from."""
        # Determine the system pair key
        source = log_entry.source_system.upper()
        target = log_entry.target_system.upper()
        # For health scoring, we focus on the source system (the one having issues)
        key = source

        metrics = self.system_metrics[key]
        if not metrics.system_name:
            metrics.system_name = key

        metrics.total_requests += 1

        if log_entry.level == "ERROR":
            metrics.error_count += 1

            # Count timeouts
            if log_entry.error_code and log_entry.error_code.upper() == "TIMEOUT":
                metrics.timeout_count += 1
        elif log_entry.level == "INFO":
            metrics.success_count += 1

    def add_classification_result(self, result: ClassificationResult) -> None:
        """Add a classification result to calculate metrics from."""
        key = result.log_entry.source_system.upper()

        metrics = self.system_metrics[key]
        if not metrics.system_name:
            metrics.system_name = key

        metrics.total_requests += 1

        if result.log_entry.level == "ERROR":
            metrics.error_count += 1

            if result.log_entry.error_code and result.log_entry.error_code.upper() == "TIMEOUT":
                metrics.timeout_count += 1
        elif result.log_entry.level == "INFO":
            metrics.success_count += 1

    def add_log_entries(self, log_entries: List[LogEntry]) -> None:
        """Add multiple log entries."""
        for entry in log_entries:
            self.add_log_entry(entry)

    def add_classification_results(self, results: List[ClassificationResult]) -> None:
        """Add multiple classification results."""
        for result in results:
            self.add_classification_result(result)

    def calculate_score(self, metrics: HealthMetric) -> Tuple[int, str, List[str], List[str]]:
        """
        Calculate health score for a system.

        Returns:
            Tuple of (score, grade, issues, recommendations)
        """
        issues = []
        recommendations = []

        # Base score calculation
        # Success rate contributes positively
        success_score = metrics.success_rate * 100

        # Error rate contributes negatively
        error_score = (1 - metrics.error_rate) * 100

        # Timeout penalty
        timeout_penalty = metrics.timeout_rate * 30  # Up to 30 point penalty

        # Calculate final score
        raw_score = (
            success_score * self.SUCCESS_RATE_WEIGHT +
            error_score * self.ERROR_RATE_WEIGHT -
            timeout_penalty
        )

        # Clamp to 0-100
        score = max(0, min(100, int(raw_score)))

        # Determine grade
        if score >= 90:
            grade = "Excellent"
        elif score >= 80:
            grade = "Good"
        elif score >= 70:
            grade = "Fair"
        elif score >= 60:
            grade = "Poor"
        else:
            grade = "Critical"

        # Generate issues and recommendations
        if metrics.error_rate > 0.3:
            issues.append(f"高错误率: {metrics.error_rate * 100:.1f}%")
            recommendations.append("建议检查系统接口调用逻辑和错误处理机制")

        if metrics.timeout_rate > 0.1:
            issues.append(f"高超时率: {metrics.timeout_rate * 100:.1f}%")
            recommendations.append("建议检查网络连通性和目标系统响应时间")

        if metrics.total_requests < 5:
            issues.append(f"样本量不足: 仅 {metrics.total_requests} 条日志")
            recommendations.append("建议收集更多数据以获得准确评估")

        if score >= 90:
            recommendations.append("系统运行正常，持续监控即可")

        return score, grade, issues, recommendations

    def calculate_all_scores(self) -> List[SystemHealthScore]:
        """
        Calculate health scores for all systems.

        Returns:
            List of SystemHealthScore sorted by score ascending (worst first)
        """
        results = []

        for key, metrics in self.system_metrics.items():
            # Skip if no requests recorded
            if metrics.total_requests == 0:
                continue

            score, grade, issues, recommendations = self.calculate_score(metrics)

            results.append(SystemHealthScore(
                system_name=metrics.system_name,
                score=score,
                grade=grade,
                metrics=metrics,
                issues=issues,
                recommendations=recommendations
            ))

        # Sort by score ascending (worst systems first)
        results.sort(key=lambda x: x.score)

        return results

    def get_system_ranking(self) -> List[SystemHealthScore]:
        """Get systems ranked by health score (best first)."""
        results = self.calculate_all_scores()
        results.sort(key=lambda x: x.score, reverse=True)
        return results


def calculate_health_scores_from_results(
    results: List[ClassificationResult]
) -> List[SystemHealthScore]:
    """
    Convenience function to calculate health scores from classification results.

    Args:
        results: List of ClassificationResult from the rules engine

    Returns:
        List of SystemHealthScore sorted by score ascending (worst first)
    """
    calculator = HealthScoreCalculator()
    calculator.add_classification_results(results)
    return calculator.calculate_all_scores()


def calculate_health_scores_from_logs(
    log_entries: List[LogEntry]
) -> List[SystemHealthScore]:
    """
    Convenience function to calculate health scores from log entries.

    Args:
        log_entries: List of LogEntry from the adapters

    Returns:
        List of SystemHealthScore sorted by score ascending (worst first)
    """
    calculator = HealthScoreCalculator()
    calculator.add_log_entries(log_entries)
    return calculator.calculate_all_scores()