"""
System dependency topology for fault diagnosis ordering.

This module defines which systems depend on which upstream systems,
so that when a fault occurs, we can prioritize checking systems
that have no upstream dependencies (leaf nodes) first.
"""
from dataclasses import dataclass
from typing import Dict, List, Set


@dataclass
class SystemNode:
    """A node in the system dependency graph."""
    name: str
    depends_on: List[str]  # Systems this node depends on (upstream)
    description: str


# System dependency topology
# Key: system name, Value: list of systems it depends on (upstream)
SYSTEM_TOPOLOGY: Dict[str, SystemNode] = {
    # HIS is typically the central hub, depends on many
    'HIS': SystemNode(
        name='HIS',
        depends_on=['MEDICAL_INSURANCE'],  # HIS depends on medical insurance for billing
        description='医院信息系统 - 核心业务系统'
    ),
    # EMR depends on HIS for patient data
    'EMR': SystemNode(
        name='EMR',
        depends_on=['HIS'],
        description='电子病历系统'
    ),
    # LIS sends results to HIS
    'LIS': SystemNode(
        name='LIS',
        depends_on=['HIS'],  # LIS hooks into HIS for result delivery
        description='检验信息系统'
    ),
    # PACS sends images to HIS
    'PACS': SystemNode(
        name='PACS',
        depends_on=['HIS'],
        description='影像存档与通信系统'
    ),
    # RIS depends on PACS
    'RIS': SystemNode(
        name='RIS',
        depends_on=['PACS', 'HIS'],
        description='放射信息系统'
    ),
    # Pharmacy system
    'PHARMACY': SystemNode(
        name='PHARMACY',
        depends_on=['HIS'],
        description='药房管理系统'
    ),
    # Medical Insurance
    'MEDICAL_INSURANCE': SystemNode(
        name='MEDICAL_INSURANCE',
        depends_on=[],  # External system, no internal dependencies
        description='医保系统（外部）'
    ),
    # Outpatient system
    'OUTPATIENT': SystemNode(
        name='OUTPATIENT',
        depends_on=['HIS', 'MEDICAL_INSURANCE'],
        description='门诊系统'
    ),
    # Inpatient system
    'INPATIENT': SystemNode(
        name='INPATIENT',
        depends_on=['HIS', 'MEDICAL_INSURANCE'],
        description='住院系统'
    ),
    # ECG system
    'ECG': SystemNode(
        name='ECG',
        depends_on=['HIS'],
        description='心电图系统'
    ),
    # Ultrasound system
    'ULTRASOUND': SystemNode(
        name='ULTRASOUND',
        depends_on=['HIS'],
        description='超声系统'
    ),
    # Endoscopy system
    'ENDOSCOPY': SystemNode(
        name='ENDOSCOPY',
        depends_on=['HIS'],
        description='内镜系统'
    ),
    # Anesthesia Information Management System
    'AIMS': SystemNode(
        name='AIMS',
        depends_on=['HIS', 'EMR'],
        description='手术麻醉系统'
    ),
    # ICU system
    'ICU': SystemNode(
        name='ICU',
        depends_on=['HIS', 'EMR'],
        description='重症监护系统'
    ),
    # Blood bank system
    'BLOOD': SystemNode(
        name='BLOOD',
        depends_on=['HIS', 'EMR'],
        description='输血管理系统'
    ),
    # Pathology system
    'PATHOLOGY': SystemNode(
        name='PATHOLOGY',
        depends_on=['HIS'],
        description='病理系统'
    ),
    # Physical Examination system
    'PE': SystemNode(
        name='PE',
        depends_on=['HIS'],
        description='体检系统'
    ),
    # Regional platform
    'REGIONAL': SystemNode(
        name='REGIONAL',
        depends_on=['HIS', 'EMR', 'LIS', 'PACS'],  # Aggregates from multiple systems
        description='区域医疗平台'
    ),
}


def get_system_node(system: str) -> SystemNode:
    """
    Get system node information.

    Args:
        system: System name (case-insensitive)

    Returns:
        SystemNode for the system
    """
    return SYSTEM_TOPOLOGY.get(system.upper(), SystemNode(
        name=system.upper(),
        depends_on=[],
        description='未知系统'
    ))


def get_downstream_systems(system: str) -> List[str]:
    """
    Get all systems that depend on the given system (downstream).

    Args:
        system: System name

    Returns:
        List of systems that depend on this system
    """
    downstream = []
    system_upper = system.upper()
    for name, node in SYSTEM_TOPOLOGY.items():
        if system_upper in [dep.upper() for dep in node.depends_on]:
            downstream.append(name)
    return downstream


def get_upstream_systems(system: str) -> List[str]:
    """
    Get all systems that the given system depends on (upstream).

    Args:
        system: System name

    Returns:
        List of systems this system depends on
    """
    node = get_system_node(system)
    return node.depends_on


def is_leaf_system(system: str) -> bool:
    """
    Check if system is a leaf node (no downstream dependencies).

    Args:
        system: System name

    Returns:
        True if no other systems depend on this system
    """
    return len(get_downstream_systems(system)) == 0


def is_root_system(system: str) -> bool:
    """
    Check if system is a root node (has no upstream dependencies).

    Args:
        system: System name

    Returns:
        True if this system has no dependencies
    """
    return len(get_upstream_systems(system)) == 0