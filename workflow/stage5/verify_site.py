"""Exercise the preview under a project subpath using actual local assets."""
import functools
import json
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
from visual import OUT


def main():
    handler=functools.partial(SimpleHTTPRequestHandler,directory=str(OUT))
    with ThreadingHTTPServer(('127.0.0.1',0),handler) as server,sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        browser=pw.chromium.launch(channel='chrome')
        logs=[]
        try:
            for w,h in [(1280,800),(390,844)]:
                page=browser.new_page(viewport={'width':w,'height':h},device_scale_factor=1)
                errors=[]
                page.on('pageerror',lambda e:errors.append(str(e)))
                responses=[]
                page.on('response',lambda r:responses.append([r.url.split('/preview/')[-1],r.status]))
                page.goto(f'http://127.0.0.1:{server.server_port}/preview/',timeout=30000)
                page.evaluate('document.fonts.ready')
                for k in ('wght','wdth','IDSP'):
                    page.locator('#'+k).focus()
                    page.keyboard.press('End')
                for mode in ('horizontal','vertical'):
                    page.select_option('#mode',mode)
                    assert page.locator('.sample').first.evaluate('(e)=>getComputedStyle(e).writingMode')==('vertical-rl' if mode=='vertical' else 'horizontal-tb')
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                cdp=page.context.new_cdp_session(page)
                cdp.send('DOM.enable');cdp.send('CSS.enable')
                doc=cdp.send('DOM.getDocument')['root']['nodeId']
                nodes=cdp.send('DOM.querySelectorAll',{'nodeId':doc,'selector':'.sample'})['nodeIds']
                usage=[cdp.send('CSS.getPlatformFontsForNode',{'nodeId':n})['fonts'] for n in nodes]
                for v,fonts in zip('NF',usage,strict=True):
                    assert any(f['isCustomFont'] and f['postScriptName'].split('_')[0]=='YanxuSansTC'+v+'-Regular' for f in fonts), fonts
                for text,expected in [('、\ufe00','均收錄'),('、\U000e0100','U+3001+U+E0100'),('🦦','U+1F9A6')]:
                    page.fill('#text',text)
                    assert all(expected in s for s in page.locator('.coverage').all_text_contents())
                assert not errors and all(code==200 for _,code in responses)
                assert {'YanxuTest-N.woff2','YanxuTest-F.woff2','preview.js','data.js'}<={r[0] for r in responses}
                logs.append(dict(viewport=[w,h],font_usage=usage,responses=responses,coverage_tests=3,overflow=False))
                page.close()
        finally:
            server.shutdown();browser.close()
    (OUT/'preview-tests.json').write_text(json.dumps(logs,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
