"""
Tests for custom rules loader.
"""
import os
import tempfile
import pytest
from pathlib import Path

from src.rules.loader import (
    CustomRulesLoader,
    load_custom_rules,
    get_global_loader,
    reset_global_loader,
    merge_error_codes,
    merge_systems,
    merge_topology
)


class TestCustomRulesLoader:
    """Test CustomRulesLoader functionality."""

    def test_load_from_file_not_found(self):
        """Test loading from non-existent file returns False."""
        loader = CustomRulesLoader()
        result = loader.load_from_file('/nonexistent/path/rules.yaml')
        assert result is False

    def test_load_from_empty_file(self):
        """Test loading from empty file returns False."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('')
            temp_path = f.name

        try:
            loader = CustomRulesLoader()
            result = loader.load_from_file(temp_path)
            assert result is False
        finally:
            os.unlink(temp_path)

    def test_load_valid_error_codes(self):
        """Test loading valid error codes from YAML."""
        yaml_content = """
error_codes:
  CUSTOM_ERROR:
    business_semantic: "Zidingyi Error"
    description: "User defined error"
    default_priority: "P2"

  ANOTHER_ERROR:
    business_semantic: "Another error"
    description: "Description"
    default_priority: "P3"
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
            f.write(yaml_content)
            temp_path = f.name

        try:
            loader = CustomRulesLoader()
            result = loader.load_from_file(temp_path)
            assert result is True
            assert loader.is_loaded() is True
            assert 'CUSTOM_ERROR' in loader.custom_error_codes
            assert 'ANOTHER_ERROR' in loader.custom_error_codes
            assert loader.custom_error_codes['CUSTOM_ERROR']['business_semantic'] == 'Zidingyi Error'
        finally:
            os.unlink(temp_path)

    def test_load_valid_systems(self):
        """Test loading valid systems from YAML."""
        yaml_content = """
systems:
  CUSTOM_SYSTEM:
    name: "Custom System"
    description: "Custom system description"
    category: "Test"
    responsibility_party: "Test Party"
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            temp_path = f.name

        try:
            loader = CustomRulesLoader()
            result = loader.load_from_file(temp_path)
            assert result is True
            assert 'CUSTOM_SYSTEM' in loader.custom_systems
            assert loader.custom_systems['CUSTOM_SYSTEM']['name'] == 'Custom System'
        finally:
            os.unlink(temp_path)

    def test_load_valid_topology(self):
        """Test loading valid topology from YAML."""
        yaml_content = """
topology:
  CUSTOM_SYSTEM:
    name: "Custom System"
    depends_on: ["HIS"]
    description: "Custom system topology"
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            temp_path = f.name

        try:
            loader = CustomRulesLoader()
            result = loader.load_from_file(temp_path)
            assert result is True
            assert 'CUSTOM_SYSTEM' in loader.custom_topology
        finally:
            os.unlink(temp_path)

    def test_load_valid_responsibility(self):
        """Test loading valid responsibility from YAML."""
        yaml_content = """
responsibility:
  parties:
    CustomParty:
      name: "Custom Party"
      team: "Custom Team"
      contact: "custom@example.com"
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
            f.write(yaml_content)
            temp_path = f.name

        try:
            loader = CustomRulesLoader()
            result = loader.load_from_file(temp_path)
            assert result is True
            assert 'CustomParty' in loader.custom_responsibility
            assert loader.custom_responsibility['CustomParty']['name'] == 'Custom Party'
        finally:
            os.unlink(temp_path)

    def test_load_from_directory(self):
        """Test loading multiple files from directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create two rule files
            yaml1_content = """
error_codes:
  ERROR_FROM_FILE1:
    business_semantic: "Error from file 1"
    description: "Description 1"
    default_priority: "P2"
"""
            yaml2_content = """
error_codes:
  ERROR_FROM_FILE2:
    business_semantic: "Error from file 2"
    description: "Description 2"
    default_priority: "P3"
"""
            Path(tmpdir).joinpath('rules1.yaml').write_text(yaml1_content, encoding='utf-8')
            Path(tmpdir).joinpath('rules2.yaml').write_text(yaml2_content, encoding='utf-8')

            loader = CustomRulesLoader()
            count = loader.load_from_directory(tmpdir)
            assert count == 2
            assert 'ERROR_FROM_FILE1' in loader.custom_error_codes
            assert 'ERROR_FROM_FILE2' in loader.custom_error_codes

    def test_load_invalid_yaml(self):
        """Test loading invalid YAML returns False."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
            f.write("invalid: yaml: content: [")
            temp_path = f.name

        try:
            loader = CustomRulesLoader()
            result = loader.load_from_file(temp_path)
            assert result is False
        finally:
            os.unlink(temp_path)

    def test_get_custom_error_codes(self):
        """Test getting copy of custom error codes."""
        yaml_content = """
