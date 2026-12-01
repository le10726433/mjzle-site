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


def build(dest: Path, base: str = "/") -> Path:
    """Build the site into dest with the given baseURL and return dest."""
    subprocess.run(
        [hugo_exe(), "--minify", "--quiet", "--source", str(ROOT),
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
