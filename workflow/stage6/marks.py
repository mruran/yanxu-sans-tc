"""Retest all mapped combining marks with bases, generous padding and per-cluster font evidence."""
import io
from collections import defaultdict
from playwright.sync_api import sync_playwright
from atlas import Image,ImageChops,provenance
from build import ROOT,read,save

HTML='''<!doctype html><html lang="zh-TW"><style>@font-face{font-family:T;src:url(font);font-weight:200 900}
*{box-sizing:border-box}body{margin:0;background:white;color:black}main{display:grid;grid-template-columns:repeat(12,64px)}
span{height:64px;width:64px;display:grid;place-items:center;font:200 22px/1 T,sans-serif;font-synthesis:none}</style><main></main></html>'''


def base(cp):
    if cp<0x2000:return 'a'
    if cp in (0x302e,0x302f):return '가'
    if cp in (0x3099,0x309a):return 'は'
    return '口'


def main():
    out=ROOT/'evidence/marks'
    out.mkdir(parents=True,exist_ok=True)
    groups=defaultdict(list)
    for r in read(ROOT/'manifest.json')['fonts']:groups[r['group']].append(r)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome')
        for group,rows in groups.items():
            marks=[c for c,_,cat in read(ROOT/'evidence'/(group+'-cases.json')) if cat.startswith('M')]
            ref={}
            for ident,path in [(group+'-upstream',rows[0]['source'])]+[(r['id'],r['file']) for r in rows]:
                page=browser.new_page(viewport={'width':768,'height':512},device_scale_factor=1,locale='zh-TW')
                def serve(route):
                    if route.request.url=='http://marks.test/font':route.fulfill(path=path,content_type='application/octet-stream')
                    else:route.fulfill(body=HTML,content_type='text/html; charset=utf-8')
                page.route('http://marks.test/**',serve);page.goto('http://marks.test/')
                page.evaluate("document.fonts.load('200 22px T','口')")
                cdp=page.context.new_cdp_session(page);cdp.send('DOM.enable');cdp.send('CSS.enable')
                doc=cdp.send('DOM.getDocument')['root']['nodeId']
                records=[]
                for mode in ('horizontal-tb','vertical-rl'):
                    texts=[s for cp in marks for s in (base(cp),base(cp)+chr(cp),chr(cp))]
                    page.evaluate("""([texts,mode])=>{const nodes=texts.map((s,i)=>{const n=document.createElement('span');
                    n.style.writingMode=mode;n.id='c'+i;n.textContent=s;return n});document.querySelector('main').replaceChildren(...nodes)}""",[texts,mode])
                    png=page.screenshot()
                    img=Image.open(io.BytesIO(png)).convert('L')
                    if ident.endswith('-upstream'):ref[mode]=img.copy()
                    elif mode=='vertical-rl' and ident.endswith('-woff2'):(out/(ident+'-vertical.png')).write_bytes(png)
                    for i,cp in enumerate(marks):
                        def tile(im,j):
                            x=(j%12)*64;y=(j//12)*64
                            return im.crop((x,y,x+64,y+64))
                        j=i*3
                        cluster=tile(img,j+1)
                        rec=dict(cp=cp,base=base(cp),mode=mode,cluster_differs_from_base=bool(ImageChops.difference(tile(img,j),cluster).getbbox()),
                                 solo_has_ink=tile(img,j+2).getextrema()[0]<255,
                                 same_cluster_pixels_as_upstream=not ImageChops.difference(tile(ref[mode],j+1),cluster).getbbox(),
                                 fonts=provenance(cdp,doc,'#c'+str(j+1)))
                        records.append(rec)
                save(out/(ident+'.json'),records)
                page.close()
        browser.close()


if __name__=='__main__':main()
