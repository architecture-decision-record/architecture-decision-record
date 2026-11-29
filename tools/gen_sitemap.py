#!/usr/bin/env python3
"""Generate the sitemap index and per-locale sitemaps for search engines.

Run:  python3 tools/gen_sitemap.py

Writes sitemap.xml (a sitemap index listing every locale) and
sitemaps/<code>.xml (one file per locale, named by locale) to the repository
root, or to $SITEMAP_OUT. Both are build output; never hand-edit them.

One flat file would grow with the square of the locale count, because every URL
lists every translation as an hreflang alternate, and would pass the sitemap
protocol limits of 50 MB and 50,000 URLs. Per-locale files stay small. The
generator warns when any file nears a limit.

URLs come from locales/<code>/sitemap.xml when present; for a locale without
one they are derived from the locale's content directories. Translations are
matched through the shared .locale-peer-id files, falling back to an identical
path under another locale. Each URL lists all its translations as hreflang
alternates (including itself), plus x-default pointing at the en-us page.
"""
import collections
import glob
import html
import os
import re
import sys
import urllib.parse
from xml.sax.saxutils import escape

ROOT = os.environ.get("SITEMAP_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.environ.get("SITEMAP_OUT") or ROOT
LOCALES = os.path.join(ROOT, "locales")
DEFAULT_LOCALE = "en-us"
MAX_URLS, MAX_BYTES = 50000, 50 * 1024 * 1024
LOC = re.compile(r"<loc>\s*([^<]*?)\s*</loc>")


def read_locs(code):
    """URLs from locales/<code>/sitemap.xml, or None when it is absent."""
    path = os.path.join(LOCALES, code, "sitemap.xml")
    if not os.path.exists(path):
        return None
    return [html.unescape(u) for u in LOC.findall(open(path, encoding="utf-8").read())]


def derive_pages(code):
    """Relative page paths from content: directories holding index.md, and other .md files."""
    base = os.path.join(LOCALES, code)
    dirs, files = set(), set()
    for dp, dn, fn in os.walk(base):
        dn[:] = [d for d in dn if not d.startswith(".")]
        rel = os.path.relpath(dp, base)
        rel = "" if rel == "." else rel.replace(os.sep, "/") + "/"
        if "index.md" in fn:
            dirs.add(rel)
        for f in fn:
            if f.endswith(".md") and f not in ("index.md", "README.md"):
                files.add(rel + f[:-3] + "/")
    return dirs, files


def rel_of(url, code, site):
    """Path of url below /<code>/, percent-decoded; None when it is not under that locale."""
    prefix = f"{site}/{code}/"
    return urllib.parse.unquote(url[len(prefix):]) if url.startswith(prefix) else None


_top = {}


def top_dirs(code):
    """peer id -> directory name for the top-level directories of a locale."""
    if code not in _top:
        m = {}
        base = os.path.join(LOCALES, code)
        for d in os.listdir(base):
            f = os.path.join(base, d, ".locale-peer-id")
            if os.path.exists(f):
                m[open(f, encoding="utf-8").read().strip()] = d
        _top[code] = m
    return _top[code]


def real_rel(code, rel):
    """URLs name a section by its en-us directory (such as topics); the locale's directory may be translated."""
    first, _, rest = rel.partition("/")
    if not first or os.path.isdir(os.path.join(LOCALES, code, first)):
        return rel
    f = os.path.join(LOCALES, DEFAULT_LOCALE, first, ".locale-peer-id")
    if os.path.exists(f):
        local = top_dirs(code).get(open(f, encoding="utf-8").read().strip())
        if local:
            return local + "/" + rest
    return rel


def peer_key(code, rel):
    """Peer id from .locale-peer-id for the page, else the identical relative path."""
    p = os.path.join(LOCALES, code, real_rel(code, rel).rstrip("/"))
    for cand in (os.path.join(p, ".locale-peer-id"), p + ".locale-peer-id"):
        if os.path.exists(cand):
            v = open(cand, encoding="utf-8").read().strip()
            if v:
                return "id:" + v
    return "path:" + rel


def main():
    codes = sorted(d for d in os.listdir(LOCALES)
                   if os.path.isdir(os.path.join(LOCALES, d)) and not d.startswith("."))
    existing = {c: read_locs(c) for c in codes}
    have = [c for c in codes if existing[c]]
    if not have:
        sys.exit("no locales/*/sitemap.xml to take the site address from")
    origins = collections.Counter(re.match(r"https?://[^/]+", u).group(0)
                                  for c in have for u in existing[c] if re.match(r"https?://[^/]+", u))
    site = origins.most_common(1)[0][0]
    # Choose between "directories only" and "directories plus files" using a locale with a sitemap.
    mode_files = False
    ref = next((c for c in have if c == DEFAULT_LOCALE), have[0])
    ref_rel = {rel_of(u, ref, site) for u in existing[ref]} - {None}
    d, f = derive_pages(ref)
    if len(ref_rel - (d | f)) < len(ref_rel - d) and len((d | f) - ref_rel) <= len(d | f) * 0.2 + 2:
        mode_files = True
    pages = {}  # code -> [(url, rel)]
    for c in codes:
        if existing[c]:
            ps = [(u, rel_of(u, c, site)) for u in existing[c]]
            ps = [(u, r) for u, r in ps if r is not None]
        else:
            d, f = derive_pages(c)
            rels = {""} | d | (f if mode_files else set())
            ps = []
            for r in sorted(rels):
                ps.append((f"{site}/{c}/" + urllib.parse.quote(r), r))
        pages[c] = ps
    # Group translations.
    groups = collections.defaultdict(lambda: collections.defaultdict(list))
    for c, ps in pages.items():
        for u, r in ps:
            groups[peer_key(c, r)][c].append(u)
    os.makedirs(os.path.join(OUT, "sitemaps"), exist_ok=True)
    worst_urls = worst_bytes = 0
    for c in codes:
        out = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
               'xmlns:xhtml="http://www.w3.org/1999/xhtml">']
        seen = set()
        for u, r in pages[c]:
            if u in seen:
                continue
            seen.add(u)
            out.append("  <url>")
            out.append(f"    <loc>{escape(u)}</loc>")
            g = groups[peer_key(c, r)]
            # A peer key must name exactly one page per locale, or the alternates would be ambiguous.
            if len(g) > 1 and all(len(v) == 1 for v in g.values()):
                for ac in sorted(g):
                    out.append(f'    <xhtml:link rel="alternate" hreflang="{ac}" href="{escape(g[ac][0])}"/>')
                if DEFAULT_LOCALE in g:
                    out.append(f'    <xhtml:link rel="alternate" hreflang="x-default" href="{escape(g[DEFAULT_LOCALE][0])}"/>')
            out.append("  </url>")
        out.append("</urlset>")
        data = ("\n".join(out) + "\n").encode("utf-8")
        with open(os.path.join(OUT, "sitemaps", f"{c}.xml"), "wb") as fh:
            fh.write(data)
        worst_urls, worst_bytes = max(worst_urls, len(seen)), max(worst_bytes, len(data))
        if len(seen) > MAX_URLS or len(data) > MAX_BYTES:
            sys.exit(f"sitemaps/{c}.xml exceeds the sitemap limits")
    idx = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    idx += [f"  <sitemap><loc>{escape(site)}/sitemaps/{c}.xml</loc></sitemap>" for c in codes]
    idx.append("</sitemapindex>")
    with open(os.path.join(OUT, "sitemap.xml"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(idx) + "\n")
    print(f"Wrote sitemap.xml index and {len(codes)} sitemaps/ for {site}; "
          f"largest {worst_urls} URLs, {worst_bytes / 1e6:.2f} MB.")


if __name__ == "__main__":
    main()
