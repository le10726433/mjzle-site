"""One-time import of mjzle.com content from the live Squarespace site.

Usage:
    python tools/import_squarespace.py --out content --archive <dir>

Writes Hugo page bundles (index.md plus original-size images) under --out,
and a raw copy of every page and image under --archive.
"""
from __future__ import annotations

import argparse
import html as htmllib
import json
import re
import shutil
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import parse_qs, unquote, unquote_plus, urlparse

from bs4 import BeautifulSoup, NavigableString, Tag

SITE = "https://www.mjzle.com"
TITLE_FIXES = {"Gallery 3": "Artwork", "Contact 1": "Contact"}

# url path -> (content dir relative to --out, weight, is_project)
PAGES = {
    "/": ("", 0, False),
    "/about": ("about", 0, False),
    "/resume": ("resume", 0, False),
    "/contact": ("contact", 0, False),
    "/artwork": ("artwork", 0, False),
    "/portfolio": ("portfolio", 1, False),
    "/personal-projects": ("personal-projects", 2, False),
    "/portfolio/additive-fly-reel": ("portfolio/additive-fly-reel", 1, True),
    "/portfolio/project-two-a3pnr": ("portfolio/project-two-a3pnr", 2, True),
    "/portfolio/furniture": ("portfolio/furniture", 3, True),
    "/portfolio/sunlight-aerospace": ("portfolio/sunlight-aerospace", 4, True),
    "/personal-projects/custom-faux-neon-signs": ("personal-projects/custom-faux-neon-signs", 1, True),
    "/personal-projects/custom-k40-50w-laser-cutter": ("personal-projects/custom-k40-50w-laser-cutter", 2, True),
    "/personal-projects/v1-engineering-lowrider-2-cnc": ("personal-projects/v1-engineering-lowrider-2-cnc", 3, True),
    "/personal-projects/drones-are-cool": ("personal-projects/drones-are-cool", 4, True),
    "/personal-projects/the-fish-releaser": ("personal-projects/the-fish-releaser", 5, True),
}
SECTIONS = {"/portfolio", "/personal-projects"}

CDN_RE = re.compile(r"https?://images\.squarespace-cdn\.com/content/v1/[^/]+/([^/]+)/([^?\"'\s]+)")
YOUTUBE_RE = re.compile(r"youtube\.com(?:%2F|/)+(?:embed(?:%2F|/)|watch(?:%3F|\?)v(?:%3D|=))([A-Za-z0-9_-]{11})")
JUNK_ALT_RE = re.compile(r"^(img|image|dsc|pxl|untitled|image-asset)\b|\d{6,}", re.I)


def safe_name(cdn_filename: str) -> str:
    """Lowercase, ASCII, hyphen-separated filename that keeps its extension."""
    name = unquote_plus(cdn_filename)
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    stem, dot, ext = name.rpartition(".")
    if not dot or not re.fullmatch(r"[A-Za-z0-9]{2,5}", ext):
        stem, ext = name, ""
    stem = re.sub(r"[^a-z0-9]+", "-", stem.lower()).strip("-") or "image"
    return f"{stem}.{ext.lower()}" if ext else stem


def alt_from_filename(cdn_filename: str) -> str:
    name = unquote_plus(cdn_filename)
    name = re.sub(r"\.[A-Za-z0-9]{2,5}$", "", name)
    name = re.sub(r"\bcropped\b", "", name, flags=re.I)
    name = re.sub(r"[-_\s]+", " ", name).strip()
    if JUNK_ALT_RE.search(name) or not re.search(r"[A-Za-z]{3,}", name):
        return ""
    return name


@dataclass
class ImageRef:
    url: str
    filename: str
    alt: str
    uuid: str = ""

    @classmethod
    def from_url(cls, url: str) -> "ImageRef":
        m = CDN_RE.search(url)
        if not m:
            raise ValueError(f"not a Squarespace CDN image: {url}")
        base = m.group(0)
        return cls(url=f"{base}?format=original", filename=safe_name(m.group(2)),
                   alt=alt_from_filename(m.group(2)), uuid=m.group(1))


@dataclass
class Tile:
    slug: str
    image: ImageRef
    title: str = ""


@dataclass
class Page:
    title: str
    body_md: str
    images: list[ImageRef] = field(default_factory=list)
    tiles: list[Tile] = field(default_factory=list)
    items: list[tuple[str, object]] = field(default_factory=list, repr=False)


# ---------- HTML -> Markdown (only the tags Squarespace text blocks use) ----------

def fix_href(href: str) -> str:
    href = htmllib.unescape(href.strip())
    p = urlparse(href)
    if p.netloc.endswith("docs.google.com") and p.path.startswith("/viewer"):
        inner = parse_qs(p.query).get("url")
        if inner:
            return unquote(inner[0])
    if p.netloc in ("mjzle.com", "www.mjzle.com"):
        return (p.path or "/") + (f"#{p.fragment}" if p.fragment else "")
    return href


