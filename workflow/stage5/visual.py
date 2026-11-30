"""Capture matched specimens from the actual eight input files."""
from pathlib import Path
import hashlib
import json
import platform
from playwright.sync_api import sync_playwright

OUT = Path('stage5')
SAMPLE = '「<span class="han">臺灣</span>的<ruby>字<rt>ㄗˋ</rt></ruby>」第<span class="digits">12</span>期（<span class="latin">Taipei</span>），鬱鬱蔥蔥。〈筆畫與標點〉：測試 3.5%，回退<span class="emoji">🦦</span>。'
SETS = {'default':(200,100,0),'regular':(400,100,0),'narrow':(700,80,50)}


def inputs():
    env=json.loads(Path('stage4/environment.json').read_text())
    for p,h in env['sha256'].items():
        with open(p,'rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest()!=h: raise ValueError(p)
    return json.loads(Path('stage3/results.json').read_text())


def main():
    folder=OUT/'visual'
    folder.mkdir(exist_ok=True,parents=True)
    records=[]
    index=['# 小字看圖索引','','每張圖左為原版，右為候選；每組依序顯示 12、14、16 CSS px。點開原圖，以 100% 比例檢查。','',
           '先看窄寬 12 px 的「鬱鬱蔥蔥」是否黏筆，再看「（Taipei），」的間距與斷行、注音是否裁切，最後核對直排的「12」及 🦦 回退。','']
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome')
        for row in inputs():
            src=Path(row['source'])
            tag=src.stem+'-'+src.suffix[1:]
            context=browser.new_context(locale='zh-TW',viewport={'width':900,'height':720},device_scale_factor=1)
            page=context.new_page()
            def route(req):
                key=req.request.url.rsplit('/',1)[-1]
                if key in ('original','candidate'):
                    req.fulfill(path=str(src) if key=='original' else row['candidates']['file'])
                else:
                    req.fulfill(body=html,content_type='text/html; charset=utf-8')
            page.route('http://stage5.test/**',route)
            html='''<!doctype html><html lang="zh-TW"><meta charset="utf-8"><style>
@font-face{font-family:Orig;src:url(original);font-weight:200 900;font-stretch:75% 125%}
@font-face{font-family:Cand;src:url(candidate);font-weight:200 900;font-stretch:75% 125%}
*{box-sizing:border-box}body{background:#faf9f6;color:#201f1c;margin:24px;font:14px system-ui}
h1{font-size:20px}main{display:grid;grid-template-columns:1fr 1fr;gap:14px}
article{background:white;border:1px solid #ccc;padding:14px}h2{font-size:16px}
small{display:block;color:#56524c}p{inline-size:16em;margin:6px 0 12px;line-height:1.7;line-break:strict;font-synthesis:none}
.digits{text-combine-upright:all}rt{font-size:50%}.row{border-top:1px solid #ddd;padding-top:5px}</style>
<h1></h1><main>''' + ''.join('<article><h2>'+label+'</h2>'+''.join(f'<div class="row"><small>{sz} CSS px</small><p style="font-family:{family};font-size:{sz}px">{SAMPLE}</p></div>' for sz in (12,14,16))+'</article>' for family,label in [('Orig','上游原版'),('Cand','岩序黑體候選')])+'</main></html>'
            page.goto('http://stage5.test/',timeout=30000)
            page.evaluate("""async()=>{await Promise.all(['Orig','Cand'].map(n=>document.fonts.load('16px '+n,'臺灣')));await document.fonts.ready}""")
            cdp=context.new_cdp_session(page)
            cdp.send('DOM.enable');cdp.send('CSS.enable')
            doc=cdp.send('DOM.getDocument')['root']['nodeId']
            for label,coords in SETS.items():
                for mode in ['horizontal-tb','vertical-rl']:
                    title=f'測試用 · {tag} · {mode} · wght／wdth／IDSP = '+ '／'.join(map(str,coords))
                    page.evaluate("""([title,coords,mode])=>{document.querySelector('h1').textContent=title;
                        document.querySelectorAll('p').forEach(p=>{p.style.writingMode=mode;p.style.fontVariationSettings=
                        coords.map((v,i)=>'"'+['wght','wdth','IDSP'][i]+'" '+v).join(',')})}""",[title,coords,mode])
                    name=f'{tag}-{label}-{mode}.png'
                    page.screenshot(path=folder/name,full_page=True)
                    fonts=[]
                    for node in cdp.send('DOM.querySelectorAll',{'nodeId':doc,'selector':'p .han,p rt,p .digits,p .latin,p .emoji'})['nodeIds']:
                        fonts.append(cdp.send('CSS.getPlatformFontsForNode',{'nodeId':node})['fonts'])
                    if len(fonts)!=30 or any(not probe or any(f['isCustomFont']!=(i%5!=4) for f in probe) for i,probe in enumerate(fonts)):
                        raise ValueError(f'Unexpected font usage: {name}')
                    # Record character geometry relative to each specimen, including ruby.
                    geometry=page.locator('p').evaluate_all("""nodes=>nodes.map(p=>{
                      const box=p.getBoundingClientRect(),rows=[];
                      const it=document.createTreeWalker(p,NodeFilter.SHOW_TEXT);
                      while(it.nextNode()){
                        const n=it.currentNode;let i=0;
                        for(const ch of n.textContent){const r=new Range();r.setStart(n,i);i+=ch.length;r.setEnd(n,i);
                          const b=r.getBoundingClientRect();rows.push([ch,b.x-box.x,b.y-box.y,b.width,b.height]);}
                      }return rows})""")
                    if geometry[:3]!=geometry[3:]:
                        raise ValueError(f'Character rectangle difference: {name}')
                    records.append(dict(character_boxes=geometry[:3],paired_rectangles_equal=True,file=name,source=str(src),candidate=row['candidates']['file'],axes=coords,mode=mode,fonts=fonts))
                    index.append(f'- [{tag} · {label} · {mode}]({name})')
            context.close()
        evidence=dict(browser=browser.version,os=platform.platform(),dpr=1,viewport=[900,720],inline_em=16,
                      fonts_order='original then candidate; 12,14,16 px; han,ruby,digits,latin,emoji',results=records)
        (folder/'evidence.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=1))
        browser.close()
    (folder/'README.md').write_text('\n'.join(index)+'\n')


if __name__=='__main__':
    main()
