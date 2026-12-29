"""Exercise the packaged Pages project without a web server."""

import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

docs = Path(__file__).resolve().parents[1] / "docs"
labels = json.loads((docs / "data/index.json").read_text())["labels"]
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
        page.on("pageerror", lambda e, errors=errors: errors.append(str(e)))
        page.on(
            "response",
            lambda r, errors=errors: (
                errors.append(str(r.status) + " " + r.url) if r.status >= 400 else None
            ),
        )
        if "SITE_URL" not in os.environ:
            page.route("**/*", serve)
        page.goto(url)
        ready()

        def shot(key, page=page, width=width):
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
        page.click("[data-panel=label]")
        assert page.is_hidden("[data-panel=timing]")
        assert page.is_hidden("#timing")
        page.goto(url + "#scene=curve&a=slug&b=local&panel=timing&map=tokyo&frame=9")
        page.wait_for_function("document.querySelector('#frame').value === '9'")
        ready()
        assert "Radeon 780M" in page.inner_text("#label")
        assert page.is_hidden("#device")
        for frame in [9, 10]:
            if frame == 10:
                page.click("#next")
            assert f"Frame {frame + 1}" in page.inner_text("#label")
            expected = []
            for key in ("slug", "local"):
                row = labels["curve"][key]
                expected.extend([row["frames"][frame], row["median"]])
            actual = page.locator("#label .bar b").all_text_contents()
            assert len(actual) == 4 and all(
                value.endswith(" µs") and abs(float(value.split()[0]) - us) <= 0.0051
                for value, us in zip(actual, expected)
            ), (actual, expected)
        assert "panel=label" in page.url and "map=" not in page.url
        shot("label")
        page.select_option("#b", "ref")
        ready()
        assert page.inner_text("#label").count("Unavailable") == 2
        page.goto(url + "#scene=map-tokyo&a=slug&b=local&map=pan&panel=timing")
        page.wait_for_selector("#timing")
        ready()
        page.select_option("#device", "HBNLX9Hi")
        assert "30.99 ms" in page.inner_text("#chart")
        assert "Tokyo" in page.inner_text("#scope")
        assert page.is_hidden("#viewport")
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
            if key.startswith("map-"):
                assert page.is_hidden("[data-panel=label]")
                assert page.is_visible("#timing")
                assert page.inner_text("#title") in page.inner_text("#scope")
            else:
                assert page.is_hidden("[data-panel=timing]")
                page.click("[data-panel=label]")
                assert page.locator("#label .bar b").count() == 4
                assert "µs" in page.inner_text("#label")
            if key == "emoji":
                page.select_option("#b", "bitmap")
                ready()
                page.check("#halo")
                page.locator("#width").press("ArrowRight")
                assert page.inner_text("#radius") == "6 px"
                assert "browser silhouette halo is excluded" in page.inner_text(
                    "#label"
                )
                shot("color")
            if key == "map-pan":
                page.select_option("#device", "linux")
                page.select_option("#map", "4x")
                assert "1440 × 3200" in page.inner_text("#chart")
                shot("map")
            if key == "map-stock":
                assert page.input_value("#device") == "linux"
                assert page.locator("#device option").count() == 1
        print(url, width, "passed", flush=True)
        page.close()
    browser.close()
