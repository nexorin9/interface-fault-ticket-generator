"""
System/subystem to responsibility mapping rules.
"""
from dataclasses import dataclass
from typing import Dict, List, Set


@dataclass
class ResponsibilityInfo:
    """Information about a responsible party."""
    party: str  # 责任方名称
    team: str   # 负责团队
    contact: str  # 联系方式占位
    description: str


# System to responsibility mapping
SYSTEM_RESPONSIBILITY: Dict[str, ResponsibilityInfo] = {
    # HIS - 医院信息系统
    'HIS': ResponsibilityInfo(
        party='信息科',
        team='HIS维护组',
        contact='his-support@hospital.local',
        description='负责HIS系统日常运维'
    ),
    # EMR - 电子病历系统
    'EMR': ResponsibilityInfo(
        party='信息科',
        team='EMR维护组',
        contact='emr-support@hospital.local',
        description='负责电子病历系统运维'
    ),
    # LIS - 检验信息系统
    'LIS': ResponsibilityInfo(
        party='检验科/信息科',
        team='LIS维护组',
        contact='lis-support@hospital.local',
        description='负责LIS系统运维，检验科协助业务支持'
    ),
    # PACS - 影像存档与通信系统
    'PACS': ResponsibilityInfo(
        party='放射科/信息科',
        team='PACS维护组',
        contact='pacs-support@hospital.local',
        description='负责PACS系统运维，放射科协助业务支持'
    ),
    # RIS - 放射信息系统
    'RIS': ResponsibilityInfo(
        party='放射科/信息科',
        team='RIS维护组',
        contact='ris-support@hospital.local',
        description='负责RIS系统运维'
    ),
    # 药房系统
    'PHARMACY': ResponsibilityInfo(
        party='药剂科/信息科',
        team='药房系统组',
        contact='pharmacy-support@hospital.local',
        description='负责药房管理系统运维'
    ),
    # 医保系统
    'MEDICAL_INSURANCE': ResponsibilityInfo(
        party='医保办/信息科',
        team='医保系统组',
        contact='mi-support@hospital.local',
        description='负责医保接口运维'
    ),
    # 门诊系统
    'OUTPATIENT': ResponsibilityInfo(
        party='信息科',
        team='门诊系统组',
        contact='outpatient-support@hospital.local',
        description='负责门诊相关系统运维'
    ),
    # 住院系统
    'INPATIENT': ResponsibilityInfo(
        party='信息科',
        team='住院系统组',
        contact='inpatient-support@hospital.local',
        description='负责住院相关系统运维'
    ),
    # 心电系统
    'ECG': ResponsibilityInfo(
        party='心电图室/信息科',
        team='心电系统组',
        contact='ecg-support@hospital.local',
        description='负责心电系统运维'
    ),
    # 超声系统
    'ULTRASOUND': ResponsibilityInfo(
        party='超声科/信息科',
        team='超声系统组',
        contact='ultrasound-support@hospital.local',
        description='负责超声系统运维'
    ),
    # 内镜系统
    'ENDOSCOPY': ResponsibilityInfo(
        party='内镜室/信息科',
        team='内镜系统组',
        contact='endoscopy-support@hospital.local',
        description='负责内镜系统运维'
    ),
    # 手术麻醉系统
    'AIMS': ResponsibilityInfo(
        party='手术室/信息科',
        team='手术麻醉系统组',
        contact='aims-support@hospital.local',
        description='负责手术麻醉系统运维'
    ),
    # 重症监护系统
    'ICU': ResponsibilityInfo(
        party='ICU/信息科',
        team='ICU系统组',
        contact='icu-support@hospital.local',
        description='负责重症监护系统运维'
    ),
    # 输血系统
    'BLOOD': ResponsibilityInfo(
        party='输血科/信息科',
        team='输血系统组',
        contact='blood-support@hospital.local',
        description='负责输血系统运维'
    ),
    # 病理系统
    'PATHOLOGY': ResponsibilityInfo(
        party='病理科/信息科',
        team='病理系统组',
        contact='pathology-support@hospital.local',
        description='负责病理系统运维'
    ),
    # 体检系统
    'PE': ResponsibilityInfo(
        party='体检科/信息科',
        team='体检系统组',
        contact='pe-support@hospital.local',
        description='负责体检系统运维'
    ),
    # 区域平台/数据中心
    'REGIONAL': ResponsibilityInfo(
        party='信息科/区域数据中心',
        team='区域平台组',
        contact='regional-support@hospital.local',
        description='负责区域医疗平台运维'
    ),
    # 未知系统
    'UNKNOWN': ResponsibilityInfo(
        party='信息科',
        team='综合运维组',
        contact='info-support@hospital.local',
        description='待确认责任方，需进一步分析'
    ),
}


def get_responsibility(system: str) -> ResponsibilityInfo:
    """
    Get responsibility info for a system.

    Args:
        system: System name (case-insensitive)

    Returns:
        ResponsibilityInfo for the system
    """
    return SYSTEM_RESPONSIBILITY.get(system.upper(), SYSTEM_RESPONSIBILITY['UNKNOWN'])


def get_all_systems() -> List[str]:
    """Get list of all known systems."""
    return [s for s in SYSTEM_RESPONSIBILITY.keys() if s != 'UNKNOWN']