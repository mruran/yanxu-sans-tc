"""Expose only preview assets and selected font files over loopback."""
import argparse
import shutil
import functools
import json
from pathlib import Path
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
from build import ROOT,read,save,digest
from fontTools.ttLib import TTFont


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--serve',action='store_true')
    parser.add_argument('--port',type=int,default=0)
    args=parser.parse_args()
    site=ROOT/'preview'
    files=[dict(id=r['id'],file=r['file'],static=False) for r in read(ROOT/'manifest.json')['fonts']]
    for p in sorted(Path('stage5/books/fonts').glob('*.?tf')):
        assert digest(p)==read(p.with_name(p.suffix[1:]+'.json'))['sha256']
        files.append(dict(id='book-N-'+p.suffix[1:],file=str(p),static=True))
    assets={'/font-'+r['id']:Path(r['file']) for r in files}
    for r in files:r['url']='font-'+r['id']
    (site/'files.js').write_text('const files='+json.dumps(files)+';')
    shutil.copyfile(Path(__file__).with_name('specimen.html'),site/'candidates.html')
    class Handler(SimpleHTTPRequestHandler):
        def translate_path(self,path):
            return str(assets[path]) if path in assets else super().translate_path(path)
        def log_message(self,*args):pass
    with ThreadingHTTPServer(('127.0.0.1',args.port),functools.partial(Handler,directory=str(site))) as server:
        url=f'http://127.0.0.1:{server.server_port}/'
        if args.serve:
            print(url+'candidates.html',flush=True)
            server.serve_forever()
            return
        Thread(target=server.serve_forever,daemon=True).start()
        out=ROOT/'evidence/specimens'
        out.mkdir(parents=True,exist_ok=True)
        with sync_playwright() as pw:
            browser=pw.chromium.launch(channel='chrome')
            page=browser.new_page(viewport={'width':1000,'height':820},locale='zh-TW',device_scale_factor=1)
            page.goto(url+'candidates.html',timeout=60000)
            page.evaluate('window.firstLoad')
            cdp=page.context.new_cdp_session(page)
            cdp.send('DOM.enable');cdp.send('CSS.enable')
            doc=cdp.send('DOM.getDocument')['root']['nodeId']
            samples=[]
            for r in files:
                assert page.evaluate('id=>show(id)',r['id'])=='loaded'
                page.screenshot(path=out/(r['id']+'.png'))
                used={}
                for sel in ('#uv','#fallback','#ruby','#tcy','#punct'):
                    node=cdp.send('DOM.querySelector',{'nodeId':doc,'selector':sel})['nodeId']
                    used[sel]=cdp.send('CSS.getPlatformFontsForNode',{'nodeId':node})['fonts']
                    assert used[sel] and all(f['isCustomFont']==(sel!='#fallback') for f in used[sel])
                samples.append(dict(id=r['id'],fonts=used))
            page.goto(url,timeout=30000)
            page.evaluate('document.fonts.ready')
            # Recheck all coverage declarations against the two patched WOFF2 binaries.
            for v in 'NF':
                info=page.evaluate('v=>specimen.fonts[v]',v)
                with TTFont(site/info['file'],lazy=True) as font:
                    assert info['cps']==sorted({cp for t in font['cmap'].tables if t.isUnicode() and t.format!=14 for cp in t.cmap})
                    assert info['uvs']==sorted([cp,vs] for t in font['cmap'].tables if t.format==14 for vs,items in t.uvsDict.items() for cp,_ in items)
            page.screenshot(path=out/'demo.png',full_page=True)
            save(out/'fonts.json',dict(browser=browser.version,records=samples))
            browser.close()
        server.shutdown()


if __name__=='__main__':main()
