"""Render the actual XHTML/CSS/font bytes of each archived sample in Chrome."""
import json
from pathlib import PurePosixPath
from zipfile import ZipFile
from playwright.sync_api import sync_playwright
from visual import OUT


def main():
    results=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome')
        for book in sorted((OUT/'books').glob('*.epub')):
            if book.name.endswith('.kepub.epub'):continue
            with ZipFile(book) as z:
                page=browser.new_page(locale='zh-TW',viewport={'width':600,'height':800})
                def serve(route):
                    leaf=PurePosixPath(route.request.url.split('?')[0]).name
                    if 'EPUB/'+leaf not in z.namelist():
                        route.abort()
                        return
                    types={'xhtml':'application/xhtml+xml','css':'text/css','otf':'font/otf','ttf':'font/ttf'}
                    route.fulfill(body=z.read('EPUB/'+leaf),content_type=types[leaf.rsplit('.',1)[-1]])
                page.route('**/*',serve)
                page.goto('http://book.test/part1.xhtml',timeout=30000)
                page.evaluate('document.fonts.ready')
                mode=page.locator('html').evaluate('e=>getComputedStyle(e).writingMode')
                assert mode==('vertical-rl' if 'vertical' in book.name else 'horizontal-tb')
                cdp=page.context.new_cdp_session(page)
                cdp.send('DOM.enable');cdp.send('CSS.enable')
                doc=cdp.send('DOM.getDocument')['root']['nodeId']
                used={}
                for sel in ('.han','rt','.emoji'):
                    node=cdp.send('DOM.querySelector',{'nodeId':doc,'selector':sel})['nodeId']
                    fonts=cdp.send('CSS.getPlatformFontsForNode',{'nodeId':node})['fonts']
                    custom='control' not in book.name and sel!='.emoji'
                    assert fonts and all(f['isCustomFont']==custom for f in fonts)
                    if custom:assert all(f['postScriptName']=='YanxuBookTestN-Regular' for f in fonts)
                    used[sel]=fonts
                results.append(dict(file=book.name,mode=mode,fonts=used))
                page.close()
        version=browser.version
        browser.close()
    assert len(results)==6
    (OUT/'books/render.json').write_text(json.dumps(dict(chrome=version,results=results),ensure_ascii=False,indent=2))


if __name__=='__main__':main()
