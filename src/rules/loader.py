"""
Custom rules loader for extending built-in rules with user-defined configurations.

This module allows users to load custom error codes, systems, and responsibility
mappings from external YAML files without modifying the built-in rules.
"""
import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
import yaml


class CustomRulesLoader:
    """
    Loader for custom rules from external YAML files.

    Supports loading:
    - Custom error codes
    - Custom system definitions
    - Custom responsibility mappings
    - Custom topology configurations
    """

    def __init__(self):
        self.custom_error_codes: Dict[str, Any] = {}
        self.custom_systems: Dict[str, Any] = {}
        self.custom_responsibility: Dict[str, Any] = {}
        self.custom_topology: Dict[str, List[str]] = {}
        self._loaded = False

    def load_from_file(self, file_path: str) -> bool:
        """
        Load custom rules from a YAML file.

        Args:
            file_path: Path to the custom rules YAML file

        Returns:
            True if loaded successfully, False otherwise
        """
        path = Path(file_path)
        if not path.exists():
            print(f"Warning: Custom rules file not found: {file_path}")
            return False

        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)

            if not data:
                print(f"Warning: Empty custom rules file: {file_path}")
                return False

            # Load custom error codes
            if 'error_codes' in data:
                self.custom_error_codes.update(data['error_codes'])

            # Load custom systems
            if 'systems' in data:
                self.custom_systems.update(data['systems'])

            # Load custom responsibility
            if 'responsibility' in data:
                if 'parties' in data['responsibility']:
                    self.custom_responsibility.update(data['responsibility']['parties'])

            # Load custom topology
            if 'topology' in data:
                self.custom_topology.update(data['topology'])

            self._loaded = True
            return True

        except yaml.YAMLError as e:
            print(f"Error parsing custom rules YAML: {e}")
            return False
        except Exception as e:
            print(f"Error loading custom rules: {e}")
            return False

    def load_from_directory(self, dir_path: str) -> int:
        """
        Load all custom rule files from a directory.

        Args:
            dir_path: Path to directory containing custom rule files

        Returns:
            Number of files successfully loaded
        """
        path = Path(dir_path)
        if not path.exists() or not path.is_dir():
            print(f"Warning: Custom rules directory not found: {dir_path}")
            return 0

        count = 0
        for yaml_file in path.glob('*.yaml'):
            if self.load_from_file(str(yaml_file)):
                count += 1
        for yml_file in path.glob('*.yml'):
            if self.load_from_file(str(yml_file)):
                count += 1

        return count

    def is_loaded(self) -> bool:
        """Check if any custom rules have been loaded."""
        return self._loaded

    def get_custom_error_codes(self) -> Dict[str, Any]:
        """Get loaded custom error codes."""
        return self.custom_error_codes.copy()

    def get_custom_systems(self) -> Dict[str, Any]:
        """Get loaded custom systems."""
        return self.custom_systems.copy()

    def get_custom_responsibility(self) -> Dict[str, Any]:
        """Get loaded custom responsibility parties."""
        return self.custom_responsibility.copy()

    def get_custom_topology(self) -> Dict[str, List[str]]:
        """Get loaded custom topology."""
        return self.custom_topology.copy()

    def has_custom_rules(self) -> bool:
        """Check if any custom rules exist."""
        return bool(self.custom_error_codes or self.custom_systems or
                   self.custom_responsibility or self.custom_topology)


def merge_error_codes(
    builtin_codes: Dict[str, Any],
    custom_codes: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Merge custom error codes with built-in ones.
    Custom codes override built-in codes with the same key.

    Args:
        builtin_codes: Built-in error code definitions
        custom_codes: Custom error code definitions

    Returns:
        Merged error codes dictionary
    """
    merged = builtin_codes.copy()
    merged.update(custom_codes)
    return merged


def merge_systems(
    builtin_systems: Dict[str, Any],
    custom_systems: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Merge custom system definitions with built-in ones.
    Custom definitions override built-in ones with the same key.

    Args:
        builtin_systems: Built-in system definitions
        custom_systems: Custom system definitions

    Returns:
        Merged systems dictionary
    """
    merged = builtin_systems.copy()
    merged.update(custom_systems)
    return merged


def merge_topology(
    builtin_topology: Dict[str, List[str]],
    custom_topology: Dict[str, List[str]]
) -> Dict[str, List[str]]:
    """
    Merge custom topology with built-in topology.
    Custom definitions override built-in ones with the same key.

    Args:
        builtin_topology: Built-in topology definitions
        custom_topology: Custom topology definitions

    Returns:
        Merged topology dictionary
    """
    merged = builtin_topology.copy()
    merged.update(custom_topology)
    return merged


# Global loader instance for convenience
_global_loader = CustomRulesLoader()


def load_custom_rules(file_path: Optional[str] = None, dir_path: Optional[str] = None) -> CustomRulesLoader:
    """
    Load custom rules from file or directory.

    Args:
        file_path: Path to a single custom rules YAML file
        dir_path: Path to directory containing multiple rule files

    Returns:
        CustomRulesLoader instance with loaded rules
    """
    loader = CustomRulesLoader()

    if file_path:
        loader.load_from_file(file_path)

    if dir_path:
        loader.load_from_directory(dir_path)

    return loader


def get_global_loader() -> CustomRulesLoader:
    """Get the global custom rules loader instance."""
    return _global_loader


def reset_global_loader():
    """Reset the global custom rules loader."""
    global _global_loader
    _global_loader = CustomRulesLoader()