BR = "\uE000"  # placeholder so whitespace collapsing can't eat the break
HARD_BREAK = "\\\n"  # Markdown hard line break: backslash, newline


def finish(text: str) -> str:
    """Trim a paragraph and turn break placeholders into Markdown hard breaks."""
    text = re.sub(r"^[\s]+|[\s]+$", "", text)
    return re.sub(r"\s*\uE000[\s\uE000]*", HARD_BREAK, text)


def inline_md(el) -> str:
    out = []
    for c in el.children:
        if isinstance(c, NavigableString):
            out.append(str(c).replace("\xa0", " "))
        elif isinstance(c, Tag):
            if c.name == "br":
                out.append(BR)
            elif c.name == "a" and c.get("href"):
                text = inline_md(c).strip()
                out.append(f"[{text}]({fix_href(c['href'])})" if text else "")
            elif c.name in ("strong", "b"):
                t = inline_md(c).strip()
                out.append(f"**{t}**" if t else "")
            elif c.name in ("em", "i"):
                t = inline_md(c).strip()
                out.append(f"*{t}*" if t else "")
            else:
                out.append(inline_md(c))
    return re.sub(r"[ \t]+", " ", "".join(out))


def block_md(el) -> list[str]:
    paras: list[str] = []
    for c in el.children:
        if not isinstance(c, Tag):
            continue
        if re.fullmatch(r"h[1-6]", c.name):
            t = finish(inline_md(c))
            if t:
                paras.append("#" * int(c.name[1]) + " " + t.replace(HARD_BREAK, " "))
        elif c.name == "p":
            t = finish(inline_md(c))
            if t:
                paras.append(t)
        elif c.name in ("ul", "ol"):
            items = [finish(inline_md(li)) for li in c.find_all("li", recursive=False)]
            mark = "-" if c.name == "ul" else "1."
            paras.append("\n".join(f"{mark} {i}" for i in items if i))
        elif c.name == "blockquote":
            t = inline_md(c).strip()
            if t:
                paras.append("> " + t)
        else:
            paras.extend(block_md(c))
    return paras


# ---------- page parsing ----------

def page_title(soup: BeautifulSoup) -> str:
    raw = soup.title.get_text() if soup.title else ""
    name = re.split(r"\s+[—–-]\s+", raw.strip())[0].strip()
    return TITLE_FIXES.get(name, name)


def cdn_url(img: Tag) -> str | None:
    for attr in ("data-src", "data-image", "src"):
        v = img.get(attr) or ""
        if CDN_RE.search(v):
            return v
    return None


def parse_page(html: str) -> Page:
    soup = BeautifulSoup(html, "html.parser")
    main = soup.find("main")
    # ("text", str) | ("img", ImageRef) | ("video", id) | ("banner", ImageRef) | ("banner_end", None)
    items: list[tuple[str, object]] = []
    seen: set[str] = set()
    tiles: list[Tile] = []

    def add_img(img: Tag) -> None:
        url = cdn_url(img)
        if not url:
            return
        ref = ImageRef.from_url(url)
        if ref.uuid not in seen:
            seen.add(ref.uuid)
            items.append(("img", ref))

    for sec in main.select("section.page-section"):
        classes = sec.get("class", [])
        if "cdk-section" in classes:  # portfolio grid: tiles, not content
            for a in sec.select("a[href]"):
                img = a.find("img")
                url = img and cdn_url(img)
                slug = a["href"].rstrip("/").rsplit("/", 1)[-1]
                if url and slug not in [t.slug for t in tiles]:
                    label = a.get_text(" ", strip=True) or (a.get("aria-label") or "")
                    tiles.append(Tile(slug=slug, image=ImageRef.from_url(url), title=label))
            continue
        if "gallery-section" in classes:
            for img in sec.find_all("img"):
                add_img(img)
            continue
        banner = None
        bg = sec.select_one(".section-background img")
        url = bg and cdn_url(bg)
        if url:  # background image: the section's text sits on top of it
            banner = ImageRef.from_url(url)
            seen.add(banner.uuid)
            items.append(("banner", banner))
        for block in sec.select(".sqs-block"):
            cls = block.get("class", [])
            if "html-block" in cls:
                content = block.select_one(".sqs-html-content") or block
                for para in block_md(content):
                    items.append(("text", para))
            elif "image-block" in cls:
                for img in block.find_all("img"):
                    add_img(img)
            elif "video-block" in cls:
                m = YOUTUBE_RE.search(htmllib.unescape(str(block)))
                if m:
                    items.append(("video", m.group(1)))
            elif "social-account-links-block" in cls or "social-account-links-v2-block" in cls:
                for a in block.select("a[href]"):
                    label = a.get("aria-label") or urlparse(a["href"]).netloc.split(".")[-2].title()
                    items.append(("text", f"[{label}]({a['href']})"))
        if banner:
            items.append(("banner_end", None))

    return Page(title=page_title(soup), body_md=render_items(items),
                images=[ref for kind, ref in items if kind in ("img", "banner")], tiles=tiles,
                items=items)


