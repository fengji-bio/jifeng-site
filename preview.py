"""Local preview for the Ji Feng personal framework."""
import argparse
import sys
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

from build import public_files, render
from content import ROOT, IMAGE_MIME_TYPES, ContentError


class PublicHandler(SimpleHTTPRequestHandler):
    """Serve the same public resource list that is used for deployment packages."""

    # Image MIME types must not depend on a local Windows registry association.
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, **IMAGE_MIME_TYPES}

    def __init__(self, *args, allowed, **kwargs):
        self.allowed = allowed
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def send_head(self):
        relative = unquote(urlsplit(self.path).path).lstrip("/")
        if relative == "privacy":
            self.send_response(308)
            self.send_header("Location", "/privacy/")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return None
        relative = {"": "index.html", "privacy/": "privacy/index.html"}.get(relative, relative)
        if relative not in self.allowed:
            self.send_error(404, "Not found")
            return None
        return super().send_head()

    def list_directory(self, path):
        self.send_error(404, "Not found")
        return None

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--open", action="store_true")
    parser.add_argument("--studio", action="store_true", help="开启仅本机可用的照片工作台")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("端口必须在 1–65535 之间。")
    try:
        data = render()
        allowed = public_files(data)
        if args.studio:
            from studio import Studio, StudioMixin

            class StudioHandler(StudioMixin, PublicHandler):
                pass

            studio = Studio(allowed)
            handler = partial(StudioHandler, allowed=allowed, studio=studio)
        else:
            handler = partial(PublicHandler, allowed=allowed)
        server = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    except (ContentError, OSError) as error:
        mode = " --studio" if args.studio else ""
        print(f"预览启动失败：{error}\n若端口被占用，可运行 python preview.py{mode} --port 8767。", file=sys.stderr)
        sys.exit(1)
    address = f"http://127.0.0.1:{args.port}/"
    if args.studio:
        print(f"照片工作台：{address}studio/\n网站预览：{address}\n保存后自动更新本机网站；按 Ctrl+C 停止。", flush=True)
    else:
        print(f"本地预览：{address}\n按 Ctrl+C 停止。新增图片后请重新启动预览。", flush=True)
    if args.open:
        webbrowser.open(address + ("studio/" if args.studio else ""))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
