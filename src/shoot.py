"""Quick screenshots of dashboard pages for review."""
import asyncio, sys
from playwright.async_api import async_playwright
from config import DOCS, REPORTS
IDS = ["overview", "complaints", "compensation", "network", "revenue", "churn", "capacity", "energy", "fraud", "plan"]
async def main(ids, w=1440, h=900):
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        pg = await b.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        for i in ids:
            await pg.goto(f"file://{DOCS}/index.html#{i}"); await pg.wait_for_timeout(700)
            await pg.evaluate("location.reload()"); await pg.wait_for_timeout(900)
            await pg.screenshot(path=str(REPORTS / "shots" / f"{i}_{w}.png"), full_page=True)
        print("errors:", errs[:5], "scrollW", await pg.evaluate("document.documentElement.scrollWidth"))
        await b.close()
ids = sys.argv[1].split(",") if len(sys.argv) > 1 else IDS
w = int(sys.argv[2]) if len(sys.argv) > 2 else 1440
asyncio.run(main(ids, w))
