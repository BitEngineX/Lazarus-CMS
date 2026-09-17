"""
The fonts are ours (T5.8, Issue #17).

The pages used to pull Space Grotesk / Vazirmatn / JetBrains Mono from
fonts.googleapis.com at request time: every visitor's IP and page view went
to a third party, on an app whose promise is that nothing leaves the machine.
These tests pin the replacement -- one local stylesheet, three bundled
variable fonts, zero remote font hosts anywhere in the templates.
"""
import re
from pathlib import Path

import pytest

from test_web import app_ctx, client  # noqa: F401 -- pytest fixture import

_TEMPLATES = Path(__file__).resolve().parents[1] / "src/lazarus/web/templates"
_FONTS = ("SpaceGrotesk-Variable.ttf", "Vazirmatn-Variable.ttf",
          "JetBrainsMono-Variable.woff2")


def test_the_login_page_loads_fonts_from_the_package(client):
    """A rendered page must point at the local stylesheet and at nothing else."""
    page = client.get("/admin/login").get_data(as_text=True)
    assert "/static/fonts/fonts.css" in page
    assert "fonts.googleapis" not in page
    assert "fonts.gstatic" not in page


def test_the_font_stylesheet_is_local_and_served(client):
    r = client.get("/static/fonts/fonts.css")
    assert r.status_code == 200
    css = r.get_data(as_text=True)
    assert css.count("@font-face") == 3, "a bundled family lost its face"
    assert not re.search(r"https?://", css), "the font stylesheet phones home"


def test_every_bundled_font_file_is_served(client):
    """The files ship in the wheel via package-data; a missing one would
    404 here and render the whole UI in a fallback font."""
    for name in _FONTS:
        r = client.get(f"/static/fonts/{name}")
        assert r.status_code == 200, name
        assert len(r.get_data()) > 50_000, f"{name} looks truncated"


def test_no_template_loads_a_remote_font_host():
    """Sweep every template, not just the pages with a test: one forgotten
    <link> reintroduces the leak the moment it renders."""
    for page in sorted(_TEMPLATES.glob("*.html")):
        text = page.read_text(encoding="utf-8")
        assert "fonts.googleapis" not in text, page.name
        assert "fonts.gstatic" not in text, page.name
