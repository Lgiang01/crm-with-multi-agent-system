"""
INVAR-P04-01: AST Guard enforcing Zero CRM DB access and Zero Django imports in Sidecar.
Scans all Python files in sidecar/ to guarantee process and code isolation.
"""

import ast
from pathlib import Path

FORBIDDEN_ROOT_MODULES = {
    "django",
    "crm",
    "tasks",
    "massmail",
    "analytics",
    "help",
    "chat",
    "voip",
    "common",
    "settings",
    "webcrm",
    "agent_runtime",
    "psycopg",
    "psycopg2",
    "sqlalchemy",
}


def get_sidecar_python_files(sidecar_dir: Path):
    """Recursively collect all Python files in sidecar/ directory."""
    return [p for p in sidecar_dir.rglob("*.py") if p.is_file() and "__pycache__" not in str(p)]


def check_file_for_forbidden_imports(filepath: Path) -> list[str]:
    """Parse AST of a Python file and detect any forbidden import statements."""
    with open(filepath, "r", encoding="utf-8") as f:
        try:
            tree = ast.parse(f.read(), filename=str(filepath))
        except SyntaxError as e:
            return [f"{filepath}: SyntaxError: {e}"]

    violations = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_pkg = alias.name.split(".")[0]
                if root_pkg in FORBIDDEN_ROOT_MODULES:
                    violations.append(
                        f"{filepath}:{node.lineno}: Forbidden import '{alias.name}'"
                    )
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                root_pkg = node.module.split(".")[0]
                if root_pkg in FORBIDDEN_ROOT_MODULES:
                    violations.append(
                        f"{filepath}:{node.lineno}: Forbidden from-import from '{node.module}'"
                    )
    return violations


def test_sidecar_has_zero_django_or_crm_imports(sidecar_dir: Path):
    """
    INVAR-P04-01: Sidecar code must NEVER import Django, CRM apps, or ORM drivers.
    """
    files = get_sidecar_python_files(sidecar_dir)
    assert len(files) > 0, "Sidecar directory must contain Python files"

    all_violations = []
    for file_path in files:
        violations = check_file_for_forbidden_imports(file_path)
        all_violations.extend(violations)

    assert len(all_violations) == 0, (
        f"INVAR-P04-01 VIOLATION: Found {len(all_violations)} forbidden imports in sidecar/:\n"
        + "\n".join(all_violations)
    )


def test_sidecar_config_has_no_database_url(sidecar_dir: Path):
    """
    INVAR-P04-01: Sidecar config must NOT contain DATABASE_URL or PostgreSQL credentials.
    """
    config_file = sidecar_dir / "config.py"
    assert config_file.exists(), "sidecar/config.py must exist"

    content = config_file.read_text(encoding="utf-8")
    assert "DATABASE_URL" not in content, "sidecar/config.py must NOT contain DATABASE_URL"
    assert "POSTGRES_DB" not in content, "sidecar/config.py must NOT contain POSTGRES_DB"
    assert "POSTGRES_PASSWORD" not in content, "sidecar/config.py must NOT contain POSTGRES_PASSWORD"


def test_sidecar_healthz_and_readyz_exist(sidecar_dir: Path):
    """
    Verify sidecar/main.py defines healthz and readyz probe endpoints.
    """
    main_file = sidecar_dir / "main.py"
    assert main_file.exists(), "sidecar/main.py must exist"

    content = main_file.read_text(encoding="utf-8")
    assert "/healthz" in content, "sidecar/main.py must define /healthz"
    assert "/readyz" in content, "sidecar/main.py must define /readyz"
