import importlib.util
import io
import json
import urllib.error
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("is_on_pypi", ROOT / ".github" / "scripts" / "is_on_pypi.py")
script = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(script)


def _answer(monkeypatch, *types, status=200):
    def urlopen(url, timeout):
        if status != 200:
            raise urllib.error.HTTPError(url, status, "", {}, None)
        return io.StringIO(json.dumps({"urls": [{"packagetype": t} for t in types]}))

    monkeypatch.setattr(script.urllib.request, "urlopen", urlopen)


def test_a_version_with_both_files_is_published(monkeypatch):
    _answer(monkeypatch, "bdist_wheel", "sdist")
    assert script.is_on_pypi("a-package", "2.0.1")


def test_a_missing_or_half_uploaded_version_is_not_published(monkeypatch):
    _answer(monkeypatch, status=404)
    assert not script.is_on_pypi("a-package", "2.0.1")
    _answer(monkeypatch, "bdist_wheel")
    assert not script.is_on_pypi("a-package", "2.0.1")


def test_a_pypi_outage_is_an_error_not_a_missing_version(monkeypatch):
    _answer(monkeypatch, status=503)
    with pytest.raises(urllib.error.HTTPError):
        script.is_on_pypi("a-package", "2.0.1")
