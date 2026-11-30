"""Offline, paged DOM rasterization. Every input is loaded directly by Chrome."""
import argparse
import hashlib
import io
import json
import platform
import socket
import subprocess
import urllib.request
import sys
import unicodedata
from pathlib import Path
from collections import Counter

from build import ROOT,CACHE,read,save,digest
sys.path.insert(0,str(CACHE/'python'))
from PIL import Image, ImageChops, __version__ as pillow_version
from playwright.sync_api import sync_playwright

OUT=ROOT/'evidence/chrome'
SIZE=32
BATCH=1024
HTML="""<!doctype html><html lang=zh-TW><meta charset=utf-8><style>
@font-face{font-family:TestFace;src:url(asset);font-weight:200 900;font-stretch:75% 125%}
*{box-sizing:border-box}html,body{margin:0;background:#fff;color:black}#grid{width:1024px}
.row{display:flex;height:32px}.cell{width:32px;height:32px;overflow:hidden;display:grid;place-items:center;
font:200 18px/1.1 TestFace,sans-serif;font-synthesis:none;font-variation-settings:"wght" 200,"wdth" 100,"IDSP" 0}
</style><div id=grid></div></html>"""
DRAW="""([cases,vertical])=>{const fragment=document.createDocumentFragment();let row;
for(const [i,entry] of cases.entries()){
 if(i%32===0){row=document.createElement('div');row.className='row';row.id='r'+(i>>5);fragment.append(row)}
 const s=document.createElement('span');s.id='c'+i;s.className='cell';s.style.writingMode=vertical?'vertical-rl':'horizontal-tb';
 s.textContent=String.fromCodePoint(...entry);row.append(s);
}document.querySelector('#grid').replaceChildren(fragment);void document.body.offsetHeight}"""


def provenance(cdp,doc,selector):
    node=cdp.send('DOM.querySelector',{'nodeId':doc,'selector':selector})['nodeId']
    return cdp.send('CSS.getPlatformFontsForNode',{'nodeId':node})['fonts']


def classify(case):
    cp,vs,cat=case
    if vs:return 'UVS'
    if cat.startswith('Z'):return 'separator'
    if cat in ('Cf','Cc') or 0xFE00<=cp<=0xFE0F or 0xE0100<=cp<=0xE01EF:return 'control_or_ignorable'
    if cat.startswith('M'):return 'combining'
    return 'other'


