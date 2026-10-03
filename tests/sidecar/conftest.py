"""
Fixtures for Sidecar Tests.
Provides mock environments, test keys, and client fixtures.
"""

import os
import pytest
from pathlib import Path


@pytest.fixture(scope="session")
def project_root() -> Path:
    return Path(__file__).resolve().parent.parent.parent


@pytest.fixture(scope="session")
def sidecar_dir(project_root: Path) -> Path:
    return project_root / "sidecar"
