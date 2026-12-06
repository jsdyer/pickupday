"""Check mobile and desktop private address searches against the actual saved data."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import os
import threading
from playwright.sync_api import sync_playwright,expect

ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass


def test(browser,url):
    for width in (390,1280):
        context=browser.new_context(viewport={'width':width,'height':850})
        page=context.new_page()
        requests=[]
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda r:requests.append((r.url,r.post_data or '')))
        page.goto(url,wait_until='networkidle')
        expect(page.locator('h1')).to_have_text('Calgary cart pickup days')
        assert not any('city-' in u or 'city.json' in u for u,_ in requests)
        page.locator('#sample').click()
        expect(page.locator('#cart-results article')).to_have_count(3)
        assert not any('city-' in u or 'city.json' in u for u,_ in requests)
        page.locator('#address').fill('154 Pinehill Road Northeast')
        page.locator('#date').fill('2026-12-26')
        page.get_by_role('button',name='Find cart days').click()
        expect(page.locator('#results-heading')).to_have_text('154 PINEHILL RD NE')
        expect(page.locator('.blue .caption')).to_contain_text('City holiday change')
        expect(page.locator('.blue .next')).to_contain_text('28')
        assert len([u for u,_ in requests if '/data/city' in u])==1
        for text in ('pinehill','woodbine','154%20','2026-12-26'):
            assert not any(text in (u+data).lower() for u,data in requests)
        assert page.evaluate('localStorage.length+sessionStorage.length')==0
        page.locator('#address').fill('Unit 102, 215 17th Avenue North East')
        page.get_by_role('button',name='Find cart days').click()
        expect(page.locator('#results-heading')).to_have_text('#102 215 17 AV NE')
        page.locator('#address').fill('999999 NO SUCH PLACE NW')
        page.get_by_role('button',name='Find cart days').click()
        expect(page.locator('#feedback')).to_contain_text('No exact service address found')
        expect(page.locator('#result-panel')).not_to_be_visible()
        page.locator('#sample').click()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        pending_areas = []
        page.route('**/halifax/areas.json', lambda route: pending_areas.append(route))
        with page.expect_request('**/halifax/areas.json'):
            page.get_by_role('link',name='Halifax collection areas and holiday dates').click()
        expect(page.get_by_role('button',name='Friday holiday example')).to_be_disabled()
        expect(page.locator('#lat')).to_be_disabled()
        pending_areas[0].continue_()
        expect(page.locator('#locate')).to_be_enabled()
        assert page.locator('#lat').input_value() == ''
        page.evaluate("Object.defineProperty(navigator,'geolocation',{configurable:true,value:{getCurrentPosition:(_,fail)=>fail()}})")
        page.locator('#locate').click()
        expect(page.locator('#position-note')).to_contain_text('Location unavailable')
        page.evaluate("Object.defineProperty(navigator,'geolocation',{value:{getCurrentPosition:ok=>ok({coords:{latitude:44.6486,longitude:-63.575,accuracy:35}})}})")
        page.locator('#locate').click()
        expect(page.locator('#result')).to_contain_text('Monday')
        expect(page.locator('#position-note')).to_contain_text('35 m')
        page.get_by_role('button',name='Friday holiday example').click();expect(page.locator('#result')).to_contain_text('2026-12-26')
        page.get_by_role('button',name='Shared boundary example').click();expect(page.locator('#result')).to_contain_text('Boundary')
        page.get_by_role('button',name='Grand Parade example').click();page.locator('#from').fill('2027-03-01');page.get_by_role('button',name='Check collection area').click()
        expect(page.locator('#result')).to_contain_text('Only the regular weekday');assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert not errors,errors
        if 'PUBLIC_URL' not in os.environ:
            out=ROOT/'browser-checks';out.mkdir(exist_ok=True)
            page.screenshot(path=str(out/f'lookup-{width}.png'),full_page=True)
        context.close()


if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT/'dist'))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'))
            test(browser,os.environ.get('PUBLIC_URL',f'http://127.0.0.1:{server.server_port}/'))
            browser.close()
    finally:server.shutdown()
