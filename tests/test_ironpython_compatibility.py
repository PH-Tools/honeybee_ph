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
