import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

from import_squarespace import ImageRef, parse_page, safe_name  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"


def read_fixture(name: str) -> str:
    return (FIXTURES / name).read_text("utf8")


def test_safe_name_handles_plus_and_spaces():
    assert safe_name("Stop+Copying+Me cropped.jpg") == "stop-copying-me-cropped.jpg"


def test_safe_name_handles_non_ascii_and_case():
    assert safe_name("Café%20Sketch (2).JPG") == "cafe-sketch-2.jpg"


def test_alt_from_filename():
    url = ("https://images.squarespace-cdn.com/content/v1/60e7058af5d9090d39444a2d/"
           "4f691de0-8519-4555-a6ce-794163f30c64/Mining+Town+cropped.jpg")
    assert ImageRef.from_url(url).alt == "Mining Town"


def test_furniture_page_parses():
    p = parse_page(read_fixture("furniture.html"))
    assert p.title == "Furniture"
    assert "# Furniture Designs and Renderings" in p.body_md
    assert "## Mid Century inspired furniture pieces" in p.body_md
    assert len(p.images) == 12  # hero + 11 gallery
    assert all(i.url.endswith("?format=original") for i in p.images)


def test_pagination_is_not_content():
    body = parse_page(read_fixture("furniture.html")).body_md
    assert "Sunlight Aerospace" not in body and "Previous" not in body


def test_gallery_run_is_wrapped():
    body = parse_page(read_fixture("furniture.html")).body_md
    assert body.count("{{< gallery >}}") == 1 and "{{< /gallery >}}" in body


def test_artwork_page_parses():
    p = parse_page(read_fixture("artwork.html"))
    assert len(p.images) == 33
    assert p.title == "Artwork"  # was "Gallery 3"


def test_youtube_video_becomes_shortcode():
    assert "{{< youtube m99OWBQ-08g >}}" in parse_page(read_fixture("drones.html")).body_md


def test_resume_pdf_link_unwrapped():
    body = parse_page(read_fixture("resume.html")).body_md
    assert ("https://docs.google.com/document/d/12fpsPhfVp-A-KDXRHf3d8zxYKshoC95KevShh2uwO_g"
            "/export?format=pdf") in body
    assert "docs.google.com/viewer" not in body


def test_list_page_tiles():
    p = parse_page(read_fixture("portfolio.html"))
    assert [t.slug for t in p.tiles] == [
        "additive-fly-reel", "project-two-a3pnr", "furniture", "sunlight-aerospace"]
    assert all(t.image.url.endswith("?format=original") for t in p.tiles)
    assert p.images == []  # tile images are not page content


def test_line_break_inside_paragraph_is_kept():
    from bs4 import BeautifulSoup
    from import_squarespace import block_md
    el = BeautifulSoup("<div><p><br>Engineer, 2021 <br>Designer, 2019 <br> <br></p></div>",
                       "html.parser").div
    hard_break = "\\" + "\n"  # Markdown hard line break: backslash then newline
    assert block_md(el) == ["Engineer, 2021" + hard_break + "Designer, 2019"]
