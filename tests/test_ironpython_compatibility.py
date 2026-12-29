"""Checks for code which works in CPython, but not in IronPython 2.7 (Rhino)."""

import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
PACKAGES = ["honeybee_ph", "honeybee_energy_ph", "honeybee_phhvac", "honeybee_ph_standards", "honeybee_ph_utils"]


def _in_place_symmetric_differences(_source):
    """Return the line numbers of each `a ^= b` and `a.symmetric_difference_update(b)`."""
    return [
        node.lineno
        for node in ast.walk(ast.parse(_source))
        if (isinstance(node, ast.AugAssign) and isinstance(node.op, ast.BitXor))
        or (isinstance(node, ast.Attribute) and node.attr == "symmetric_difference_update")
    ]


@pytest.mark.parametrize("package", PACKAGES)
def test_no_in_place_symmetric_difference(package):
    found = [
        "{}:{}".format(path.relative_to(ROOT), line)
        for path in sorted((ROOT / package).rglob("*.py"))
        for line in _in_place_symmetric_differences(path.read_text(encoding="utf-8"))
    ]
    assert not found, (
        "IronPython 2.7 hangs when a set has items added and removed by '^=' or symmetric_difference_update(). "
        "Use 'a = a ^ b', or count the items in a dict: {}".format(", ".join(found))
    )


def test_the_check_finds_both_forms():
    assert _in_place_symmetric_differences("a ^= b\na = a ^ b\na.symmetric_difference_update(b)\n") == [1, 3]


# -- Standard-library modules that Python 2.7 does not have.
PYTHON_3_ONLY_MODULES = {
    "asyncio",
    "concurrent",
    "contextvars",
    "dataclasses",
    "enum",
    "graphlib",
    "ipaddress",
    "pathlib",
    "secrets",
    "statistics",
    "tomllib",
    "typing",
    "zoneinfo",
}


def _unguarded_python_3_imports(_source):
    """Return the line numbers of each import of a Python 3 module at the top level, outside a 'try'."""
    lines = []
    for node in ast.parse(_source).body:
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            names = [node.module]
        else:
            continue
        if any(name.split(".")[0] in PYTHON_3_ONLY_MODULES for name in names):
            lines.append(node.lineno)
    return lines


@pytest.mark.parametrize("package", PACKAGES)
def test_no_unguarded_python_3_import(package):
    found = [
        "{}:{}".format(path.relative_to(ROOT), line)
        for path in sorted((ROOT / package).rglob("*.py"))
        for line in _unguarded_python_3_imports(path.read_text(encoding="utf-8"))
    ]
    assert not found, (
        "IronPython 2.7 does not have these modules, so the import stops in Rhino. Write the code without the module. "
        "For 'typing', put the import in 'try: ... except ImportError: pass': {}".format(", ".join(found))
    )


def test_the_import_check_finds_both_forms():
    source = "import statistics\nfrom pathlib import Path\nimport math\ntry:\n    from typing import Any\nexcept ImportError:\n    pass\n"
    assert _unguarded_python_3_imports(source) == [1, 2]
