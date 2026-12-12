"""Optional Chromium DOM integration test, only bundled local bytes; no URL navigation.
Requires already-installed playwright and Chromium. Does not change browser policies.
Run after node build-offline.mjs; evidence output directory passed as argv[1].
"""
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
import sys, json, re
root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]) if len(sys.argv)>1 else root/'browser-evidence'
out.mkdir(parents=True,exist_ok=True)
html=(root/'offline.html').read_text()
results=[]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True)
    page=browser.new_page(viewport={'width':1440,'height':900},color_scheme='dark',reduced_motion='reduce')
    page.set_default_timeout(2500)
    requests=[]; errors=[]; console_errors=[]
    page.on('request',lambda req: requests.append(req.url))
    page.on('pageerror',lambda err: errors.append(str(err)))
    page.on('console',lambda msg: console_errors.append(msg.text) if msg.type=='error' else None)
    def key(k):return page.locator('[data-focus-key="'+k+'"]')
    def click(k):key(k).click()
    def select(k,v):key(k).select_option(v)
    def nav(d):click('nav-'+d)
    def exact(s):return page.get_by_text(s,exact=True)
    def visible(s):expect(exact(s).first).to_be_visible()
    def allids():return page.locator('button[data-item-id]').evaluate_all('(nodes)=>nodes.map(n=>n.dataset.itemId)')
    def shot(name):page.screenshot(path=str(out/(name+'.png')))
    def run(name,fn):
        try:
            fn();results.append({'name':name,'status':'PASS_OBSERVED'});print('PASS',name,flush=True)
        except Exception as e:
            results.append({'name':name,'status':'FAIL_OBSERVED','error':str(e)});print('FAIL',name,str(e),flush=True);shot('failure-'+name)
    def fresh():
        page.set_content(html,wait_until='load');expect(page.locator('h1')).to_have_count(1)
    def j1():
        fresh();nav('Library');key('catalog-filter').fill('Stage');assert allids()==['S02','S05'];click('item-S02');visible('Drive absent, not deleted. Cached source context is independent of original playback.');expect(key('original-unavailable')).to_be_disabled();click('inspect');visible('Inspect source context');visible('Whole-source requested positions');assert page.locator('.sample-tile').count()==6;shot('J1-offline-source')
    def j2():
        fresh();assert allids()==['H01','H02','H03','H04','H05','H06'];expect(key('query')).to_have_value('fouette dönüşleri');visible('Effective: fouetté turns · Scope: 6 invented sources · G1');click('submit-query');visible('Loading G2');expect(key('save')).to_be_disabled();click('mock-stale');visible('Earlier or non-pending mock response ignored; current context retained.');visible('Loading G2');click('mock-complete');visible('Effective: fouetté turns · Scope: 6 invented sources · G2');assert allids()==['H01','H02','H03','H04','H05','H06'];shot('J2-discovery')
    def j3():
        fresh();click('item-H03');select('grouping','grouped');assert allids()==['H01','H03','H05','H02','H04','H06'];expect(key('item-H03')).to_have_attribute('aria-pressed','true');visible('Studio rehearsal A · 3 hits · raw ranks 1, 3, 5');shot('J3-groups');select('grouping','flat');assert allids()==['H01','H02','H03','H04','H05','H06'];expect(key('item-H03')).to_have_attribute('aria-pressed','true');select('display','list');assert allids()==['H01','H02','H03','H04','H05','H06'];shot('J3-list')
    def j4():
        fresh();click('inspect');expect(key('sample-H01-L3')).to_have_attribute('aria-pressed','true');click('next-local');expect(key('sample-H01-L4')).to_have_attribute('aria-pressed','true');visible('02:23.702');shot('J4-research');click('item-H03');visible('Candidate context unavailable');visible('Source overview only — not a candidate preview.');assert page.locator('[data-focus-key^="sample-H01-L"]').count()==0;expect(key('save')).to_be_disabled();expect(key('original-unavailable')).to_be_disabled();shot('J4-denied-window')
    def j5():
        fresh();click('save');visible('Saved in mock session');nav('Collections');visible('1 mock retained reference · no real persistence');visible('Stream 0 · PTS 12933180 · timebase 1/90000 · origin 0');shot('J5-collection');click('return-discovery');expect(key('item-H01')).to_have_attribute('aria-pressed','true');visible('Saved in mock session');expect(key('query')).to_have_value('fouette dönüşleri');nav('Collections');visible('1 mock retained reference · no real persistence')
    def j6():
        fresh();nav('Index & System');visible('50 shown');visible('Total unknown · page only');assert page.locator('tbody tr').count()==6;expect(page.locator('tbody tr').filter(has_text='S05 · Earlier stage revision')).to_contain_text('stale');expect(page.locator('tbody tr').filter(has_text='S06 · Archive transfer')).to_contain_text('missing');shot('J6-index');nav('Discover');click('submit-query');click('mock-error');visible('Search did not complete');expect(key('save')).to_be_disabled();click('submit-query');click('mock-empty');visible('No results in this mock response');assert allids()==[];shot('J6-empty')
    def j7():
        fresh();key('item-H01').focus();page.keyboard.press('ArrowRight');expect(key('item-H02')).to_be_focused();expect(key('item-H02')).to_have_attribute('aria-pressed','true');page.keyboard.press('ArrowLeft');expect(key('item-H01')).to_be_focused();click('inspect');key('sample-H01-L3').focus();page.keyboard.press('ArrowRight');expect(key('sample-H01-L4')).to_be_focused();expect(key('sample-H01-L4')).to_have_attribute('aria-pressed','true');expect(key('item-H01')).to_have_attribute('aria-pressed','true');click('enter-focus');expect(key('exit-focus')).to_be_focused();page.keyboard.press('Escape');expect(key('enter-focus')).to_be_focused();click('hide-inspector');expect(key('show-inspector')).to_be_focused();click('show-inspector');expect(key('hide-inspector')).to_be_focused();nav('Settings');select('reduced-motion','true');assert page.locator('html').get_attribute('data-reduced-motion')=='true';select('theme','light');nav('Library');select('layout','Gallery');shot('J7-light-library');select('theme','dark') if key('theme').count() else None
    def j8():
        fresh();select('search-mode','ai-assisted-mock');visible('Selected search route unavailable');expect(key('submit-query')).to_be_disabled();expect(key('save')).to_be_disabled();click('local-toggle');select('search-mode','local-semantic-mock');expect(key('submit-query')).to_be_disabled();visible('Local semantic unavailable');shot('J8-no-fallback');click('open-catalog');expect(key('catalog-filter')).to_be_visible();key('catalog-filter').fill('Stage');assert allids()==['S02','S05'];nav('Discover');expect(key('query')).to_have_value('fouette dönüşleri');expect(key('submit-query')).to_be_disabled();click('local-toggle');expect(key('submit-query')).to_be_enabled();click('submit-query');click('mock-complete');assert allids()==['H01','H02','H03','H04','H05','H06']
    def layout_audit():
        for w,h in [(1280,800),(1440,900),(1920,1080),(980,760),(760,800)]:
            page.set_viewport_size({'width':w,'height':h});fresh();assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'),(w,h,'discover document overflow');nav('Library');assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'),(w,h,'library document overflow');nav('Discover');select('layout','Research');assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'),(w,h,'research document overflow');shot(f'layout-{w}x{h}')
        page.set_viewport_size({'width':1440,'height':900});fresh();select('layout','Research');nav('Library');expect(key('catalog-filter')).to_be_visible();key('catalog-filter').fill('Stage');assert allids()==['S02','S05']
    def viewport_cards():
        page.set_viewport_size({'width':1440,'height':900});fresh();bottom=page.locator('.media-card').last.bounding_box();footer=page.locator('footer').bounding_box();assert bottom['y']+bottom['height']<=footer['y']+1,(bottom,footer)
    def sample_geometry():
        page.set_viewport_size({'width':1440,'height':900});fresh()
        for sel,want in [('H01',16/9),('H02',4/3),('H04',9/16)]:
            rect=key('item-'+sel).locator('.swatch').bounding_box();assert abs(rect['width']/rect['height']-want)<0.025,(sel,rect,want)
        click('inspect');rect=page.locator('.hero-mat .swatch').bounding_box();assert abs(rect['width']/rect['height']-16/9)<0.025,rect
        click('next-source');expect(page.locator('.hero-mat .swatch')).to_contain_text('S01-P2');expect(key('sample-H01-L3')).to_have_attribute('aria-pressed','true')
        click('next-local');expect(page.locator('.hero-mat .swatch')).to_contain_text('H01-L4');visible('02:23.702');shot('J4-distinct-sample-context')
        nav('Library');key('catalog-filter').fill('Stage');click('item-S02');rect=page.locator('.hero-mat .swatch').bounding_box();assert abs(rect['width']/rect['height']-4/3)<0.025,rect
        nav('Discover');expect(key('sample-H01-L4')).to_have_attribute('aria-pressed','true');expect(page.locator('.hero-mat .swatch')).to_contain_text('H01-L4')
        for w,h in [(1280,800),(980,760),(760,800)]:
            page.set_viewport_size({'width':w,'height':h});rect=page.locator('.hero-mat .swatch').bounding_box();assert abs(rect['width']/rect['height']-16/9)<0.025,(w,rect)
        shot('J7-narrow-geometry')
    for name,fn in [('J1',j1),('J2',j2),('J3',j3),('J4',j4),('J5',j5),('J6',j6),('J7',j7),('J8',j8),('layout-audit',layout_audit),('viewport-cards',viewport_cards),('sample-geometry',sample_geometry)]:run(name,fn)
    report={'browser':browser.version,'mode':'offline in-memory HTML, about:blank, no URL navigation','results':results,'requests':requests,'pageErrors':errors,'consoleErrors':console_errors}
    (out/'browser-results.json').write_text(json.dumps(report,indent=2))
    browser.close()
    print(json.dumps(report,ensure_ascii=False,indent=2))
    sys.exit(0 if all(x['status']=='PASS_OBSERVED' for x in results) and not requests and not errors and not console_errors else 1)
