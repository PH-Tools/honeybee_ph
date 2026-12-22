import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SOURCE = (ROOT / "honeybee_ph_utils/format_version.py").read_text(encoding="utf-8")
_spec = importlib.util.spec_from_file_location(
    "check_release_version", ROOT / ".github" / "scripts" / "check_release_version.py"
)
check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check)


@pytest.mark.parametrize("version", ["1.33.106", "1.34.0"])
def test_a_1x_version_of_format_2_is_refused(version):
    assert "'major'" in check.problem(version, SOURCE, "FORMAT_VERSION")


@pytest.mark.parametrize("version", ["2.0.0", "2.0.1", "3.0.0"])
def test_2x_and_later_are_accepted(version):
    assert check.problem(version, SOURCE, "FORMAT_VERSION") == ""


def test_a_missing_constant_is_refused():
    assert "unknown" in check.problem("2.0.0", "", "FORMAT_VERSION")
