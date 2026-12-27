"""Look at every screen at 390 and 1440 pixels.  python -m evals.shots <folder> [story bank proof]"""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "http://localhost:4100/"


def main():
    out, what = Path(sys.argv[1]), sys.argv[2:] or ["story", "bank", "proof"]
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])
        for w, h in ((390, 844), (1440, 900)):
            page = b.new_page(viewport=dict(width=w, height=h), device_scale_factor=1)
            errors = []
            page.on("console", lambda m, e=errors: e.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda x, e=errors: e.append(str(x)))
            if "story" in what:
                page.goto(URL)
                for i in range(8):
                    page.wait_for_selector(f'[data-screen="{i}"]')
                    page.wait_for_timeout(1100)
                    page.screenshot(path=str(out / f"{w}-story{i}.png"), full_page=True)
                    over = page.evaluate("document.documentElement.scrollWidth - innerWidth")
                    tall = page.evaluate("document.documentElement.scrollHeight")
                    print(w, i, "wide by", over, "height", tall)
                    if i == 2:
                        page.click("[data-blame]")
                    elif i == 5:
                        page.click("[data-yes]")
                    elif i == 6:
                        page.click("#phone .go")
                        page.wait_for_timeout(900)
                        page.click('.answers button[data-m="yes"]')
                        page.wait_for_timeout(1200)
                        page.screenshot(path=str(out / f"{w}-story7b.png"), full_page=True)
                        page.click('.answers button[data-m="yes"]')
                        page.wait_for_selector('[data-screen="8"]', timeout=20000)
                    elif i < 8:
                        page.click("[data-next]")
            for name in ("bank", "proof"):
                if name in what:
                    page.goto(URL + name + ".html")
                    page.wait_for_timeout(1300)
                    page.screenshot(path=str(out / f"{w}-{name}.png"), full_page=True)
                    print(w, name, "wide by", page.evaluate("document.documentElement.scrollWidth - innerWidth"))
            print(w, "errors", errors)
        b.close()


if __name__ == "__main__":
    main()
