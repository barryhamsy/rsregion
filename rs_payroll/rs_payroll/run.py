#!/usr/bin/env python3
"""Launch the RS REGION payroll app.

    python run.py            # start the app (desktop window if pywebview is installed,
                             # otherwise opens your web browser)
    python run.py --seed     # load the October 2026 sample data, then start
    python run.py --no-window # force plain browser mode
    python run.py --port 5005 # choose a port

Data lives in payroll.db next to this file. Back it up by copying that one file.
"""
import argparse
import threading
import webbrowser

from payroll.app import create_app
from payroll.db import init_db
from payroll.seed import seed


def main():
    ap = argparse.ArgumentParser(description="RS REGION payroll")
    ap.add_argument("--seed", action="store_true", help="load sample Oct 2026 data")
    ap.add_argument("--no-window", action="store_true", help="force browser mode")
    ap.add_argument("--port", type=int, default=5000)
    ap.add_argument("--host", default="127.0.0.1")
    args = ap.parse_args()

    init_db()
    if args.seed:
        seed()

    app = create_app()
    url = f"http://{args.host}:{args.port}/"

    def run_server():
        app.run(host=args.host, port=args.port, debug=False, use_reloader=False)

    if args.no_window:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
        run_server()
        return

    # Try a native desktop window (your usual pywebview setup); fall back to browser.
    try:
        import webview  # pywebview
        t = threading.Thread(target=run_server, daemon=True)
        t.start()
        webview.create_window("RS REGION Payroll", url, width=1100, height=820)
        webview.start()
    except Exception:
        print(f"pywebview not available — open {url} in your browser.")
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
        run_server()


if __name__ == "__main__":
    main()
