"""
Error code to business semantic mapping rules.
"""
from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class ErrorCodeInfo:
    """Information about an error code."""
    code: str
    business_semantic: str
    description: str
    default_priority: str  # P1, P2, P3, P4


# Predefined error codes with their business semantics
ERROR_CODE_DEFINITIONS: Dict[str, ErrorCodeInfo] = {
    'TIMEOUT': ErrorCodeInfo(
        code='TIMEOUT',
        business_semantic='接口响应超时',
        description='目标系统未在规定时间内响应',
        default_priority='P2'
    ),
    'AUTH_FAIL': ErrorCodeInfo(
        code='AUTH_FAIL',
        business_semantic='认证失败',
        description='身份认证或授权校验失败',
        default_priority='P1'
    ),
    'SCHEMA_MISMATCH': ErrorCodeInfo(
        code='SCHEMA_MISMATCH',
        business_semantic='数据格式不匹配',
        description='接口数据字段格式或类型与预期不符',
        default_priority='P3'
    ),
    'NULL_POINTER': ErrorCodeInfo(
        code='NULL_POINTER',
        business_semantic='空指针异常',
        description='程序执行时遇到空引用',
        default_priority='P2'
    ),
    'CONNECTION_REFUSED': ErrorCodeInfo(
        code='CONNECTION_REFUSED',
        business_semantic='连接被拒绝',
        description='无法建立网络连接',
        default_priority='P1'
    ),
    'CONNECTION_TIMEOUT': ErrorCodeInfo(
        code='CONNECTION_TIMEOUT',
        business_semantic='连接超时',
        description='建立连接时超时',
        default_priority='P2'
    ),
    'SERVICE_UNAVAILABLE': ErrorCodeInfo(
        code='SERVICE_UNAVAILABLE',
        business_semantic='服务不可用',
        description='目标服务未启动或维护中',
        default_priority='P1'
    ),
    'INVALID_PARAM': ErrorCodeInfo(
        code='INVALID_PARAM',
        business_semantic='参数错误',
        description='请求参数不符合接口规范',
        default_priority='P3'
    ),
    'DATA_MISSING': ErrorCodeInfo(
        code='DATA_MISSING',
        business_semantic='数据缺失',
        description='必需的数据字段为空或缺失',
        default_priority='P3'
    ),
    'FORMAT_ERROR': ErrorCodeInfo(
        code='FORMAT_ERROR',
        business_semantic='格式错误',
        description='数据格式不符合接口协议',
        default_priority='P3'
    ),
    'DUPLICATE_KEY': ErrorCodeInfo(
        code='DUPLICATE_KEY',
        business_semantic='主键冲突',
        description='插入数据主键已存在',
        default_priority='P3'
    ),
    'FOREIGN_KEY_VIOLATION': ErrorCodeInfo(
        code='FOREIGN_KEY_VIOLATION',
        business_semantic='外键约束错误',
        description='关联数据不存在或已删除',
        default_priority='P3'
    ),
    'PERMISSION_DENIED': ErrorCodeInfo(
        code='PERMISSION_DENIED',
        business_semantic='权限不足',
        description='当前用户无权执行此操作',
        default_priority='P2'
    ),
    'RATE_LIMIT': ErrorCodeInfo(
        code='RATE_LIMIT',
        business_semantic='请求频率超限',
        description='接口调用频率超出限制',
        default_priority='P3'
    ),
    'NETWORK_ERROR': ErrorCodeInfo(
        code='NETWORK_ERROR',
        business_semantic='网络错误',
        description='网络通信过程中发生错误',
        default_priority='P2'
    ),
    'UNKNOWN': ErrorCodeInfo(
        code='UNKNOWN',
        business_semantic='未知错误',
        description='无法分类的未知错误',
        default_priority='P4'
    ),
}


def get_error_code_info(code: str) -> Optional[ErrorCodeInfo]:
    """
    Get error code information by code string.

    Args:
        code: Error code string (case-insensitive)

    Returns:
        ErrorCodeInfo if found, None otherwise
    """
    return ERROR_CODE_DEFINITIONS.get(code.upper())


def get_all_error_codes() -> List[str]:
    """Get list of all known error codes."""
    return list(ERROR_CODE_DEFINITIONS.keys())