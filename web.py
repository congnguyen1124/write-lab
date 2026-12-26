"""Start WriteLab in a browser. The Mac app has its own entry point in main.py."""
import argparse
import os
import webbrowser

from writelab.web import LocalServer


def main():
    parser = argparse.ArgumentParser(description="Run WriteLab locally in your web browser.")
    parser.add_argument("--port", type=int, default=8765, help="loopback port (default 8765, 0 for a free port)")
    parser.add_argument("--no-open", action="store_true", help="print the private link without opening a tab")
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("Choose a port from 0 to 65535.")
    os.umask(0o077)
    try:
        server = LocalServer(args.port)
    except OSError as exc:
        parser.exit(1, f"Could not start WriteLab ({exc}). Try --port 0 for a free port.\n")
    with server:
        print(f"WriteLab · Private link for this session\n{server.url}\n"
              "Keep this Terminal open. Press Control+C to stop.", flush=True)
        if not args.no_open:
            webbrowser.open(server.url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nStopping WriteLab web mode.")


if __name__ == "__main__":
    main()
