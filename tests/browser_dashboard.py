"""Real browser acceptance checks and reproducible historical dashboard screenshots."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--html",type=Path,required=True)
    p.add_argument("--screenshots",type=Path,required=True)
    a=p.parse_args()
    a.screenshots.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True)
        page=browser.new_page(viewport={"width":1440,"height":1000},device_scale_factor=1,accept_downloads=True)
        errors=[]
        page.on("pageerror", lambda e:errors.append(str(e)))
        page.goto(a.html.resolve().as_uri(),wait_until="load")
        expect(page.locator("#total")).to_have_text("3,186")
        expect(page.locator("#latest")).to_have_text("35")
        expect(page.locator("#yoy")).to_have_text("+59.1%")
        page.locator("#from").select_option("2021")
        expect(page.locator("#total")).to_have_text("35")
        page.locator("#cause").select_option("equipment")
        expect(page.locator("#total")).to_have_text("5")
        with page.expect_download() as info:
            page.locator("#download").click()
        download=info.value
        assert download.suggested_filename=="rail_safety_historical_filtered.csv",download.suggested_filename
        page.locator("#reset").click()
        expect(page.locator("#total")).to_have_text("3,186")
        page.wait_for_timeout(300)
        page.screenshot(path=a.screenshots/"overview.png",full_page=True,animations="disabled")
        for view,title in (("causes","Cause contribution analysis"),("quality","Data quality & reconciliation")):
            page.locator(f'.nav[data-page="{view}"]').click()
            expect(page.locator("#page-title")).to_have_text(title)
            expect(page.locator("#"+view)).to_be_visible()
            if view=="quality":
                assert page.locator("#benchmark-table tr").count()==7
                assert page.locator("#benchmark-table .review").count()==3
            page.wait_for_timeout(150)
            page.screenshot(path=a.screenshots/(view+".png"),full_page=True,animations="disabled")
        page.set_viewport_size({"width":390,"height":844})
        page.locator('.nav[data-page="overview"]').click()
        expect(page.locator("#total")).to_have_text("3,186")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"),"Mobile horizontal overflow"
        assert not errors,errors
        browser.close()
    print("PASS: historical KPIs, date/cause filter, CSV export, all pages, benchmark exceptions, mobile width and three browser screenshots.")
if __name__=="__main__": main()