def scan(browser,port,r,path,ident,reference,*,standalone=False,explicit_ps=None,weight=200):
    out=OUT/ident
    out.mkdir(parents=True,exist_ok=True)
    cases=read(ROOT/'evidence'/(r['group']+'-cases.json'))
    base=CACHE/'atlas'/r['group']
    base.mkdir(parents=True,exist_ok=True)
    ctx=browser.new_context(viewport={'width':1024,'height':1024},device_scale_factor=1,locale='zh-TW',service_workers='block')
    page=ctx.new_page()
    def serve(route):
        if route.request.url=='http://atlas.test/asset':route.fulfill(path=path,content_type='application/octet-stream')
        elif route.request.url=='http://atlas.test/':route.fulfill(body=HTML,content_type='text/html; charset=utf-8')
        else:route.abort()
    page.route('**/*',serve)
    page.goto('http://atlas.test/',timeout=60000)
    page.evaluate("""async()=>{const f=await document.fonts.load('200 18px TestFace','臺');
                              if(f.length!==1||f[0].status!=='loaded') throw Error('load failed')}""")
    if weight!=200:
        page.add_style_tag(content=f'.cell{{font-weight:{weight};font-variation-settings:normal}}')
    cdp=ctx.new_cdp_session(page)
    cdp.send('DOM.enable');cdp.send('CSS.enable')
    doc=cdp.send('DOM.getDocument')['root']['nodeId']
    page.evaluate(DRAW,[[[0x81fa],[0x1F9A6]],False])
    expected=provenance(cdp,doc,'#c0')
    expected_name=('ZevHeiTC-'+r['group'][0]) if reference else ('YanxuSansTC'+r['group'][0]+'-Regular')
    if explicit_ps:expected_name=explicit_ps
    if len(expected)!=1 or not expected[0]['isCustomFont'] or not expected[0]['postScriptName'].startswith(expected_name):
        raise ValueError((ident,expected))
    fallback=provenance(cdp,doc,'#c1')
    if not fallback or any(f['isCustomFont'] for f in fallback):raise ValueError((ident,fallback))
    with urllib.request.urlopen(f'http://127.0.0.1:{port}/json/list',timeout=10) as resp:
        endpoint=next(t['webSocketDebuggerUrl'] for t in json.load(resp) if t['url']=='http://atlas.test/')
    helper=subprocess.Popen(['node',str(Path(__file__).with_name('font_usage.mjs')),endpoint],
                            stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
    records=[]
    for mode in ['ltr','ttb']:
        pages=[]
        issues=[]
        stats=Counter()
        for start in range(0,len(cases),BATCH):
            batch=cases[start:start+BATCH]
            page.evaluate(DRAW,[[[cp,vs] if vs else [cp] for cp,vs,_ in batch],mode=='ttb'])
            helper.stdin.write(json.dumps(dict(count=len(batch),ps=expected[0]['postScriptName']))+'\n')
            helper.stdin.flush()
            usage=json.loads(helper.stdout.readline())
            fonts=usage['totals']
            for i,used in usage['odd']:
                issues.append(dict(kind='fallback',case=batch[i],fonts=used))
            unattributed=set(usage['empty'])
            png=page.screenshot(timeout=60000)
            current=Image.open(io.BytesIO(png)).convert('L')
            name=f'{mode}-{start:05}.png'
            if reference:(base/name).write_bytes(png)
            changed=None
            if not standalone:
                with Image.open(base/name) as img:
                    delta=ImageChops.difference(img.convert('L'),current)
                changed=delta.getbbox()
            for i,case in enumerate(batch):
                x=i%32*SIZE;y=i//32*SIZE
                box=(x,y,x+SIZE,y+SIZE)
                cat=classify(case)
                stats[cat]+=1
                if case[0]>0xffff:stats['supplementary']+=1
                blank=current.crop(box).getextrema()[0]==255
                if i in unattributed:
                    issues.append(dict(kind='no_platform_run',case=case,blank=blank))
                if blank:
                    stats['empty_'+cat]+=1
                    issues.append(dict(kind='no_visible_ink',case=case,category=cat))
                if changed and delta.crop(box).getbbox():
                    issues.append(dict(kind='pixel_difference',case=case))
            pages.append(dict(start=start,count=len(batch),pixel_sha256=hashlib.sha256(current.tobytes()).hexdigest(),fonts=fonts))
        records.append(dict(mode=mode,counts=dict(stats),issues=issues,pages=pages))
        save(out/(mode+'.json'),records[-1])
    helper.stdin.close()
    if helper.wait(timeout=10):raise RuntimeError("CDP helper failed")
    ctx.close()
    save(out/'status.json',dict(renderer=browser.version,os=platform.platform(),pillow=pillow_version,sha256=digest(path),
                               source=str(path),expected_font=expected,fallback_control=fallback,
                               cases=len(cases),modes=['ltr','ttb'],coordinates=[weight,100,0],upstream_pixel_comparison=not standalone and not reference,css_px=18,dpr=1,complete=True))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--group',choices=['N-otf','F-otf','N-ttf','F-ttf'])
    args=parser.parse_args()
    rows=read(ROOT/'manifest.json')['fonts']
    with sync_playwright() as pw:
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        browser=pw.chromium.launch(channel='chrome',args=[f'--remote-debugging-port={port}','--remote-debugging-address=127.0.0.1'])
        for group in sorted({r['group'] for r in rows}):
            if args.group and args.group!=group:continue
            matched=[r for r in rows if r['group']==group]
            scan(browser,port,matched[0],matched[0]['source'],group+'-upstream',True)
            for r in matched:scan(browser,port,r,r['file'],r['id'],False)
        browser.close()


if __name__=='__main__':main()
