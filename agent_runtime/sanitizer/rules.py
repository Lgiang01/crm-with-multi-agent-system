"""
Rules and Regex patterns for 4-tier PII Sanitizer Pipeline.
"""

import re

# Tier 1: Forbidden structural keys to unconditionally prune
FORBIDDEN_KEYS = {
    "password",
    "secret",
    "api_key",
    "token",
    "access_token",
    "refresh_token",
    "auth_token",
    "private_key",
    "client_secret",
    "ssn",
    "credit_card",
    "bank_account",
    "cvv",
    "pin",
}

# Substring matches on keys (case-insensitive)
FORBIDDEN_KEY_SUBSTRINGS = (
    "password",
    "secret",
    "private_key",
    "credential",
)

# Tier 2: Entity tokenization candidate keys
NAME_KEYS = {"name", "full_name", "first_name", "last_name", "customer_name", "contact_name"}
EMAIL_KEYS = {"email", "contact_email", "customer_email", "mail"}
PHONE_KEYS = {"phone", "telephone", "mobile", "cell", "phone_number"}

# Tier 3: Regex patterns for unstructured free-text sanitization
EMAIL_PATTERN = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7}\b"
)

# Matches VN phones (+84..., 09..., 03...) and standard international numbers
PHONE_PATTERN = re.compile(
    r"(?:\+?84|0)(?:3[2-9]|5[6|8|9]|7[0|6-9]|8[1-5]|9[0-9])[0-9]{7}\b|\b\d{3}[-.]?\d{3}[-.]?\d{4}\b"
)

# JWT Bearer tokens
JWT_PATTERN = re.compile(
    r"\beyJ[A-Za-z0-9-_=]+\.[A-Za-z0-9-_=]+\.?[A-Za-z0-9-_.+/=]*\b"
)

# API keys (Google AIza, OpenAI sk-, etc.)
API_KEY_PATTERN = re.compile(
    r"\b(?:AIza[0-9A-Za-z-_]{35}|sk-[0-9a-zA-Z]{20,})\b"
)
