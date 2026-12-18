"""Generate the review queue or serve the local review UI."""

from __future__ import annotations

import argparse
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from reply_engine import process_inbox

ROOT = Path(__file__).parent
INPUT = ROOT / "data" / "client-inbox.json"
OUTPUT = ROOT / "output" / "review-queue.json"


def load_results() -> list[dict]:
    return process_inbox(json.loads(INPUT.read_text(encoding="utf-8")))


def generate() -> Path:
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(json.dumps(load_results(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return OUTPUT


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT / "web"), **kwargs)

    def do_GET(self):  # noqa: N802
        if self.path == "/api/reviews":
            body = json.dumps(load_results(), ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

    def log_message(self, fmt: str, *args) -> None:
        print(f"[kelvin] {fmt % args}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Kelvin reply review assistant")
    parser.add_argument("--generate", action="store_true", help="write output/review-queue.json and exit")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    if args.generate:
        print(f"Wrote {generate()}")
        return
    generate()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Kelvin Reply Assist → http://127.0.0.1:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()

