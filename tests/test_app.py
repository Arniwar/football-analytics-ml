"""Prova funcional mínima de la interfície Streamlit."""

from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_streamlit_app_starts_without_exceptions():
    """El dashboard carrega dades, pestanyes i indicadors sense errors."""
    app_path = Path(__file__).resolve().parents[1] / "src/app.py"
    app = AppTest.from_file(str(app_path), default_timeout=30).run()
    assert not app.exception
    assert app.title[0].value == "LaLiga, trenta temporades en dades"
    assert len(app.tabs) == 6
    assert [tab.label for tab in app.tabs] == [
        "Resum", "Equips", "Duels", "Patrons", "Clústers", "Dades"
    ]
    assert len(app.metric) == 10
    assert app.metric[0].label == "Partits"
    assert app.metric[0].value == "11,564"


def test_dashboard_css_uses_active_theme_colors():
    """Les targetes no fixen colors que deixin text blanc sobre fons clar."""
    app_path = Path(__file__).resolve().parents[1] / "src/app.py"
    source = app_path.read_text(encoding="utf-8")
    assert "background:var(--secondary-background-color)" in source
    assert "color:var(--text-color)" in source
    assert "background:#f7f8fa" not in source