error_codes:
  TEST_ERROR:
    business_semantic: "Test"
    description: "Test error"
    default_priority: "P2"
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
            f.write(yaml_content)
            temp_path = f.name

        try:
            loader = CustomRulesLoader()
            loader.load_from_file(temp_path)
            codes = loader.get_custom_error_codes()
            assert 'TEST_ERROR' in codes
            # Verify it returns a separate dictionary instance
            codes['NEW_KEY'] = 'value'
            assert 'NEW_KEY' not in loader.custom_error_codes
        finally:
            os.unlink(temp_path)

    def test_has_custom_rules(self):
        """Test checking if custom rules exist."""
        loader = CustomRulesLoader()
        assert loader.has_custom_rules() is False

        yaml_content = """
error_codes:
  TEST_ERROR:
    business_semantic: "Test"
    description: "Test error"
    default_priority: "P2"
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
            f.write(yaml_content)
            temp_path = f.name

        try:
            loader.load_from_file(temp_path)
            assert loader.has_custom_rules() is True
        finally:
            os.unlink(temp_path)


class TestMergeFunctions:
    """Test merge utility functions."""

    def test_merge_error_codes(self):
        """Test merging error codes."""
        builtin = {
            'TIMEOUT': {'business_semantic': 'Timeout', 'priority': 'P2'},
            'AUTH_FAIL': {'business_semantic': 'Auth Fail', 'priority': 'P1'}
        }
        custom = {
            'TIMEOUT': {'business_semantic': 'Timeout (Custom)', 'priority': 'P1'},
            'CUSTOM': {'business_semantic': 'Custom', 'priority': 'P3'}
        }
        merged = merge_error_codes(builtin, custom)
        assert merged['TIMEOUT']['business_semantic'] == 'Timeout (Custom)'  # Override
        assert merged['AUTH_FAIL']['business_semantic'] == 'Auth Fail'  # Keep
        assert merged['CUSTOM']['business_semantic'] == 'Custom'  # Add

    def test_merge_systems(self):
        """Test merging system definitions."""
        builtin = {
            'HIS': {'name': 'HIS', 'category': 'Core'},
            'LIS': {'name': 'LIS', 'category': 'Lab'}
        }
        custom = {
            'LIS': {'name': 'LIS (Custom)', 'category': 'Custom'},
            'PACS': {'name': 'PACS', 'category': 'Lab'}
        }
        merged = merge_systems(builtin, custom)
        assert merged['LIS']['name'] == 'LIS (Custom)'  # Override
        assert merged['HIS']['name'] == 'HIS'  # Keep
        assert merged['PACS']['name'] == 'PACS'  # Add

    def test_merge_topology(self):
        """Test merging topology."""
        builtin = {
            'HIS': ['MEDICAL_INSURANCE'],
            'LIS': ['HIS']
        }
        custom = {
            'LIS': ['HIS', 'PACS'],
            'PACS': ['HIS']
        }
        merged = merge_topology(builtin, custom)
        assert merged['LIS'] == ['HIS', 'PACS']  # Override
        assert merged['HIS'] == ['MEDICAL_INSURANCE']  # Keep
        assert merged['PACS'] == ['HIS']  # Add


class TestGlobalLoader:
    """Test global loader functions."""

    def test_load_custom_rules_from_file(self):
        """Test load_custom_rules with file path."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
            f.write("error_codes:\n  GLOBAL_TEST:\n    business_semantic: 'Global Test'\n    description: 'Test'\n    default_priority: 'P2'")
            temp_path = f.name

        try:
            reset_global_loader()
            loader = load_custom_rules(file_path=temp_path)
            assert loader.is_loaded() is True
            assert 'GLOBAL_TEST' in loader.custom_error_codes
        finally:
            os.unlink(temp_path)

    def test_get_global_loader(self):
        """Test getting global loader instance."""
        reset_global_loader()
        loader1 = get_global_loader()
        loader2 = get_global_loader()
        assert loader1 is loader2  # Same instance

    def test_reset_global_loader(self):
        """Test resetting global loader."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
            f.write("error_codes:\n  RESET_TEST:\n    business_semantic: 'Reset Test'\n    description: 'Test'\n    default_priority: 'P2'")
            temp_path = f.name

        try:
            loader1 = load_custom_rules(file_path=temp_path)
            assert 'RESET_TEST' in loader1.custom_error_codes

            reset_global_loader()
            loader2 = get_global_loader()
            assert loader2.is_loaded() is False
            assert 'RESET_TEST' not in loader2.custom_error_codes
        finally:
            os.unlink(temp_path)