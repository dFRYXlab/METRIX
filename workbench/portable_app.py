"""METRIX portable Windows launcher (offline local Workbench).

Started automatically by METRIX.exe inside the extracted portable folder.  It:

* resolves the bundled scientific data, frozen results and writable cache
  relative to the extracted folder (never a development-machine G: path);
* prewarms the validated frozen-v1 engine and starts the local FastAPI/uvicorn
  Workbench bound to 127.0.0.1 on a free localhost port;
* opens the user's default browser automatically once /api/health is ready;
* stops cleanly when the METRIX.exe console window is closed (Windows Job Object).

No network access, account, API key or separate Python/Node installation is used.
"""
from __future__ import annotations

import argparse
import os
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

WORKBENCH_DIR = Path(__file__).resolve().parent
APP_DIR = WORKBENCH_DIR.parent
PORTABLE_ROOT = APP_DIR.parent
for _p in (str(APP_DIR), str(WORKBENCH_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def _free_port(host: str) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((host, 0))
        return int(s.getsockname()[1])


def _open_browser_when_ready(url: str, host: str, port: int, timeout_s: float = 180.0) -> None:
    health = f"http://{host}:{port}/api/health"
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(health, timeout=2.0) as resp:
                if resp.status == 200:
                    try:
                        webbrowser.open(url, new=1)
                    except Exception as exc:  # pragma: no cover - best effort browser launch
                        print(f"[METRIX] Could not open browser automatically: {exc}")
                        print(f"[METRIX] Please open {url} manually.")
                    return
        except (urllib.error.URLError, OSError, TimeoutError):
            pass
        time.sleep(0.4)
    print(f"[METRIX] Server did not become ready in {timeout_s:.0f}s; open {url} manually if it is running.")


def _fail(message: str) -> int:
    print("\n[METRIX] STARTUP ERROR")
    print(f"[METRIX] {message}")
    try:
        log_dir = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "METRIX"
        log_dir.mkdir(parents=True, exist_ok=True)
        (log_dir / "last-startup-error.txt").write_text(message + "\n", encoding="utf-8")
    except Exception:
        pass
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="METRIX portable offline Workbench launcher")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=0, help="Localhost port (0 = choose a free port automatically)")
    parser.add_argument("--no-browser", action="store_true", help="Do not open the default browser automatically")
    parser.add_argument("--no-cache", action="store_true", help="Do not read/write the fold-model cache")
    parser.add_argument("--refit", action="store_true", help="Force refit of the three frozen fold models")
    args = parser.parse_args(argv)

    if args.host not in ("127.0.0.1", "localhost"):
        return _fail("For offline safety the portable application binds only to localhost (127.0.0.1).")

    data_dir = Path(os.environ.get("METRIX_DATA_DIR") or (PORTABLE_ROOT / "data" / "processed")).expanduser().resolve()
    results_dir = Path(os.environ.get("METRIX_RESULTS_DIR") or (APP_DIR / "results")).expanduser().resolve()
    cache_base = Path(os.environ.get("METRIX_CACHE_DIR") or (Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "METRIX" / "cache"))
    cache_dir = cache_base.expanduser().resolve()
    os.environ["METRIX_DATA_DIR"] = str(data_dir)
    os.environ["METRIX_RESULTS_DIR"] = str(results_dir)
    os.environ["METRIX_CACHE_DIR"] = str(cache_dir)

    if not (data_dir / "index.json").is_file():
        return _fail("Bundled processed starter data not found.\nExpected: " + str(data_dir / "index.json") + "\nRe-extract the complete portable ZIP (do not run from inside the ZIP).")
    if not (results_dir / "v1_outer" / "rows.csv").is_file():
        return _fail("Bundled frozen v1 results not found.\nExpected: " + str(results_dir / "v1_outer" / "rows.csv") + "\nRe-extract the complete portable ZIP.")

    host = args.host
    port = args.port or _free_port(host)
    print("=" * 68)
    print(" METRIX - Cost-Aware Sequential SEM Metrology (offline Workbench)")
    print("=" * 68)
    print(f" Portable root : {PORTABLE_ROOT}")
    print(f" Data dir      : {data_dir}")
    print(f" Results dir   : {results_dir}")
    print(f" Cache dir     : {cache_dir}")
    print(" Starting the validated frozen-v1 engine. First launch may take about a minute;")
    print(" later launches are faster. Keep this window open while using METRIX; close it to stop.")
    print("-" * 68)

    try:
        from workbench import serve
        from workbench.engine_adapter import resolve_paths
        import uvicorn
    except Exception as exc:
        return _fail(f"Could not import the bundled Workbench runtime: {type(exc).__name__}: {exc}")

    paths = resolve_paths(data_dir, results_dir)
    try:
        t0 = time.time()
        app = serve.create_app(paths, use_cache=not args.no_cache, force_refit=args.refit, warmup=True)
    except Exception as exc:
        return _fail(f"Workbench failed to initialise: {type(exc).__name__}: {exc}")

    st = app.state
    if st.engine is None or st.engine_error:
        return _fail(f"Scientific engine not ready: {st.engine_error}")
    eng = st.engine
    ver = eng.verification
    if ver.get("mismatches"):
        return _fail(f"Engine verification failed against frozen results: {len(ver['mismatches'])} mismatches.")
    print(f"[METRIX] Engine ready in {time.time() - t0:.1f}s; frozen rows matched {ver.get('matched')}/{ver.get('checked')}; cache hit={eng.cache_status.get('loaded')}")

    url = f"http://{host}:{port}/"
    print(f"[METRIX] Open in browser: {url}")
    print("[METRIX] Evaluation mode is retrospective and opt-in; replay uses recorded views only.")
    if not args.no_browser:
        threading.Thread(target=_open_browser_when_ready, args=(url, host, port), daemon=True).start()
    try:
        uvicorn.run(app, host=host, port=port, log_level="warning")
    except KeyboardInterrupt:
        pass
    except Exception as exc:
        return _fail(f"Local server error: {type(exc).__name__}: {exc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
