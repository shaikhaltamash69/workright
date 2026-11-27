"""
Exceptions for WorkRight rules engine.
"""


class RuleNotVerifiedError(Exception):
    """
    Raised when a rule value is null, TODO, or unverified in rules.yaml.
    
    This prevents the system from using guessed or placeholder values
    for legal calculations.
    """
    
    def __init__(self, rule_name: str, field: str, message: str = None):
        self.rule_name = rule_name
        self.field = field
        default_message = (
            f"Rule '{rule_name}' field '{field}' is not verified. "
            f"Cannot proceed with legal calculation. "
            f"Verify this value in knowledge/rules.yaml against official sources."
        )
        super().__init__(message or default_message)


class InvalidInputError(Exception):
    """Raised when input data is invalid or missing required fields."""
    pass
