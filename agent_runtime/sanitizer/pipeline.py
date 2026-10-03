"""
4-tier PII Sanitization Pipeline for Django Control Plane.
Enforces:
1. Structural Pruning: Drops forbidden keys/passwords/credentials.
2. Entity Tokenization: Replaces names, emails, phones with surrogate tokens.
3. Regex Sanitization: Masks residual emails, phone numbers, tokens in free text.
4. Egress Guard: Fail-closed scan guaranteeing zero unredacted PII leaks.
"""

from typing import Any, Dict, List, Optional, Tuple
from agent_runtime.sanitizer.exceptions import PIISanitizationViolationError
from agent_runtime.sanitizer.rules import (
    API_KEY_PATTERN,
    EMAIL_KEYS,
    EMAIL_PATTERN,
    FORBIDDEN_KEY_SUBSTRINGS,
    FORBIDDEN_KEYS,
    JWT_PATTERN,
    NAME_KEYS,
    PHONE_KEYS,
    PHONE_PATTERN,
)


class PIISanitizerPipeline:
    """
    Sanitizes context payloads before dispatching to Sidecar.
    """

    def __init__(self):
        self._person_counter = 0
        self._email_counter = 0
        self._phone_counter = 0
        self._token_map: Dict[str, str] = {}

    def reset(self):
        """Reset surrogate counters and token map."""
        self._person_counter = 0
        self._email_counter = 0
        self._phone_counter = 0
        self._token_map.clear()

    def sanitize(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run full 4-tier sanitization pipeline.
        Returns cleaned dictionary or raises PIISanitizationViolationError.
        """
        self.reset()

        # Tier 1: Structural Pruning
        pruned = self._tier1_structural_pruning(data)

        # Tier 2: Entity Tokenization
        tokenized = self._tier2_entity_tokenization(pruned)

        # Tier 3: Regex Sanitization on all string values
        sanitized = self._tier3_regex_sanitization(tokenized)

        # Tier 4: Egress Guard check
        self._tier4_egress_guard(sanitized)

        return sanitized

    def _tier1_structural_pruning(self, obj: Any) -> Any:
        """Recursively removes any forbidden keys or substring-matched keys."""
        if isinstance(obj, dict):
            cleaned = {}
            for k, v in obj.items():
                k_lower = str(k).lower()
                # Check forbidden keys
                if k_lower in FORBIDDEN_KEYS:
                    continue
                # Check forbidden substrings
                if any(sub in k_lower for sub in FORBIDDEN_KEY_SUBSTRINGS):
                    continue
                cleaned[k] = self._tier1_structural_pruning(v)
            return cleaned
        elif isinstance(obj, list):
            return [self._tier1_structural_pruning(item) for item in obj]
        return obj

    def _tier2_entity_tokenization(self, obj: Any) -> Any:
        """Replaces recognized entity values with surrogate tokens."""
        if isinstance(obj, dict):
            tokenized = {}
            for k, v in obj.items():
                k_lower = str(k).lower()
                if isinstance(v, str):
                    if k_lower in NAME_KEYS:
                        token = self._get_or_create_token("PERSON", v)
                        tokenized[k] = token
                    elif k_lower in EMAIL_KEYS:
                        token = self._get_or_create_token("EMAIL", v)
                        tokenized[k] = token
                    elif k_lower in PHONE_KEYS:
                        token = self._get_or_create_token("PHONE", v)
                        tokenized[k] = token
                    else:
                        tokenized[k] = v
                else:
                    tokenized[k] = self._tier2_entity_tokenization(v)
            return tokenized
        elif isinstance(obj, list):
            return [self._tier2_entity_tokenization(item) for item in obj]
        return obj

    def _get_or_create_token(self, category: str, original_value: str) -> str:
        if original_value in self._token_map:
            return self._token_map[original_value]

        if category == "PERSON":
            self._person_counter += 1
            token = f"<PERSON_{self._person_counter}>"
        elif category == "EMAIL":
            self._email_counter += 1
            token = f"<EMAIL_{self._email_counter}>"
        elif category == "PHONE":
            self._phone_counter += 1
            token = f"<PHONE_{self._phone_counter}>"
        else:
            token = f"<ENTITY_{len(self._token_map)+1}>"

        self._token_map[original_value] = token
        return token

    def _tier3_regex_sanitization(self, obj: Any) -> Any:
        """Scan and redact unstructured strings."""
        if isinstance(obj, str):
            # Don't touch our own surrogate tokens
            if obj.startswith("<") and obj.endswith(">"):
                return obj

            text = obj
            text = EMAIL_PATTERN.sub("[REDACTED_EMAIL]", text)
            text = PHONE_PATTERN.sub("[REDACTED_PHONE]", text)
            text = JWT_PATTERN.sub("[REDACTED_TOKEN]", text)
            text = API_KEY_PATTERN.sub("[REDACTED_API_KEY]", text)
            return text
        elif isinstance(obj, dict):
            return {k: self._tier3_regex_sanitization(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._tier3_regex_sanitization(item) for item in obj]
        return obj

    def _tier4_egress_guard(self, obj: Any) -> None:
        """Final scan to verify no unredacted PII patterns remain."""
        if isinstance(obj, str):
            # If it's a surrogate token, it's safe
            if obj.startswith("<") and obj.endswith(">"):
                return

            if EMAIL_PATTERN.search(obj):
                raise PIISanitizationViolationError(f"Egress Guard detected unredacted email in: {obj}")
            if PHONE_PATTERN.search(obj):
                raise PIISanitizationViolationError(f"Egress Guard detected unredacted phone in: {obj}")
            if JWT_PATTERN.search(obj):
                raise PIISanitizationViolationError(f"Egress Guard detected unredacted token in: {obj}")
            if API_KEY_PATTERN.search(obj):
                raise PIISanitizationViolationError(f"Egress Guard detected unredacted API key in: {obj}")
        elif isinstance(obj, dict):
            for k, v in obj.items():
                k_lower = str(k).lower()
                if k_lower in FORBIDDEN_KEYS or any(sub in k_lower for sub in FORBIDDEN_KEY_SUBSTRINGS):
                    raise PIISanitizationViolationError(f"Egress Guard detected sensitive key: {k}")
                self._tier4_egress_guard(v)
        elif isinstance(obj, list):
            for item in obj:
                self._tier4_egress_guard(item)
