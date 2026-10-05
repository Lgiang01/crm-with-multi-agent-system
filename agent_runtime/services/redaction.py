"""
PII and Sensitive Field Redaction Service for Governance Cockpit.
Enforces field-level access control and PII masking across ActorContexts.
"""

import re
from typing import Any, Dict, Iterable, List, Optional, Set, Union
from agent_runtime.policy.actor_context import ActorContext

REDACTED_LABEL = "[REDACTED]"

# PII regex patterns
EMAIL_PATTERN = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7}\b"
)
# Matches VN phones (+84..., 09..., 03..., 05..., 07..., 08...) and standard format
PHONE_PATTERN = re.compile(
    r"(?:\+?84|0)(?:3[2-9]|5[689]|7[06-9]|8[1-5]|9[0-9])[0-9]{7}\b|\b\d{3}[-.]?\d{3}[-.]?\d{4}\b"
)
# CCCD (Vietnamese Citizen ID): 12 digits or 9 digits CMND (must not be part of decimal numbers)
CCCD_PATTERN = re.compile(
    r"(?<![\d.])(?:\d{12}|\d{9})(?![\d.])"
)
# Credit card: 13-19 digits, with or without spaces/dashes
CREDIT_CARD_PATTERN = re.compile(
    r"\b(?:\d{4}[-\s]?){3}\d{4}\b|\b\d{13,19}\b"
)

# Sensitive fields: only superusers (administrators) can view
DEFAULT_SENSITIVE_FIELDS: Set[str] = {
    "password", "secret", "api_key", "token", "access_token",
    "refresh_token", "auth_token", "private_key", "client_secret",
    "credit_card", "ssn", "bank_account", "cvv", "pin", "credentials",
    "salary"
}

# Department-restricted fields: administrators and same-department chiefs can view
DEFAULT_DEPARTMENT_RESTRICTED_FIELDS: Set[str] = {
    "department_notes", "internal_commission", "dept_budget",
    "department_budget", "internal_notes", "commission_rate",
    "financial_details"
}


class RedactionService:
    """
    Redacts sensitive keys, department-restricted keys, and PII in text
    according to caller's ActorContext.
    """

    LABEL = REDACTED_LABEL

    @classmethod
    def redact_text(cls, text: str) -> str:
        """
        Mask PII patterns (Credit Card, CCCD, Email, Phone) in free text with [REDACTED].
        """
        if not isinstance(text, str) or not text:
            return text

        # Redact Credit Cards first (to prevent 16 digits being matched partially as CCCD)
        redacted = CREDIT_CARD_PATTERN.sub(cls.LABEL, text)
        # Redact Emails
        redacted = EMAIL_PATTERN.sub(cls.LABEL, redacted)
        # Redact CCCD (12 or 9 digits)
        redacted = CCCD_PATTERN.sub(cls.LABEL, redacted)
        # Redact VN and international phones
        redacted = PHONE_PATTERN.sub(cls.LABEL, redacted)
        return redacted

    @classmethod
    def redact_dict(
        cls,
        data: Any,
        actor: Optional[ActorContext] = None,
        target_department_id: Optional[int] = None,
        sensitive_fields: Optional[Iterable[str]] = None,
        department_restricted_fields: Optional[Iterable[str]] = None,
        redact_pii: bool = True,
    ) -> Any:
        """
        Recursively redact a dictionary or list based on actor role and department scope.
        - Sensitive fields: visible only to admin (is_superuser).
        - Department-restricted fields: visible only to admin + same-dept chief.
        - PII text: masked to [REDACTED] for non-admins.
        """
        sens_fields = set(sensitive_fields) if sensitive_fields is not None else DEFAULT_SENSITIVE_FIELDS
        dept_fields = set(department_restricted_fields) if department_restricted_fields is not None else DEFAULT_DEPARTMENT_RESTRICTED_FIELDS

        is_admin = bool(actor and actor.is_superuser)
        is_same_dept_chief = bool(
            actor
            and actor.is_chief
            and actor.department_id is not None
            and target_department_id is not None
            and actor.department_id == target_department_id
        )

        return cls._recurse_redact(
            data=data,
            is_admin=is_admin,
            is_same_dept_chief=is_same_dept_chief,
            sens_fields=sens_fields,
            dept_fields=dept_fields,
            redact_pii=redact_pii,
        )

    @classmethod
    def _recurse_redact(
        cls,
        data: Any,
        is_admin: bool,
        is_same_dept_chief: bool,
        sens_fields: Set[str],
        dept_fields: Set[str],
        redact_pii: bool,
    ) -> Any:
        if isinstance(data, dict):
            clean_dict: Dict[str, Any] = {}
            for k, v in data.items():
                k_lower = str(k).lower()

                # Check sensitive field (admin only)
                if k_lower in sens_fields and not is_admin:
                    clean_dict[k] = cls.LABEL
                    continue

                # Check department-restricted field (admin + same-dept chief)
                if k_lower in dept_fields and not (is_admin or is_same_dept_chief):
                    clean_dict[k] = cls.LABEL
                    continue

                clean_dict[k] = cls._recurse_redact(
                    data=v,
                    is_admin=is_admin,
                    is_same_dept_chief=is_same_dept_chief,
                    sens_fields=sens_fields,
                    dept_fields=dept_fields,
                    redact_pii=redact_pii,
                )
            return clean_dict

        if isinstance(data, list):
            return [
                cls._recurse_redact(
                    data=item,
                    is_admin=is_admin,
                    is_same_dept_chief=is_same_dept_chief,
                    sens_fields=sens_fields,
                    dept_fields=dept_fields,
                    redact_pii=redact_pii,
                )
                for item in data
            ]

        if isinstance(data, str) and redact_pii and not is_admin:
            return cls.redact_text(data)

        return data
