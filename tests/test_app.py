"""L'application démarre sans erreur (accueil et toutes les pages)."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app"


@pytest.mark.parametrize("script", ["app.py"] + sorted(p.name for p in (APP / "pages").glob("*.py")))
def test_page_sans_erreur(script):
    chemin = APP / script if script == "app.py" else APP / "pages" / script
    at = AppTest.from_file(str(chemin), default_timeout=30).run()
    assert not at.exception
