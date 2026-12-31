"""Every module can be the first one that a program imports, as `uvicorn api.main:app` does."""

import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).parents[1]
PACKAGES = ("api", "core", "db", "ingestion")

# In a process of its own: here, other tests have imported most modules already, in an order that
# can hide a circle.
_IMPORT_EACH_FIRST = """
import importlib, sys

for name in sys.argv[1:]:
    for loaded in list(sys.modules):
        if loaded.split(".")[0] in {"api", "core", "db", "ingestion"}:
            del sys.modules[loaded]
    try:
        importlib.import_module(name)
    except ImportError as error:
        print(f"{name}: {error}")
"""


def test_every_module_can_be_imported_first():
    ran = subprocess.run(
        [sys.executable, "-c", _IMPORT_EACH_FIRST, *_modules()],
        cwd=BACKEND,
        capture_output=True,
        text=True,
        check=True,
    )
    assert ran.stdout == ""


def _modules() -> list[str]:
    files = (file for package in PACKAGES for file in sorted((BACKEND / package).rglob("*.py")))
    return [_name(file) for file in files if not _is_loaded_in_another_way(file)]


def _is_loaded_in_another_way(file: Path) -> bool:
    """With its package, or by Alembic."""
    return file.name == "__init__.py" or "migrations" in file.parts


def _name(file: Path) -> str:
    return ".".join(file.relative_to(BACKEND).with_suffix("").parts)
