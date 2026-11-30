#!/usr/bin/env python3
"""Launch the RS REGION payroll app.

    python run.py            # start the app (desktop window if pywebview is installed,
                             # otherwise opens your web browser)
    python run.py --seed     # load the October 2026 sample data, then start
    python run.py --no-window # force plain browser mode
    python run.py --port 5005 # choose a port

Data lives in payroll.db next to this file (or in %LOCALAPPDATA%\\RS REGION Payroll
when installed in a protected Program Files folder). Back it up by copying that one file.
"""
import argparse
import ctypes
import io
import os
import socket
import sys
import threading
import time
import webbrowser

# Ensure stdout/stderr exist when running as a frozen windowed executable (--noconsole)
if sys.stdout is None:
    try:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    except OSError:
        sys.stdout = io.StringIO()
if sys.stderr is None:
    try:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")
    except OSError:
        sys.stderr = io.StringIO()

from payroll.app import create_app
from payroll.db import init_db, db_exists
from payroll.seed import seed


def _pick_port(host, preferred_port):
    """Use preferred_port if free; otherwise pick an available ephemeral port."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind((host, preferred_port))
            return preferred_port
        except OSError:
            s.bind((host, 0))
            return s.getsockname()[1]


def _wait_for_server(host, port, timeout=5.0):
    """Wait until the Flask server is accepting connections."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with socket.create_connection((host, port), timeout=0.2):
                return True
        except OSError:
            time.sleep(0.05)
    return False


def main():
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("RSRegion.Payroll.App.1")
        except Exception:
            pass

    ap = argparse.ArgumentParser(description="RS REGION payroll")
    ap.add_argument("--seed", action="store_true", help="load sample Oct 2026 data")
    ap.add_argument("--no-window", action="store_true", help="force browser mode")
    ap.add_argument("--port", type=int, default=5000)
    ap.add_argument("--host", default="127.0.0.1")
    args = ap.parse_args()

    first_time_missing = not db_exists()
    init_db()
    if args.seed or (getattr(sys, "frozen", False) and first_time_missing):
        seed(verbose=not getattr(sys, "frozen", False))

    port = _pick_port(args.host, args.port)
    app = create_app()
    url = f"http://{args.host}:{port}/"

    def run_server():
        app.run(host=args.host, port=port, debug=False, use_reloader=False, threaded=True)

    if args.no_window:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
        run_server()
        return

    # Try a native desktop window (pywebview); fall back to browser.
    try:
        import webview  # pywebview
        webview.settings["ALLOW_DOWNLOADS"] = True
        t = threading.Thread(target=run_server, daemon=True)
        t.start()
        _wait_for_server(args.host, port, timeout=5.0)
        webview.create_window("RS REGION Payroll", url, width=1100, height=820)
        webview.start()
    except Exception:
        print(f"pywebview not available — open {url} in your browser.")
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
        run_server()


if __name__ == "__main__":
    main()
