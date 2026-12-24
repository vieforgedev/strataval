#!/usr/bin/env python3
"""Live 3-Viewport Headless Playwright Proof for StrataVal (1440x900, 900x1024, 390x844)."""

from __future__ import annotations

import json
import sys
import threading
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from server import create_server  # noqa: E402

VIEWPORTS: tuple[tuple[str, int, int], ...] = (
    ("desktop", 1440, 900),
    ("tablet", 900, 1024),
    ("mobile", 390, 844),
)


def main() -> int:
    from playwright.sync_api import sync_playwright

    srv, _app = create_server(host="127.0.0.1", port=0)
    port = srv.server_address[1]
    base_url = f"http://127.0.0.1:{port}"
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    results: list[dict[str, Any]] = []
    failed = False
    try:
        with sync_playwright() as p:
            try:
                browser = p.chromium.launch(headless=True, channel="chrome")
            except Exception:  # noqa: BLE001
                browser = p.chromium.launch(headless=True)
            for label, w, h in VIEWPORTS:
                c_errs: list[str] = []
                p_errs: list[str] = []
                h_errs: list[str] = []
                page = browser.new_page(viewport={"width": w, "height": h})
                page.on("console", lambda m, e=c_errs: e.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda err, e=p_errs: e.append(str(err)))
                page.on("response", lambda r, e=h_errs: e.append(f"{r.status} {r.url}") if r.status >= 400 else None)

                page.goto(base_url, wait_until="networkidle", timeout=15000)
                page.wait_for_selector("#tacticalMapFrame svg", timeout=10000)
                page.wait_for_timeout(350)

                interactive_ok = True
                if label == "desktop":
                    page.click('button.mode-btn[data-mode="self_c9"]')
                    page.wait_for_timeout(450)
                    page.click('button.intel-tab[data-tab="operator"]')
                    page.wait_for_timeout(250)
                    page.click('button.mode-btn[data-mode="self_c9_gc"]')
                    page.wait_for_timeout(450)
                    page.click('button.intel-tab[data-tab="utility"]')
                    page.wait_for_timeout(250)
                    has_svg = page.locator("#tacticalMapFrame svg").count() == 1
                    has_headline = len((page.locator("#primaryHeadlineBar").text_content() or "").strip()) > 10
                    interactive_ok = has_svg and has_headline

                overflow_px = int(page.evaluate("Math.max(0, document.documentElement.scrollWidth - window.innerWidth)"))
                page.close()
                ok = overflow_px == 0 and not c_errs and not p_errs and not h_errs and interactive_ok
                if not ok:
                    failed = True
                results.append(
                    {
                        "viewport": label,
                        "size": f"{w}x{h}",
                        "overflow_px": overflow_px,
                        "console_errors": c_errs,
                        "page_errors": p_errs,
                        "http_errors": h_errs,
                        "interactive_ok": interactive_ok if label == "desktop" else None,
                        "passed": ok,
                    }
                )
            browser.close()
    finally:
        srv.shutdown()
        srv.server_close()

    print(json.dumps({"passed": not failed, "viewports": results}, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
