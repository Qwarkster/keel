#!/usr/bin/env python3
"""Static file server for the Keel browser build.

Serves dist/ (built by tools/build_web.sh) when present, otherwise the web/
shell. Uses the Python 3 standard library only and serves .wasm files with the
application/wasm MIME type so WebAssembly.instantiateStreaming works.
"""

from __future__ import annotations

import argparse
import functools
import http.server
import mimetypes
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

mimetypes.add_type("application/wasm", ".wasm")
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("application/json", ".json")


class Handler(http.server.SimpleHTTPRequestHandler):
    """SimpleHTTPRequestHandler with explicit wasm/javascript MIME types."""

    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".wasm": "application/wasm",
        ".js": "text/javascript",
        ".json": "application/json",
    }

    def log_message(self, format: str, *args: object) -> None:
        sys.stderr.write("%s - %s\n" % (self.address_string(), format % args))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dir",
        default=None,
        help="directory to serve (default: dist/ when built, otherwise web/)",
    )
    parser.add_argument("--bind", default="127.0.0.1", help="address to bind")
    parser.add_argument("--port", type=int, default=8080, help="port to bind")
    args = parser.parse_args(argv)

    default_dir = ROOT / "dist" if (ROOT / "dist").is_dir() else ROOT / "web"
    directory = Path(args.dir) if args.dir else default_dir
    if not directory.is_dir():
        print(f"error: directory not found: {directory}", file=sys.stderr)
        return 1

    handler = functools.partial(Handler, directory=str(directory))
    with http.server.ThreadingHTTPServer((args.bind, args.port), handler) as httpd:
        print(
            f"serving {directory} at http://{args.bind}:{args.port}/ (Ctrl-C to stop)",
            flush=True,
        )
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
