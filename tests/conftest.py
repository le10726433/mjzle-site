import shutil
import subprocess
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent

OLD_PATHS = [
    "/",
    "/about",
    "/resume",
    "/portfolio",
    "/portfolio/additive-fly-reel",
    "/portfolio/project-two-a3pnr",
    "/portfolio/furniture",
    "/portfolio/sunlight-aerospace",
    "/personal-projects",
    "/personal-projects/custom-faux-neon-signs",
    "/personal-projects/custom-k40-50w-laser-cutter",
    "/personal-projects/v1-engineering-lowrider-2-cnc",
    "/personal-projects/drones-are-cool",
    "/personal-projects/the-fish-releaser",
    "/artwork",
    "/contact",
]

RESUME_PDF = (
    "https://docs.google.com/document/d/"
    "12fpsPhfVp-A-KDXRHf3d8zxYKshoC95KevShh2uwO_g/export?format=pdf"
)


def hugo_exe() -> str:
    exe = shutil.which("hugo")
    if exe:
        return exe
    links = Path.home() / "AppData/Local/Microsoft/WinGet/Links/hugo.exe"
    if links.exists():
        return str(links)
    pytest.fail("hugo not found on PATH")


def build(dest: Path, base: str = "/", source: Path = ROOT) -> Path:
    """Build the site at source into dest with the given baseURL and return dest."""
    subprocess.run(
        [hugo_exe(), "--minify", "--quiet", "--source", str(source),
         "--destination", str(dest), "--baseURL", base],
        check=True,
    )
    return dest


@pytest.fixture(scope="session")
def built_site(tmp_path_factory) -> Path:
    return build(tmp_path_factory.mktemp("site"))


def html(site: Path, path: str) -> str:
    return (site / path.strip("/") / "index.html").read_text("utf8")


def soup(site: Path, path: str) -> BeautifulSoup:
    return BeautifulSoup(html(site, path), "html.parser")


COPY_IGNORE = shutil.ignore_patterns(".git", "public", ".superpowers", "__pycache__", ".pytest_cache")


@pytest.fixture(scope="session")
def owner_edit_site(tmp_path_factory) -> Path:
    """The site as the owner might change it: a new project with a phone photo
    (EXIF-rotated), a filename typed with a space, and one more artwork."""
    from PIL import Image

    src = tmp_path_factory.mktemp("src") / "site"
    shutil.copytree(ROOT, src, ignore=COPY_IGNORE)
    bundle = src / "content" / "personal-projects" / "new-thing"
    bundle.mkdir()
    exif = Image.Exif()
    exif[0x0112] = 6  # Orientation: rotate 90° CW to display
    Image.new("RGB", (2000, 1000), "red").save(bundle / "phone.jpg", exif=exif)
    Image.new("RGB", (3000, 2000), "blue").save(bundle / "big.jpg")
    (bundle / "index.md").write_text(
        '---\ntitle: "New Thing"\nweight: 6\nthumb: "phone.jpg"\n---\n\n'
        "# New Thing\n\n![](phone.jpg)\n\n![](big.jpg)\n\n![](Phone Photo.jpg)\n", "utf8")
    Image.new("RGB", (900, 900), "green").save(src / "content" / "artwork" / "new-art.jpg")
    art = src / "content" / "artwork" / "index.md"
    art.write_text(art.read_text("utf8").replace(
        "{{< /gallery >}}", "![New Art](new-art.jpg)\n{{< /gallery >}}"), "utf8")
    return build(tmp_path_factory.mktemp("owner-site"), "/", source=src)
