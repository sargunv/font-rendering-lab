"""Exercise the packaged Pages project without a web server."""

import os
from pathlib import Path

from playwright.sync_api import sync_playwright

docs = Path(__file__).resolve().parents[1] / "docs"
url = os.environ.get("SITE_URL", "https://example.test/font-rendering-lab/")


def serve(route):
    rel = route.request.url.split("#")[0].removeprefix(url) or "index.html"
    f = docs / rel
    if not f.is_file() or docs not in f.resolve().parents:
        raise ValueError(rel)
    route.fulfill(path=f)


def ready():
    page.wait_for_selector("#status", state="hidden")
    assert not page.is_visible("#error")
    assert not errors, errors
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.locator("#screen").evaluate("c=>c.width>300 && c.height>150")


with sync_playwright() as pw:
    args = (
        {"executable_path": os.environ["CHROMIUM"]} if "CHROMIUM" in os.environ else {}
    )
    browser = pw.chromium.launch(**args)
    for width in [1366, 390]:
        page = browser.new_page(
            viewport={"width": width, "height": 945},
            permissions=["clipboard-write", "clipboard-read"],
        )
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "response",
            lambda r: (
                errors.append(str(r.status) + " " + r.url) if r.status >= 400 else None
            ),
        )
        if "SITE_URL" not in os.environ:
            page.route("**/*", serve)
        page.goto(url)
        ready()

        def shot(key):
            if "SCREENSHOTS" in os.environ:
                page.screenshot(
                    path=os.environ["SCREENSHOTS"] + "/" + key + str(width) + ".png",
                    full_page=True,
                )

        shot("home")
        page.click("#play")
        page.wait_for_function('document.querySelector("#frame").value!=="9"')
        page.click("#play")
        page.click("[data-view=diff]")
        page.click("[data-view=wipe]")
        page.locator("#split").press("ArrowRight")
        page.click("#swap")
        page.select_option("#a", "slug")
        page.click("#plus")
        page.click("#share")
        copied = page.evaluate("navigator.clipboard.readText()")
        assert "a=slug" in copied and "view=wipe" in copied and "zoom=" in copied, (
            copied
        )
        page.goto(copied)
        page.reload()
        ready()
        assert page.input_value("#a") == "slug" and page.input_value("#split") == "51"
        page.click("#reset")
        page.click("[data-view=pair]")
        page.click("[data-panel=timing]")
        page.select_option("#device", "HBNLX9Hi")
        page.select_option("#map", "tokyo")
        assert "30.99 ms" in page.inner_text("#chart")
        shot("timing")
        page.click("#about")
        page.keyboard.press("Escape")
        for key in [
            "emoji",
            "shield",
            "paint",
            "map-pan",
            "map-tokyo",
            "map-turn",
            "map-stock",
            "pitch",
            "zoom",
            "rotate",
            "cjk",
            "tiny",
            "large",
            "blur",
            "wide",
            "pan",
            "halo",
            "curve",
        ]:
            if width > 810:
                page.click('[data-scene="' + key + '"]')
            else:
                page.select_option("#chooser", key)
            page.wait_for_function(
                "key=>location.hash.includes('scene='+key) && document.querySelector('#chooser').value===key",
                arg=key,
            )
            ready()
            if key == "emoji":
                page.select_option("#b", "bitmap")
                ready()
                page.check("#halo")
                page.locator("#width").press("ArrowRight")
                assert page.inner_text("#radius") == "6 px"
                shot("color")
            if key == "map-pan":
                shot("map")
        print(url, width, "passed", flush=True)
        page.close()
    browser.close()
