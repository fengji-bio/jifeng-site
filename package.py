"""Generate a runnable source archive and a static deployment archive."""

import os
import sys
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from build import public_files, render
from content import ROOT, ContentError, asset_path, configured_images

SOURCE_FILES = (
    "build.py", "gallery.py", "content.py", "preview.py", "package.py", "package.json", ".gitignore",
    "README.md", "data/content.json", "data/content.en.json", "data/strings.json", "templates/index.html",
    "templates/privacy.html", "templates/404.html", "templates/favicon.svg",
    "templates/icons.json", "tests/test_publication.py",
)


def archive(destination, files, prefix=""):
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(dir=destination.parent, prefix="." + destination.stem + ".", suffix=".tmp", delete=False) as stream:
            temp_path = Path(stream.name)
        with ZipFile(temp_path, "w", compression=ZIP_DEFLATED, compresslevel=9) as package:
            for relative, source in sorted(files.items()):
                package.write(source, prefix + relative)
        os.replace(temp_path, destination)
    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink()
    print(f"已生成：{destination}（{len(files)} 个文件，{destination.stat().st_size:,} 字节）", flush=True)


def main():
    data = render()
    public = public_files(data)
    sources = {**public, **{name: ROOT / name for name in SOURCE_FILES}}
    for field, value in configured_images(data, include_drafts=True):
        if not value.strip():
            continue
        try:
            relative = asset_path(value, field)
        except ContentError:
            continue  # A draft may name a not-yet-added image; never copy an unsafe path.
        sources[relative] = ROOT / relative
    for relative, path in sources.items():
        if not path.is_file():
            raise ContentError(f"源码文件缺失：{relative}")
    archive(ROOT.parent / "ji-feng-template.zip", sources, "ji-feng-site/")
    archive(ROOT.parent / "ji-feng-public.zip", public)


if __name__ == "__main__":
    try:
        main()
    except (ContentError, OSError) as error:
        print(f"打包失败：{error}", file=sys.stderr)
        sys.exit(1)
