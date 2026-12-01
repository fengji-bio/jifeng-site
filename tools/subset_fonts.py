# -*- coding: utf-8 -*-
"""Re-generate the self-hosted webfonts in assets/fonts/.

Run from the repository root (ji-feng-site/):

    python tools/subset_fonts.py          # needs: pip install fonttools brotli

- Playfair Display & Inter: download the Latin subsets from @fontsource (jsDelivr).
- Noto Serif SC & Noto Sans SC: download the chunked Google-Fonts build from
  @fontsource, merge the ~102 unicode-range chunks per weight, then subset with
  fonttools to the characters the site actually uses (~720 glyphs), output woff2.

The character set is collected from the built pages and data/*.json, so run
build.py once first if you have just added new content.
"""
import tarfile
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent   # ji-feng-site/tools
ROOT = HERE.parent                        # ji-feng-site
WORK = ROOT / ".fontwork"                 # temp, git-ignored
ASSETS = ROOT / "assets" / "fonts"
ASSETS.mkdir(parents=True, exist_ok=True)

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"}
_SSL = __import__("ssl").create_default_context()
_SSL.check_hostname = False
_SSL.verify_mode = __import__("ssl").CERT_NONE


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=180, context=_SSL) as r:
        return r.read()


def collect_charset():
    files = [ROOT / "index.html", ROOT / "en/index.html", ROOT / "privacy/index.html",
             ROOT / "en/privacy/index.html", ROOT / "404.html",
             ROOT / "data/content.json", ROOT / "data/content.en.json", ROOT / "data/strings.json"]
    s = set()
    for c in range(0x20, 0x7F):
        s.add(chr(c))
    for f in files:
        if f.exists():
            for ch in f.read_text(encoding="utf-8"):
                s.add(ch)
    return "".join(sorted(s))


def build_latin():
    families = {"playfair-display": [400, 500, 600, 700], "inter": [200, 300, 400, 500, 600]}
    for fam, weights in families.items():
        for w in weights:
            out = ASSETS / f"{fam}-{w}.woff2"
            if out.exists() and out.stat().st_size > 0:
                continue
            data = fetch(f"https://cdn.jsdelivr.net/npm/@fontsource/{fam}/files/{fam}-latin-{w}-normal.woff2")
            out.write_bytes(data)
            print("latin", out.name, len(data), flush=True)


def extract_cjk():
    for fam in ["noto-serif-sc", "noto-sans-sc"]:
        d = WORK / fam
        if (d / "package" / "files").exists():
            continue
        tgz = WORK / f"fontsource-{fam}-5.2.5.tgz"
        if not tgz.exists():
            tgz.write_bytes(fetch(f"https://registry.npmmirror.com/@fontsource/{fam}/-/{fam}-5.2.5.tgz"))
        d.mkdir(parents=True, exist_ok=True)
        with tarfile.open(tgz, "r:gz") as t:
            t.extractall(d, filter="data")
        print("extracted", fam, flush=True)


def build_cjk(charset):
    from fontTools.merge import Merger
    from fontTools.ttLib import TTFont
    from fontTools.subset import Subsetter, Options
    for fam, weights in {"noto-serif-sc": [500, 600, 700], "noto-sans-sc": [300, 400, 500, 700]}.items():
        filesdir = WORK / fam / "package" / "files"
        for w in weights:
            out = ASSETS / f"{fam}-{w}.woff2"
            if out.exists() and out.stat().st_size > 0:
                continue
            chunks = sorted(filesdir.glob(f"{fam}-*-{w}-normal.woff2"))
            print(f"merging {fam} {w}: {len(chunks)} chunks", flush=True)
            fonts = [TTFont(str(f)) for f in chunks]
            merged = Merger().merge(fonts)
            options = Options()
            options.flavor = "woff2"
            options.hinting = False
            sub = Subsetter(options=options)
            sub.populate(text=charset)
            sub.subset(merged)
            merged.flavor = "woff2"
            merged.save(str(out))
            print("->", out.name, out.stat().st_size, flush=True)
            merged.close()
            for f in fonts:
                f.close()


def main():
    charset = collect_charset()
    print("charset size:", len(charset), flush=True)
    build_latin()
    extract_cjk()
    build_cjk(charset)
    print("done.", flush=True)


if __name__ == "__main__":
    main()
