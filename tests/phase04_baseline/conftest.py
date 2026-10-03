"""
Pytest configuration and fixtures for Phase 04 baseline characterisation tests.
Captures baseline state of Phase 03 Control Plane, Execution Ledger, and Ingress APIs.
"""

import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "webcrm.settings")
django.setup()