def render_items(items: list[tuple[str, object]]) -> str:
    out: list[str] = []
    i = 0
    while i < len(items):
        kind, val = items[i]
        if kind == "img":
            run = []
            while i < len(items) and items[i][0] == "img":
                run.append(items[i][1])
                i += 1
            lines = [f"![{r.alt}]({r.filename})" for r in run]
            if len(run) >= 2:
                out.append("{{< gallery >}}\n" + "\n".join(lines) + "\n{{< /gallery >}}")
            else:
                out.append(lines[0])
            continue
        if kind == "banner":
            out.append(f'{{{{< banner src="{val.filename}" >}}}}')
        elif kind == "banner_end":
            out.append("{{< /banner >}}")
        elif kind == "video":
            out.append(f"{{{{< youtube {val} >}}}}")
        else:
            out.append(str(val))
        i += 1
    return "\n\n".join(out) + "\n"


# ---------- CLI ----------

def unique_names(refs: list[ImageRef], taken: set[str]) -> None:
    for r in refs:
        stem, dot, ext = r.filename.rpartition(".")
        if not dot:
            stem, ext = r.filename, ""
        n, name = 1, r.filename
        while name in taken:
            n += 1
            name = f"{stem}-{n}" + (f".{ext}" if ext else "")
        r.filename = name
        taken.add(name)


EXT_BY_TYPE = {"image/jpeg": "jpg", "image/png": "png", "image/gif": "gif", "image/webp": "webp"}


# Squarespace's CDN transcodes to WebP/AVIF when the client accepts them, so
# ask only for the formats originals are uploaded in.
IMAGE_HEADERS = {"Accept": "image/jpeg,image/png,image/gif;q=0.9,*/*;q=0.1"}


def download(session, ref: ImageRef, dest_dir: Path) -> Path:
    resp = session.get(ref.url, headers=IMAGE_HEADERS, timeout=60)
    resp.raise_for_status()
    is_webp = resp.content[:4] == b"RIFF" and resp.content[8:12] == b"WEBP"
    if is_webp and not ref.filename.lower().endswith(".webp"):
        raise ValueError(f"CDN sent a transcoded webp for {ref.url}")
    if "." not in ref.filename:
        ctype = resp.headers.get("content-type", "").split(";")[0]
        ref.filename += "." + EXT_BY_TYPE.get(ctype, "jpg")
    path = dest_dir / ref.filename
    path.write_bytes(resp.content)
    return path


def front_matter(**fields) -> str:
    lines = ["---"]
    for k, v in fields.items():
        if v is not None and v != "":
            lines.append(f"{k}: {json.dumps(v, ensure_ascii=False)}")
    return "\n".join(lines + ["---", ""])


def main(argv: list[str] | None = None) -> int:
    import requests

    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path("content"))
    ap.add_argument("--archive", type=Path,
                    default=Path.home() / "Documents" / "mjzle-squarespace-archive")
    args = ap.parse_args(argv)

    session = requests.Session()
    session.headers["User-Agent"] = "Mozilla/5.0 (site migration)"
    thumbs: dict[str, ImageRef] = {}
    tile_titles: dict[str, str] = {}
    parsed: dict[str, Page] = {}

    for path in PAGES:
        resp = session.get(SITE + path, timeout=60)
        resp.raise_for_status()
        raw_dir = args.archive / "pages"
        raw_dir.mkdir(parents=True, exist_ok=True)
        (raw_dir / ((path.strip("/").replace("/", "_") or "index") + ".html")).write_text(resp.text, "utf8")
        parsed[path] = parse_page(resp.text)
        for t in parsed[path].tiles:
            thumbs[f"{path}/{t.slug}"] = t.image
            if t.title:
                tile_titles[f"{path}/{t.slug}"] = t.title

    for path, page in parsed.items():
        rel, weight, is_project = PAGES[path]
        bundle = args.out / rel if rel else args.out
        bundle.mkdir(parents=True, exist_ok=True)
        index = bundle / ("_index.md" if path == "/" or path in SECTIONS else "index.md")
        for old in bundle.iterdir():  # replace previously imported images
            if old.is_file() and old.suffix.lower() in (".jpg", ".jpeg", ".png", ".gif", ".webp"):
                old.unlink()
        taken: set[str] = set()
        unique_names(page.images, taken)
        thumb = thumbs.get(path)
        if thumb:
            thumb.filename = "thumb-" + thumb.filename
            unique_names([thumb], taken)
        img_archive = args.archive / "images" / (rel or "home")
        img_archive.mkdir(parents=True, exist_ok=True)
        for ref in page.images + ([thumb] if thumb else []):
            f = download(session, ref, bundle)
            shutil.copy2(f, img_archive / f.name)
        body = render_items(page.items)  # re-render: filenames are final now
        index.write_text(front_matter(
            title=tile_titles.get(path, page.title), weight=weight,
            hero=page.images[0].filename if is_project and page.images else None,
            thumb=thumb.filename if thumb else None,
        ) + "\n" + body, "utf8")
        print(f"{path:55} {len(page.images):3} images -> {index}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
