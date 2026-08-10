"""
Desktop entry point — opens the CPA Agent as a native window.

Starts the FastAPI server (which also serves the built React UI) on a
background thread bound to localhost, waits for it to come up, then opens a
native pywebview window pointing at it. This is what the packaged .app runs.

Run from source:
    cd backend && python desktop.py
Package into a macOS .app:
    see build_macos.sh / desktop.spec
"""

import socket
import threading
import time
import urllib.error
import urllib.request

import uvicorn

from app.main import app

HOST = "127.0.0.1"
WINDOW_TITLE = "Finance · CPA Agent"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((HOST, 0))
        return s.getsockname()[1]


def _wait_until_up(url: str, timeout: float = 30.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1) as resp:
                if resp.status == 200:
                    return True
        except (urllib.error.URLError, ConnectionError, OSError):
            time.sleep(0.2)
    return False


def _start_server(port: int) -> threading.Thread:
    config = uvicorn.Config(app, host=HOST, port=port, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    return thread


def main() -> None:
    port = _free_port()
    _start_server(port)

    base = f"http://{HOST}:{port}"
    if not _wait_until_up(f"{base}/api/health"):
        raise SystemExit("The application server failed to start.")

    # Imported here so importing this module (e.g. in tests) doesn't require a
    # display / GUI toolkit.
    import webview

    webview.create_window(
        WINDOW_TITLE,
        base,
        width=1280,
        height=860,
        min_size=(900, 600),
    )
    webview.start()


if __name__ == "__main__":
    main()
