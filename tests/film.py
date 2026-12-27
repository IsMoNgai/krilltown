"""Films the demo for the top of the README: the office at work, then the park, then the ice.

Run:                    python tests/film.py              (writes demo.gif, about half a minute)
Needs:                  pip install playwright pillow     (an installed Chrome will do as its browser)
"""
import io
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent))
from preview import ROOT, browser_in  # noqa: E402

WIDE, EACH = 640, 200                               # width of the film, and milliseconds for each picture
SCENES = (("office", 26), ("home", 30), ("ice", 20))


def main():
    shots = []
    with sync_playwright() as play:
        browser = browser_in(play)
        page = browser.new_context(viewport={"width": 1100, "height": 1180}, locale="en-US", color_scheme="light").new_page()
        page.route("https://cdn.jsdelivr.net/npm/**", lambda route: route.fulfill(     # the same font, also when jsDelivr is busy
            response=route.fetch(url=route.request.url.replace("cdn.jsdelivr.net/npm", "unpkg.com"))))
        page.goto((ROOT / "index.html").as_uri() + "?demo")
        page.locator("#office .who").first.wait_for()
        page.evaluate("document.fonts.ready.then(()=>0)")
        page.wait_for_timeout(1500)
        top = page.locator("#floors").bounding_box()["y"] - 10
        page.evaluate("y=>scrollTo(0,y)", top)
        for floor, count in SCENES:
            page.locator(f"#floors [data-floor={floor}]").click()
            if floor == "home":                     # they need a moment to get up and walk to the park
                page.wait_for_timeout(9000)
            for _ in range(count):
                shots.append(Image.open(io.BytesIO(page.screenshot())).convert("RGB"))
                page.wait_for_timeout(120)
        browser.close()
    shots = [shot.resize((WIDE, shot.height * WIDE // shot.width), Image.BOX) for shot in shots]
    sheet = Image.new("RGB", (WIDE, shots[0].height * 3))       # one palette for the whole film, so colours never flicker
    for place, shot in enumerate((shots[0], shots[SCENES[0][1] + 5], shots[-1])):
        sheet.paste(shot, (0, place * shot.height))
    # Half of the colours are for the wide sea and floors, half for small bright things such as the characters.
    colours = [sheet.quantize(128, method).getpalette()[:384] for method in (Image.Quantize.MEDIANCUT, Image.Quantize.MAXCOVERAGE)]
    palette = Image.new("P", (1, 1))
    palette.putpalette(colours[0] + colours[1])
    film = [shot.quantize(palette=palette, dither=Image.Dither.NONE) for shot in shots]
    film[0].save(ROOT / "demo.gif", save_all=True, append_images=film[1:], duration=EACH, loop=0, optimize=True)
    print(f"demo.gif: {len(film)} pictures, {(ROOT / 'demo.gif').stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
