#!/usr/bin/env python3
"""Launcher for get_name Windows EXE.

Starts the FastAPI backend and opens the browser automatically.
"""

from __future__ import annotations

import sys
import threading
import webbrowser
from pathlib import Path

import uvicorn


def open_browser(port: int = 8000, delay: float = 2.0) -> None:
    """Open browser after a short delay."""
    import time

    time.sleep(delay)
    url = f"http://127.0.0.1:{port}"
    print(f"Opening browser: {url}")
    webbrowser.open(url)


def main() -> None:
    # When running from PyInstaller, data is in sys._MEIPASS
    if getattr(sys, "frozen", False):
        base_dir = Path(sys._MEIPASS)
    else:
        base_dir = Path(__file__).parent

    # Ensure data directory exists
    data_dir = base_dir / "data"
    if not data_dir.exists():
        print(f"ERROR: Data directory not found at {data_dir}")
        print("Please ensure data files are included in the build.")
        input("Press Enter to exit...")
        sys.exit(1)

    port = 8000

    # Open browser in background thread
    browser_thread = threading.Thread(target=open_browser, args=(port, 2.5), daemon=True)
    browser_thread.start()

    print("=" * 50)
    print("get_name - 中文古诗文起名")
    print("=" * 50)
    print(f"Server starting at http://127.0.0.1:{port}")
    print("Press Ctrl+C to stop")
    print("=" * 50)

    # Start uvicorn server
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=port,
        log_level="info",
        reload=False,
    )


if __name__ == "__main__":
    main()
