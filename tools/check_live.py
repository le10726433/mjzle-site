"""Check that mjzle.com (and www) are served by GitHub Pages over valid HTTPS.

Usage:
    python tools/check_live.py [--host mjzle.com]

Exits 0 only when DNS for the host and www points at GitHub Pages, every old
URL path returns 200 from GitHub with a "— Michael Le" title (with and without
a trailing slash), and the HTTPS certificate is valid.
"""
from __future__ import annotations

import argparse
import re
import sys

GITHUB_IPS = {"185.199.108.153", "185.199.109.153", "185.199.110.153", "185.199.111.153"}
SQUARESPACE_IPS = {"198.185.159.144", "198.185.159.145", "198.49.23.144", "198.49.23.145"}

OLD_PATHS = [
    "/", "/about", "/resume", "/portfolio",
    "/portfolio/additive-fly-reel", "/portfolio/project-two-a3pnr",
    "/portfolio/furniture", "/portfolio/sunlight-aerospace",
    "/personal-projects", "/personal-projects/custom-faux-neon-signs",
    "/personal-projects/custom-k40-50w-laser-cutter",
    "/personal-projects/v1-engineering-lowrider-2-cnc",
    "/personal-projects/drones-are-cool", "/personal-projects/the-fish-releaser",
    "/artwork", "/contact",
]


def classify_ips(ips: list[str]) -> str:
    """'github', 'squarespace', 'mixed', 'other' or 'none' for a set of A records."""
    s = set(ips)
    if not s:
        return "none"
    if s <= GITHUB_IPS:
        return "github"
    if s <= SQUARESPACE_IPS:
        return "squarespace"
    if s & (GITHUB_IPS | SQUARESPACE_IPS):
        return "mixed"
    return "other"


def page_ok(status: int, headers: dict, body: str) -> tuple[bool, str]:
    server = {k.lower(): v for k, v in headers.items()}.get("server", "")
    if status != 200:
        return False, f"HTTP {status}"
    if "github" not in server.lower():
        return False, f"served by {server or 'unknown'}, not GitHub"
    if '"/mjzle-site/' in body:
        return False, "built for the preview address (/mjzle-site/ links): rerun the deploy"
    m = re.search(r"<title>(.*?)</title>", body, re.S)
    if not m or not m.group(1).strip().endswith("Michael Le"):
        return False, "unexpected page title"
    return True, "ok"


def resolve(name: str, rtype: str, session) -> list[str]:
    """Public DNS answer via DNS-over-HTTPS, so local caches don't hide changes."""
    r = session.get("https://cloudflare-dns.com/dns-query",
                    params={"name": name, "type": rtype},
                    headers={"accept": "application/dns-json"}, timeout=15)
    r.raise_for_status()
    return [a["data"].rstrip(".") for a in r.json().get("Answer", [])]


def main(argv: list[str] | None = None) -> int:
    import requests

    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="mjzle.com")
    host = ap.parse_args(argv).host
    s = requests.Session()
    s.headers["User-Agent"] = "mjzle-site live check"
    failures = 0

    for name in (host, f"www.{host}"):
        ips = resolve(name, "A", s)
        cname = [c for c in resolve(name, "CNAME", s)]
        kind = classify_ips([i for i in ips if re.fullmatch(r"[\d.]+", i)])
        ok = kind == "github"
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  DNS {name}: {kind} {ips}{' via ' + cname[0] if cname else ''}")

    for name in (host, f"www.{host}"):
        for path in OLD_PATHS:
            for variant in {path, path.rstrip("/") + "/"}:
                url = f"https://{name}{variant}"
                try:
                    r = s.get(url, timeout=20)
                    ok, why = page_ok(r.status_code, dict(r.headers), r.text)
                except requests.exceptions.SSLError as e:
                    ok, why = False, f"certificate problem: {e.__class__.__name__}"
                except requests.RequestException as e:
                    ok, why = False, f"{e.__class__.__name__}"
                failures += not ok
                if not ok:
                    print(f"FAIL  {url}: {why}")
    total = 2 + 2 * sum(len({p, p.rstrip('/') + '/'}) for p in OLD_PATHS)
    print(f"\n{total - failures}/{total} checks passed")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
