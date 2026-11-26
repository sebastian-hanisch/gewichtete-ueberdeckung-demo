"""Kopier-Tests: gwu_core.py und gwu_rng.py sind Kopien aus der algorithmus-x-demo; nur der Modulkopf (Docstring) ist neu.
Übersprungen, wenn die Quelle nicht neben diesem Repo liegt (z. B. in der CI)."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT.parent / "algorithmus-x-demo"


def code_after_docstring(path: Path) -> str:
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    assert text.startswith('"""')
    return text[text.index('"""', 3) + 3:]


@pytest.mark.parametrize("copy, original", [("gwu_core.py", "axu_core.py"), ("gwu_rng.py", "axu_rng.py")])
def test_kopie_stimmt_mit_der_quelle_ueberein_falls_vorhanden(copy, original):
    source = SOURCE / original
    if not source.exists():
        pytest.skip("Quelle liegt nicht neben diesem Repo")
    assert code_after_docstring(ROOT / copy) == code_after_docstring(source)


def test_modulkopf_nennt_die_herkunft():
    for name in ("gwu_core.py", "gwu_rng.py"):
        text = (ROOT / name).read_text(encoding="utf-8")
        head = text[:text.index('"""', 3)]
        assert "algorithmus-x-demo" in head and "Kopie" in head
