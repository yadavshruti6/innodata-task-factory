#!/usr/bin/env python3
"""Task Factory dashboard server — Innodata AI Hackathon 2026.

Stdlib-only (http.server). Serves the static dashboard plus the task
packages and evaluation results, and exposes a JSON API the dashboard
uses to display live (honest) validation status.

Usage:
    python3 src/dashboard.py            # serves on http://localhost:8000
    python3 src/dashboard.py 8080       # custom port

Routes:
    /                    -> web/index.html
    /api/packages        -> JSON summary of every task package on disk
    /task_packages/...   -> task package files (specs, images)
    /results/...         -> evaluation result JSON files
"""

import json
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / "web"
PACKAGES_DIR = ROOT / "task_packages"
RESULTS_DIR = ROOT / "results"


def load_packages() -> list:
    """Build the package summary from the files actually on disk.

    A package is only reported as 'validated' when its eval file exists
    and says so; otherwise it is 'pending_validation'. Nothing is faked.
    """
    packages = []
    if not PACKAGES_DIR.exists():
        return packages
    for pkg_dir in sorted(PACKAGES_DIR.iterdir()):
        if not pkg_dir.is_dir():
            continue
        spec_path = pkg_dir / "task_spec.json"
        eval_path = RESULTS_DIR / f"{pkg_dir.name}_eval.json"
        spec = {}
        if spec_path.exists():
            spec = json.loads(spec_path.read_text())
        eval_record = {}
        if eval_path.exists():
            eval_record = json.loads(eval_path.read_text())
        status = eval_record.get("status") if eval_record else "pending_validation"
        pkg = {
            "task_id": pkg_dir.name,
            "status": status,
            "spec": spec,
            "eval": eval_record,
        }
        packages.append(pkg)
    return packages


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self.path = "/web/index.html"
        elif self.path == "/api/packages":
            self._send_json({"packages": load_packages()})
            return
        super().do_GET()

    def _send_json(self, payload: dict):
        body = json.dumps(payload, indent=2).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):  # keep console quiet
        sys.stderr.write("[dashboard] " + fmt % args + "\n")


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Task Factory dashboard: http://localhost:{port}/")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
