"""
Exceptions for PII Sanitizer Pipeline.
"""


class PIISanitizationViolationError(Exception):
    """Raised when Egress Guard detects unredacted PII or sensitive keys."""
    pass
