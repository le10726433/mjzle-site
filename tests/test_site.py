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


KNOWN_PERSONAL = [
    "/personal-projects/custom-faux-neon-signs/",
    "/personal-projects/custom-k40-50w-laser-cutter/",
    "/personal-projects/v1-engineering-lowrider-2-cnc/",
    "/personal-projects/drones-are-cool/",
    "/personal-projects/the-fish-releaser/",
]


def tile_hrefs(site, section):
    return [a["href"] for a in soup(site, section).select(".tiles a[href]")]


def is_subsequence(sub, seq):
    it = iter(seq)
    return all(x in it for x in sub)


def test_section_tiles_in_order(built_site):
    assert is_subsequence(KNOWN_PERSONAL, tile_hrefs(built_site, "personal-projects"))


def test_new_project_tile_does_not_break_order(owner_edit_site):
    hrefs = tile_hrefs(owner_edit_site, "personal-projects")
    assert is_subsequence(KNOWN_PERSONAL, hrefs)
    assert hrefs[-1] == "/personal-projects/new-thing/"  # weight 6 sorts last


@pytest.mark.parametrize("section", ["portfolio", "personal-projects"])
def test_tile_thumbnails_are_small(built_site, section):
    imgs = soup(built_site, section).select(".tiles img")
    assert imgs
    for img in imgs:
        assert int(img["width"]) <= 800, img


def test_no_squarespace_urls(built_site):
    for p in built_site.rglob("*.html"):
        assert "squarespace" not in p.read_text("utf8"), p


def test_resume_links_the_cv_pdf(built_site):
    s = soup(built_site, "resume")
    assert RESUME_PDF in [a["href"] for a in s.select("a[href]")]
    pdf = built_site / RESUME_PDF.lstrip("/")
    assert pdf.read_bytes()[:5] == b"%PDF-"
    assert "docs.google.com" not in html(built_site, "resume")


def test_resume_shows_current_cv(built_site):
    text = soup(built_site, "resume").get_text(" ")
    for expected in ("Michael J. Z. Le", "PhD in Electrical Engineering", "PEER-REVIEWED PUBLICATIONS",
                     "Mid-Infrared Quantum Cascade Laser-based Structured Illumination Microscope",
                     "PATENTS", "Steelhead Composites", "NSF I-Corps"):
        assert expected in text, expected


def test_resume_page_leaves_out_phone_and_street(built_site):
    text = soup(built_site, "resume").get_text(" ")
    assert "846-1058" not in text and "Yukon" not in text


def test_youtube_embedded(built_site):
    assert "youtube" in html(built_site, "personal-projects/drones-are-cool")


def check_artwork_thumbnails(site, at_least):
    imgs = soup(site, "artwork").select(".gallery img")
    assert len(imgs) >= at_least
    for img in imgs:
        assert int(img["width"]) <= 800, img
        assert img.get("data-full")
        assert img["src"] != img["data-full"]


def test_thumbnails_not_originals(built_site):
    check_artwork_thumbnails(built_site, 33)


def test_added_artwork_keeps_tests_green(owner_edit_site):
    check_artwork_thumbnails(owner_edit_site, 34)


def test_phone_photo_is_upright(owner_edit_site):
    # 2000x1000 pixels tagged "rotate 90°": displayed portrait, so must be taller than wide
    img = soup(owner_edit_site, "personal-projects/new-thing").select("a.zoom img")[0]
    assert int(img["height"]) > int(img["width"]), img


def viewer_sizes(site):
    from PIL import Image
    for page in site.rglob("*.html"):
        for img in BeautifulSoup(page.read_text("utf8"), "html.parser").select("img[data-full]"):
            path = site / unquote(img["data-full"]).lstrip("/")
            with Image.open(path) as im:
                yield img["data-full"], im.size


def test_viewer_images_are_capped(built_site, owner_edit_site):
    for site in (built_site, owner_edit_site):
        too_big = [(u, s) for u, s in viewer_sizes(site) if max(s) > 2400]
        assert too_big == []


def raw_markdown_images(site):
    """Pages showing literal '![...](...)' text: an image line Markdown couldn't parse."""
    bad = []
    for page in site.rglob("*.html"):
        text = BeautifulSoup(page.read_text("utf8"), "html.parser").get_text()
        if re.search(r"!\[[^\]]*\]\(", text):
            bad.append(str(page.parent.relative_to(site)).replace("\\", "/"))
    return bad


def test_no_raw_markdown_images(built_site):
    assert raw_markdown_images(built_site) == []


def test_unparsed_image_line_is_caught(owner_edit_site):
    # "![](Phone Photo.jpg)" has a space, which Markdown doesn't accept
    assert raw_markdown_images(owner_edit_site) == ["personal-projects/new-thing"]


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


def test_footer_shows_city_only(built_site):
    footer = soup(built_site, "/").select_one("footer").get_text(" ")
    assert "Lakewood, CO" in footer
    assert "Dakota" not in footer and "80228" not in footer
