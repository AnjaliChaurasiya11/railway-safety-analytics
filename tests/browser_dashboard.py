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
        expect(page.locator(".rail-hero img")).to_be_visible()
        assert page.locator(".rail-hero img").evaluate("(img) => img.complete && img.naturalWidth > 0"), "Train portrait did not load"
        assert page.locator(".rail-sidebar img").evaluate("(img) => img.complete && img.naturalWidth > 0"), "Track image did not load"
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
        expect(page.locator("#yoy-chart")).to_be_visible()
        assert page.locator("#trend").evaluate("(c) => c.getContext('2d').getImageData(0, 0, c.width, c.height).data.some(x => x !== 0)")
        assert page.locator("#yoy-chart").evaluate("(c) => c.getContext('2d').getImageData(0, 0, c.width, c.height).data.some(x => x !== 0)")
        page.wait_for_timeout(300)
        page.screenshot(path=a.screenshots/"overview.png",full_page=True,animations="disabled")
        for view,title in (("causes","Cause contribution analysis"),("quality","Data quality & reconciliation")):
            page.locator(f'.nav[data-page="{view}"]').click()
            expect(page.locator("#page-title")).to_have_text(title)
            expect(page.locator("#"+view)).to_be_visible()
            if view=="causes":
                expect(page.locator("#pareto")).to_be_visible()
                page.wait_for_function("""() => { const c = document.querySelector("#pareto"); return c && c.width > 0 && c.height > 0 && c.getContext("2d").getImageData(0, 0, c.width, c.height).data.some(x => x !== 0); }""", timeout=10000)
                assert page.locator("#heat-body button").count()==176
                assert page.locator("#driver-variance .variance-row").count()==8
                cell=page.locator('#heat-body button[data-year="2021"][data-cause="equipment"]')
                expect(cell).to_have_text("5")
                page.locator("#heat-mode").select_option("share")
                expect(cell).to_have_text("14.3%")
                cell.click()
                expect(page.locator("#total")).to_have_text("5")
                expect(page.locator("#cause")).to_have_value("equipment")
                page.locator("#reset").click()
                page.locator('.nav[data-page="causes"]').click()
                expect(page.locator("#heat-body button").first).to_be_visible()
                expect(page.locator("#heat-mode")).to_have_value("count")
            if view=="quality":
                assert page.locator("#benchmark-table tr").count()==7
                assert page.locator("#benchmark-table .review").count()==3
                assert page.locator("#benchmark-variance .variance-row").count()==7
            page.wait_for_timeout(150)
            page.screenshot(path=a.screenshots/(view+".png"),full_page=True,animations="disabled")
        page.set_viewport_size({"width":390,"height":844})
        page.locator('.nav[data-page="overview"]').click()
        expect(page.locator("#total")).to_have_text("3,186")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"),"Mobile horizontal overflow"
        page.locator('.nav[data-page="causes"]').click()
        expect(page.locator("#heat-body button").first).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"),"Mobile cause analysis horizontal overflow"
        assert not errors,errors
        browser.close()
    print("PASS: historical KPIs, date/cause filter, CSV export, all charts, heatmap count/share and drill-through, benchmark exceptions, mobile width and three browser screenshots.")
if __name__=="__main__": main()
