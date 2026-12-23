"""Keep Render free-tier service awake by polling /zones periodically.

Reads API_URL from the environment. Uses only the Python standard library
so no new dependencies are required. Run as a cron job or background task;
do not commit secrets — API_URL must come from the environment.
"""

import argparse
import os
import time
import urllib.request
import urllib.error

POLL_INTERVAL_SECONDS = 600  # 10 minutes


def poll_once() -> bool:
    api_url = os.getenv("API_URL", "http://127.0.0.1:8000").strip()
    if not api_url:
        print("[keep_alive] API_URL is not set.", flush=True)
        return False

    target = api_url.rstrip("/") + "/zones"
    try:
        req = urllib.request.Request(target, method="GET")
        # Render free instances can take 50 seconds or more to wake from sleep.
        with urllib.request.urlopen(req, timeout=120) as resp:
            resp.read(1)  # Consume a byte without logging API response data.
            print(
                f"[keep_alive] GET /zones -> HTTP {resp.status}",
                flush=True,
            )
            return 200 <= resp.status < 300
    except urllib.error.HTTPError as exc:
        print(f"[keep_alive] GET /zones -> HTTP {exc.code}", flush=True)
        return False
    except urllib.error.URLError as exc:
        print(f"[keep_alive] GET /zones failed ({type(exc.reason).__name__}).", flush=True)
        return False
    except Exception as exc:  # noqa: BLE001 - keep the loop alive
        print(f"[keep_alive] unexpected error ({type(exc).__name__}).", flush=True)
        return False


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--once",
        action="store_true",
        help="Poll once and exit (for scheduled runners such as GitHub Actions).",
    )
    args = parser.parse_args()
    if args.once:
        if not poll_once():
            raise SystemExit(1)
        return

    while True:
        poll_once()
        time.sleep(POLL_INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
