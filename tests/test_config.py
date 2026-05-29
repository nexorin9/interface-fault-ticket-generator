"""Tests for configuration file loading."""
import os
import pytest
import yaml
from pathlib import Path


def get_data_dir():
    """Get the data directory path."""
    return Path(__file__).parent.parent / "data"


def test_error_codes_yaml_exists():
    """Test that error_codes.yaml exists and is valid YAML."""
    yaml_path = get_data_dir() / "error_codes.yaml"
    assert yaml_path.exists(), f"error_codes.yaml not found at {yaml_path}"

    with open(yaml_path, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)

    assert 'error_codes' in data, "error_codes key not found in YAML"
    error_codes = data['error_codes']
    assert 'TIMEOUT' in error_codes
    assert 'AUTH_FAIL' in error_codes
    assert 'CONNECTION_REFUSED' in error_codes


def test_systems_yaml_exists():
    """Test that systems.yaml exists and is valid YAML."""
    yaml_path = get_data_dir() / "systems.yaml"
    assert yaml_path.exists(), f"systems.yaml not found at {yaml_path}"

    with open(yaml_path, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)

    assert 'systems' in data, "systems key not found in YAML"
    systems = data['systems']
    assert 'HIS' in systems
    assert 'EMR' in systems
    assert 'LIS' in systems


def test_topology_yaml_exists():
    """Test that topology.yaml exists and is valid YAML."""
    yaml_path = get_data_dir() / "topology.yaml"
    assert yaml_path.exists(), f"topology.yaml not found at {yaml_path}"

    with open(yaml_path, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)

    assert 'topology' in data, "topology key not found in YAML"
    topology = data['topology']
    assert 'HIS' in topology
    assert 'EMR' in topology
    assert 'MEDICAL_INSURANCE' in topology


def test_responsibility_yaml_exists():
    """Test that responsibility.yaml exists and is valid YAML."""
    yaml_path = get_data_dir() / "responsibility.yaml"
    assert yaml_path.exists(), f"responsibility.yaml not found at {yaml_path}"

    with open(yaml_path, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)

    assert 'responsibility' in data, "responsibility key not found in YAML"
    resp = data['responsibility']
    assert 'parties' in resp
    assert 'check_order_rules' in resp


def test_error_code_structure():
    """Test that error codes have required fields."""
    yaml_path = get_data_dir() / "error_codes.yaml"

    with open(yaml_path, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)

    error_codes = data['error_codes']
    timeout = error_codes['TIMEOUT']

    assert 'business_semantic' in timeout
    assert 'description' in timeout
    assert 'default_priority' in timeout


def test_system_structure():
    """Test that systems have required fields."""
    yaml_path = get_data_dir() / "systems.yaml"

    with open(yaml_path, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)

    systems = data['systems']
    his = systems['HIS']

    assert 'name' in his
    assert 'description' in his
    assert 'responsibility_party' in his
    assert 'team' in his


def test_topology_structure():
    """Test that topology nodes have required fields."""
    yaml_path = get_data_dir() / "topology.yaml"

    with open(yaml_path, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)

    topology = data['topology']
    his = topology['HIS']

    assert 'name' in his
    assert 'depends_on' in his
    assert isinstance(his['depends_on'], list)


def test_responsibility_parties_structure():
    """Test that responsibility parties have required fields."""
    yaml_path = get_data_dir() / "responsibility.yaml"

    with open(yaml_path, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)

    parties = data['responsibility']['parties']
    infoKe = parties['信息科']

    assert 'name' in infoKe
    assert 'team' in infoKe
    assert 'priority' in infoKe