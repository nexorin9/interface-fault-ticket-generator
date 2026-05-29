"""
Pydantic models for API request and response validation.
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class LogEntryRequest(BaseModel):
    """Log entry for analysis."""
    timestamp: Optional[datetime] = None
    level: str = Field(default="ERROR", description="Log level: ERROR, WARN, INFO, DEBUG")
    error_code: Optional[str] = Field(default=None, description="Error code, e.g., TIMEOUT, AUTH_FAIL")
    source_system: str = Field(..., description="Source system name, e.g., HIS, LIS, PACS")
    target_system: Optional[str] = Field(default=None, description="Target system name")
    message: str = Field(..., description="Raw log message content")
    raw_line: Optional[str] = Field(default=None, description="Original raw log line")


class AnalyzeRequest(BaseModel):
    """Request body for /analyze endpoint."""
    logs: List[LogEntryRequest] = Field(..., description="List of log entries to analyze")
    return_format: Optional[str] = Field(default="json", description="Output format: json, csv, md, text")


class ClassificationResultResponse(BaseModel):
    """Classification result for a single log entry."""
    timestamp: Optional[str] = None
    level: str
    error_code: Optional[str] = None
    source_system: str
    target_system: Optional[str] = None
    business_semantic: str
    error_description: str
    priority: str
    responsibility_party: str
    responsibility_team: str
    responsibility_contact: Optional[str] = None
    troubleshooting_steps: List[str] = []
    confidence: str
    diagnosis_order: int = 0
    notes: List[str] = []
    formatted_ticket: Optional[str] = None


class AnalyzeResponse(BaseModel):
    """Response for /analyze endpoint."""
    total: int
    results: List[ClassificationResultResponse]


class SystemInfo(BaseModel):
    """System information."""
    name: str
    description: str
    party: str
    team: str


class SystemsResponse(BaseModel):
    """Response for /systems endpoint."""
    systems: List[SystemInfo]