import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

from check_live import classify_ips, page_ok  # noqa: E402


def test_github_pages_ips():
    assert classify_ips(["185.199.108.153", "185.199.111.153"]) == "github"


def test_squarespace_ips():
    assert classify_ips(["198.185.159.144", "198.49.23.145"]) == "squarespace"


def test_mixed_or_unknown_ips():
    assert classify_ips(["185.199.108.153", "198.49.23.145"]) == "mixed"
    assert classify_ips([]) == "none"
    assert classify_ips(["104.21.1.1"]) == "other"


def test_page_ok_needs_github_server_and_title():
    good = "<html><head><title>Artwork — Michael Le</title></head></html>"
    assert page_ok(200, {"server": "GitHub.com"}, good) == (True, "ok")
    assert page_ok(200, {"server": "Squarespace"}, good)[0] is False
    assert page_ok(404, {"server": "GitHub.com"}, good)[0] is False
    assert page_ok(200, {"server": "GitHub.com"}, "<title>Other</title>")[0] is False


def test_page_built_for_preview_address_fails():
    # Built with the github.io sub-path: links and CSS 404 on mjzle.com
    body = ('<html><head><title>Michael Le</title>'
            '<link rel="stylesheet" href="/mjzle-site/css/site.min.css"></head></html>')
    ok, why = page_ok(200, {"server": "GitHub.com"}, body)
    assert ok is False and "preview" in why
