"""Taps claims like a person would, and looks at what the player really does."""

import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PORT = 4103
URL = f"http://127.0.0.1:{PORT}/"
TRUE = json.loads((ROOT / "data/sealed/audio_truth.json").read_text()) | json.loads((ROOT / "data/sealed/page.json").read_text())
STORY = json.loads((ROOT / "web/data/story.json").read_text())
BANK = json.loads((ROOT / "web/data/bank.json").read_text())


@pytest.fixture(scope="module")
def page():
    from playwright.sync_api import sync_playwright

    server = subprocess.Popen([sys.executable, "-m", "sabab.server"], env={**os.environ, "SABAB_PORT": str(PORT), "PYTHONPATH": str(ROOT / "src")}, stdout=subprocess.DEVNULL)
    try:
        for _ in range(100):
            try:
                urllib.request.urlopen(URL + "api/health", timeout=1)
                break
            except OSError:
                time.sleep(0.2)
        with sync_playwright() as p:
            b = p.chromium.launch(channel="chrome", args=["--mute-audio", "--autoplay-policy=no-user-gesture-required"])
            g = b.new_page(viewport=dict(width=390, height=844))
            g.errors = []
            g.on("pageerror", lambda e: g.errors.append(str(e)))
            yield g
            b.close()
    finally:
        server.kill()
        server.wait()


def heard_from(page, selector, claim):
    """Tap, wait for sound, and say where in the recording it started."""
    page.evaluate("window.__from = null; window.__player.addEventListener('playing', () => { window.__from = window.__player.currentTime }, { once: true })")
    page.locator(selector).click()
    page.wait_for_function("window.__from !== null", timeout=15000)
    at = page.evaluate("window.__from")
    page.wait_for_function(f"window.__player.currentTime > {at} + 0.3", timeout=15000)  # it really moves on
    assert claim["call"] in page.evaluate("window.__player.currentSrc")
    return at


def true_start(claim):
    return min((t["t0"] for t in TRUE[claim["call"]]["turns"]), key=lambda t: abs(t - claim["at"]))


def test_tapping_a_claim_plays_its_exact_second(page):
    page.goto(URL + "#5")
    for v in STORY["voices"]:
        at = heard_from(page, f'[data-play="{v["call"]}"]', v)
        assert abs(at - v["at"]) < 0.15, "the player starts where the claim points"
        assert abs(at - true_start(v)) < 1, "and that is where she really says it"
    assert not page.errors


def test_every_week_with_sound_opens_at_its_second(page):
    page.goto(URL + "bank.html")
    weeks = [w for w in BANK["weeks"] if w.get("voice")]
    assert weeks
    for w in weeks:
        page.locator(f'[data-w="{w["week"]}"]').click()
        at = heard_from(page, f'[data-play="{w["voice"]["call"]}"]', w["voice"])
        assert abs(at - w["voice"]["at"]) < 0.15 and abs(at - true_start(w["voice"])) < 1
    assert not page.errors


def test_the_whole_story_on_a_phone_and_her_no_keeps_it_open(page):
    page.goto(URL)
    page.click("[data-next]"), page.click("[data-next]"), page.click('[data-blame="hours"]')
    assert "wasn't" in page.locator("h2").inner_text()
    page.click("[data-next]"), page.click("[data-next]"), page.click("[data-next]"), page.click("[data-yes]")
    page.wait_for_selector("#phone .go")
    page.click("#phone .go")
    page.click('.answers button[data-m="yes"]')
    page.fill(".type input", "yes but the money still isn't there")
    page.click(".type button")
    page.wait_for_selector('[data-screen="8"]', timeout=25000)
    assert "said no" in page.locator("h1").inner_text()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not page.errors


def test_a_worker_can_be_killed_from_the_page(page):
    page.goto(URL + "bank.html")
    page.click("#start")
    page.wait_for_function("document.querySelectorAll('#pids span').length === 3", timeout=20000)
    page.wait_for_function("parseInt(document.querySelector('#n').textContent.replace(',', '')) > 0", timeout=60000)
    page.click("#kill")
    page.wait_for_function("document.querySelector('#k').textContent === '1'", timeout=10000)
    page.wait_for_function("document.querySelector('#w').textContent === '16 of 16'", timeout=240000)
    assert page.inner_text("#n") == "6,248" and page.inner_text("#d") == "0"
