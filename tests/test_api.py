"""Test API functionality."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.api.main import app
from src.api.models import AnalyzeRequest, LogEntryRequest

def test_models():
    """Test that models can be imported."""
    print("Models imported successfully")
    print("LogEntryRequest fields:", LogEntryRequest.__fields__.keys())
    print("AnalyzeRequest fields:", AnalyzeRequest.__fields__.keys())

def test_rules_engine():
    """Test that rules engine works."""
    from src.adapters.base import LogEntry
    from datetime import datetime

    log = LogEntry(
        timestamp=datetime.now(),
        level="ERROR",
        error_code="TIMEOUT",
        source_system="HIS",
        target_system="EMR",
        message="Connection timeout",
        raw_line="Connection timeout"
    )

    from src.rules.engine import RulesEngine
    engine = RulesEngine()
    result = engine.classify(log)
    print("Classification result:", result.business_semantic)
    print("Confidence:", result.confidence)

if __name__ == "__main__":
    test_models()
    print("---")
    test_rules_engine()