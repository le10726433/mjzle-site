import pytest

from conftest import OLD_PATHS


@pytest.mark.parametrize("path", OLD_PATHS)
def test_old_path_is_built(built_site, path):
    assert (built_site / path.strip("/") / "index.html").is_file()


def test_no_cart_page(built_site):
    assert not (built_site / "cart").exists()


# ---------- Task 3: layout contract ----------
import re
from pathlib import Path
from urllib.parse import urlparse, unquote

from bs4 import BeautifulSoup

from conftest import RESUME_PDF, build, html, soup

NAV = ["/about/", "/resume/", "/portfolio/", "/personal-projects/", "/artwork/", "/contact/"]


@pytest.mark.parametrize("path", OLD_PATHS)
def test_every_page_has_nav_and_title(built_site, path):
    s = soup(built_site, path)
    hrefs = [a["href"] for a in s.select("nav a[href]")]
    for target in NAV:
        assert target in hrefs, (path, target)
    assert s.title.string.endswith("Michael Le")


def test_titles_cleaned(built_site):
    assert "<title>Artwork — Michael Le</title>" in html(built_site, "artwork")
    assert "<title>Contact — Michael Le</title>" in html(built_site, "contact")


def test_prev_next_furniture(built_site):
    s = soup(built_site, "portfolio/furniture")
    assert s.select_one(".pager a.prev")["href"] == "/portfolio/project-two-a3pnr/"
    assert s.select_one(".pager a.next")["href"] == "/portfolio/sunlight-aerospace/"


def test_first_project_has_no_prev(built_site):
    s = soup(built_site, "personal-projects/custom-faux-neon-signs")
    assert s.select_one(".pager a.prev") is None
    assert s.select_one(".pager a.next")["href"] == "/personal-projects/custom-k40-50w-laser-cutter/"


def test_section_tiles_in_order(built_site):
    s = soup(built_site, "personal-projects")
    hrefs = [a["href"] for a in s.select(".tiles a[href]")]
    assert hrefs == [
        "/personal-projects/custom-faux-neon-signs/",
        "/personal-projects/custom-k40-50w-laser-cutter/",
        "/personal-projects/v1-engineering-lowrider-2-cnc/",
        "/personal-projects/drones-are-cool/",
        "/personal-projects/the-fish-releaser/",
    ]


def test_no_squarespace_urls(built_site):
    for p in built_site.rglob("*.html"):
        assert "squarespace" not in p.read_text("utf8"), p


def test_resume_pdf_link(built_site):
    h = html(built_site, "resume")
    assert RESUME_PDF in h.replace("&amp;", "&")
    assert "docs.google.com/viewer" not in h


def test_youtube_embedded(built_site):
    assert "youtube" in html(built_site, "personal-projects/drones-are-cool")


def test_thumbnails_not_originals(built_site):
    imgs = soup(built_site, "artwork").select(".gallery img")
    assert len(imgs) == 33
    for img in imgs:
        assert int(img["width"]) <= 800, img
        assert img.get("data-full")
        assert img["src"] != img["data-full"]


def internal_refs(site: Path):
    for page in site.rglob("*.html"):
        s = BeautifulSoup(page.read_text("utf8"), "html.parser")
        for el in s.select("[href], [src], [data-full]"):
            for attr in ("href", "src", "data-full"):
                v = el.get(attr)
                if v and not urlparse(v).scheme and not v.startswith(("#", "//", "mailto:")):
                    yield page, v


def resolves(site: Path, ref: str, base: str) -> bool:
    path = unquote(urlparse(ref).path)
    if not path.startswith(base):
        return False
    target = site / path[len(base):]
    return target.is_file() or (target / "index.html").is_file()


@pytest.mark.parametrize("base", ["/", "/mjzle-site/"])
def test_internal_links_resolve(tmp_path, base):
    site = build(tmp_path / "out", base)
    bad = [(str(p.relative_to(site)), r) for p, r in internal_refs(site) if not resolves(site, r, base)]
    assert bad == []
