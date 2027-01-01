"""Capture each dashboard page: a 4:5 LinkedIn PNG (reports/linkedin_pngs, 2160x2700, whole page fitted) and a desktop PNG (reports/dashboard_png)."""
import asyncio
from PIL import Image
from playwright.async_api import async_playwright
from config import DOCS, REPORTS
IDS = ["overview", "complaints", "compensation", "network", "revenue", "churn", "capacity", "energy", "fraud", "plan"]
FIX = ".side{height:auto!important;position:static!important;align-self:start}"
TW, TH = 2160, 2700


async def main():
    oli, odk = REPORTS / "linkedin_pngs", REPORTS / "dashboard_png"; oli.mkdir(exist_ok=True); odk.mkdir(exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome"); errs = []
        for n, i in enumerate(IDS, 1):
            d = await b.new_page(viewport={"width": 1600, "height": 1000}, device_scale_factor=2); d.on("pageerror", lambda e: errs.append(str(e)))
            await d.goto(f"file://{DOCS}/index.html#{i}"); await d.add_style_tag(content=FIX); await d.wait_for_timeout(900)
            await d.screenshot(path=str(odk / f"{n:02d}_{i}.png"), full_page=True); await d.close()
            best = None
            for w in range(920, 1301, 20):
                q = await b.new_page(viewport={"width": w, "height": 900}); await q.goto(f"file://{DOCS}/index.html#{i}"); await q.add_style_tag(content=FIX); await q.wait_for_timeout(350)
                ht = await q.evaluate("document.documentElement.scrollHeight"); await q.close()
                sc = abs(ht / w - TH / TW)
                if best is None or sc < best[0]: best = (sc, w, ht)
            _, w, ht = best
            q = await b.new_page(viewport={"width": w, "height": ht}, device_scale_factor=min(TW / w, TH / ht) * 1.02)
            await q.goto(f"file://{DOCS}/index.html#{i}"); await q.add_style_tag(content=FIX); await q.wait_for_timeout(900)
            tmp = oli / f"_{i}.png"; await q.screenshot(path=str(tmp), full_page=True); await q.close()
            im = Image.open(tmp).convert("RGB"); im.thumbnail((TW, TH), Image.LANCZOS)
            cv = Image.new("RGB", (TW, TH), (238, 245, 244)); cv.paste(im, ((TW - im.width) // 2, (TH - im.height) // 2)); cv.save(oli / f"{n:02d}_{i}.png"); tmp.unlink()
        print("errors", errs)
        await b.close()
asyncio.run(main())
