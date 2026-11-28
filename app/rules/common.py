"""
Common utilities for rules engine modules.

Shared functions for loading rules and validating rule values.
"""
from pathlib import Path
from typing import Any
import yaml
from app.rules.exceptions import RuleNotVerifiedError


def load_rules() -> dict:
    """
    Load and parse knowledge/rules.yaml.
    
    This function is at module level so monkeypatch tests can replace it.
    """
    rules_path = Path(__file__).parent.parent.parent / "knowledge" / "rules.yaml"
    with open(rules_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def _require(rules: dict, *path: str) -> Any:
    """
    Navigate through nested dict and return value.
    
    Raises RuleNotVerifiedError if any key is missing OR the final value is None.
    
    Args:
        rules: The rules dictionary
        *path: Keys to navigate (e.g., 'gratuity', 'calculation', 'rate_first_5_years')
    
    Returns:
        The value at the path
    
    Raises:
        RuleNotVerifiedError: If path not found or value is None
    """
    current = rules
    path_str = " -> ".join(path)
    
    for key in path:
        if not isinstance(current, dict) or key not in current:
            raise RuleNotVerifiedError(
                rule_name=path[0] if path else "unknown",
                field=path_str,
                message=f"Rule not found in rules.yaml: {path_str}"
            )
        current = current[key]
    
    if current is None:
        raise RuleNotVerifiedError(
            rule_name=path[0] if path else "unknown",
            field=path_str,
            message=f"Rule value is None (not verified): {path_str}"
        )
    
    return current
