"""
FastAPI web service for interface fault ticket generation.
"""
from typing import List, Optional
from datetime import datetime
import os

from fastapi import FastAPI, HTTPException, Security
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import APIKeyHeader

import sys
import os as os_module

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.adapters.base import LogEntry
from src.rules.engine import RulesEngine
from src.ticket_generator import create_ticket

from .models import (
    AnalyzeRequest,
    AnalyzeResponse,
    ClassificationResultResponse,
    SystemInfo,
    SystemsResponse
)

# API Key authentication
API_KEY_NAME = "X-API-Key"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)

# Get API key from environment or config
def get_valid_api_keys() -> set:
    """Get valid API keys from environment variable (comma-separated)."""
    keys_str = os.getenv("API_KEYS", os.getenv("INTERFACE_TICKET_API_KEY", ""))
    if not keys_str:
        # Return empty set - API key checking disabled if no key configured
        return set()
    return set(k.strip() for k in keys_str.split(",") if k.strip())

VALID_API_KEYS = get_valid_api_keys()


async def verify_api_key(api_key: Optional[str] = Security(api_key_header)) -> str:
    """Verify API key. If no keys configured, allow all requests."""
    if not VALID_API_KEYS:
        # No API keys configured, allow all
        return "no-auth"
    if api_key is None:
        raise HTTPException(
            status_code=401,
            detail="Missing API Key. Provide X-API-Key header."
        )
    if api_key not in VALID_API_KEYS:
        raise HTTPException(
            status_code=403,
            detail="Invalid API Key."
        )
    return api_key

app = FastAPI(
    title="接口故障工单生成器 API",
    description="对接 HIS/EMR/LIS/PACS 接口日志，自动归类为「业务语义+责任方+排查顺序」，生成结构化工单。",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize rules engine
rules_engine = RulesEngine()


def log_entry_from_request(req: dict) -> LogEntry:
    """Convert request model to LogEntry."""
    timestamp = req.get('timestamp')
    if isinstance(timestamp, str):
        timestamp = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
    elif timestamp is None:
        timestamp = datetime.now()

    return LogEntry(
        timestamp=timestamp,
        level=req.get('level', 'ERROR'),
        error_code=req.get('error_code'),
        source_system=req.get('source_system', 'UNKNOWN'),
        target_system=req.get('target_system', 'UNKNOWN'),
        message=req.get('message', ''),
        raw_line=req.get('raw_line', req.get('message', ''))
    )


def classification_to_response(
    classification: dict,
    return_format: str = 'json'
) -> ClassificationResultResponse:
    """Convert classification result to response model."""
    # Generate formatted ticket if requested
    formatted_ticket = None
    if return_format and return_format != 'json':
        formatted_ticket = create_ticket(classification, return_format)

    return ClassificationResultResponse(
        timestamp=classification.get('timestamp'),
        level=classification.get('level', 'ERROR'),
        error_code=classification.get('error_code'),
        source_system=classification.get('source_system', 'UNKNOWN'),
        target_system=classification.get('target_system'),
        business_semantic=classification.get('business_semantic', '未知'),
        error_description=classification.get('error_description', ''),
        priority=classification.get('priority', 'P4'),
        responsibility_party=classification.get('responsibility_party', '待确认'),
        responsibility_team=classification.get('responsibility_team', ''),
        responsibility_contact=classification.get('responsibility_contact'),
        troubleshooting_steps=classification.get('troubleshooting_steps', []),
        confidence=classification.get('confidence', 'medium'),
        diagnosis_order=classification.get('diagnosis_order', 0),
        notes=classification.get('notes', []),
        formatted_ticket=formatted_ticket
    )


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "interface-fault-ticket-generator",
        "version": "1.0.0"
    }


@app.get("/systems", response_model=SystemsResponse, dependencies=[Security(verify_api_key)])
async def get_systems():
    """
    Return list of supported systems and their responsibility mappings.
    """
    from src.rules.topology import SYSTEM_TOPOLOGY
    from src.rules.responsibility_map import RESPONSIBILITY_MAP

    systems = []
    for name, node in SYSTEM_TOPOLOGY.items():
        from src.rules.responsibility_map import SYSTEM_RESPONSIBILITY
        resp = SYSTEM_RESPONSIBILITY.get(name, SYSTEM_RESPONSIBILITY.get('UNKNOWN', {}))
        systems.append(SystemInfo(
            name=name,
            description=node.description if hasattr(node, 'description') else name,
            party=resp.party if hasattr(resp, 'party') else '未知',
            team=resp.team if hasattr(resp, 'team') else '未知'
        ))

    return SystemsResponse(systems=systems)


@app.post("/analyze", response_model=AnalyzeResponse, dependencies=[Security(verify_api_key)])
async def analyze_logs(request: AnalyzeRequest):
    """
    Analyze log entries and return classification results with formatted tickets.

    Args:
        request: AnalyzeRequest containing list of logs and output format

    Returns:
        AnalyzeResponse with classification results
    """
    if not request.logs:
        raise HTTPException(status_code=400, detail="logs array cannot be empty")

    results = []
    for log_req in request.logs:
        try:
            # Convert to LogEntry
            log_entry = log_entry_from_request(log_req.dict())

            # Classify
            classification = rules_engine.classify(log_entry)

            # Convert to dict for ticket generator
            class_dict = classification.to_dict()
            class_dict['original_message'] = log_entry.message

            # Convert to response format
            resp = classification_to_response(class_dict, request.return_format)
            results.append(resp)

        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error processing log entry: {str(e)}"
            )

    return AnalyzeResponse(
        total=len(results),
        results=results
    )


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "接口故障工单生成器",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc"
    }


@app.get("/api/v1/endpoints")
async def api_endpoints():
    """
    API 端点说明文档。
    返回所有可用端点的简要说明。
    """
    return {
        "version": "1.0.0",
        "base_url": "/",
        "endpoints": [
            {
                "path": "/health",
                "method": "GET",
                "description": "健康检查，无需认证",
                "authentication": False
            },
            {
                "path": "/systems",
                "method": "GET",
                "description": "获取支持的系统列表及责任方映射",
                "authentication": True
            },
            {
                "path": "/analyze",
                "method": "POST",
                "description": "分析日志并返回分类结果和格式化工单",
                "authentication": True,
                "request_body": {
                    "logs": "日志条目列表",
                    "return_format": "输出格式 (json/csv/md/text)"
                }
            },
            {
                "path": "/docs",
                "method": "GET",
                "description": "Swagger UI 交互式文档",
                "authentication": False
            },
            {
                "path": "/redoc",
                "method": "GET",
                "description": "ReDoc 文档页面",
                "authentication": False
            }
        ],
        "authentication": {
            "type": "API Key",
            "header": "X-API-Key",
            "description": "通过环境变量 API_KEYS 或 INTERFACE_TICKET_API_KEY 设置"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)