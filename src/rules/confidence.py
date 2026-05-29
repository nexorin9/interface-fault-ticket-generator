"""
Confidence evaluation for classification results.

This module provides confidence scoring for the rules engine classification.
Confidence levels: high, medium, low
"""
from dataclasses import dataclass
from typing import Optional


class ConfidenceLevel:
    """Confidence level constants."""
    HIGH = 'high'
    MEDIUM = 'medium'
    LOW = 'low'


@dataclass
class ConfidenceResult:
    """Result of confidence evaluation."""
    level: str  # high, medium, low
    score: float  # 0.0 to 1.0
    reasons: list
    suggestions: list

    def to_dict(self) -> dict:
        return {
            'level': self.level,
            'score': self.score,
            'reasons': self.reasons,
            'suggestions': self.suggestions
        }


class ConfidenceEvaluator:
    """
    Evaluates classification confidence based on multiple factors.

    Confidence is determined by:
    1. Error code match quality (exact match = high, fuzzy = medium, no match = low)
    2. System known in topology (known = higher, unknown = lower)
    3. Rule coverage completeness
    """

    # Score thresholds
    HIGH_THRESHOLD = 0.8
    MEDIUM_THRESHOLD = 0.4

    def evaluate(
        self,
        log_entry,
        error_info,
        resp_info=None,
        system_known: bool = False,
        has_fuzzy_match: bool = False
    ) -> ConfidenceResult:
        """
        Evaluate confidence for a classification result.

        Args:
            log_entry: The log entry being classified
            error_info: Error code info if matched
            resp_info: Responsibility info if matched
            system_known: Whether the source system is in our topology
            has_fuzzy_match: Whether a fuzzy/regex match was used

        Returns:
            ConfidenceResult with level, score, reasons and suggestions
        """
        score = 0.0
        reasons = []
        suggestions = []

        # Factor 1: Error code match quality (0-0.5 points)
        if error_info:
            if error_info.code != 'UNKNOWN':
                if has_fuzzy_match:
                    # Fuzzy match still counts but lower
                    score += 0.4
                    reasons.append('错误码模糊匹配')
                else:
                    # Exact match
                    score += 0.5
                    reasons.append('错误码精确匹配')
            else:
                reasons.append('错误码未知')
                suggestions.append('建议人工复核，收集更多日志信息')
        else:
            score -= 0.2
            reasons.append('未找到错误码定义')
            suggestions.append('建议添加该错误码的规则定义')

        # Factor 2: System known in topology (0-0.3 points)
        if system_known:
            score += 0.3
            reasons.append('系统已知拓扑')
        else:
            score += 0.0
            reasons.append('系统不在拓扑图中')
            suggestions.append('建议补充系统拓扑信息')

        # Factor 3: Responsibility mapping (0-0.2 points)
        if resp_info and resp_info.party != '信息科':
            score += 0.1
            reasons.append('有明确责任方')

        # Normalize score to 0-1 range
        score = max(0.0, min(1.0, score))

        # Determine level
        if score >= self.HIGH_THRESHOLD:
            level = 'high'
        elif score >= self.MEDIUM_THRESHOLD:
            level = 'medium'
        else:
            level = 'low'
            if '建议人工复核' not in suggestions:
                suggestions.append('置信度低，建议人工复核')

        return ConfidenceResult(
            level=level,
            score=score,
            reasons=reasons,
            suggestions=suggestions
        )

    def evaluate_from_error_info_only(self, log_entry, error_info) -> ConfidenceResult:
        """
        Simplified evaluation based primarily on error code match.

        This is used when full topology/responsibility info is not available.
        """
        from .topology import SYSTEM_TOPOLOGY

        system_known = log_entry.source_system.upper() in SYSTEM_TOPOLOGY

        return self.evaluate(
            log_entry=log_entry,
            error_info=error_info,
            resp_info=None,
            system_known=system_known,
            has_fuzzy_match=False
        )


# Global evaluator instance
_evaluator: Optional[ConfidenceEvaluator] = None


def get_evaluator() -> ConfidenceEvaluator:
    """Get the global confidence evaluator instance."""
    global _evaluator
    if _evaluator is None:
        _evaluator = ConfidenceEvaluator()
    return _evaluator


def evaluate_confidence(
    log_entry,
    error_info,
    resp_info=None,
    system_known: bool = False,
    has_fuzzy_match: bool = False
) -> ConfidenceResult:
    """
    Convenience function to evaluate confidence.

    Returns:
        ConfidenceResult with level ('high', 'medium', 'low'), score, reasons and suggestions
    """
    evaluator = get_evaluator()
    return evaluator.evaluate(
        log_entry=log_entry,
        error_info=error_info,
        resp_info=resp_info,
        system_known=system_known,
        has_fuzzy_match=has_fuzzy_match
    )