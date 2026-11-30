"""Local, fixed-viewport Chromium layout regression for the original and candidate."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

HTML = """<!doctype html><html lang="zh-TW"><meta charset="utf-8"><style>
@font-face{font-family:Probe;src:url(/font);font-weight:200 900;font-stretch:75% 125%}
*{box-sizing:border-box}body{margin:0;font:20px/1.6 Probe, sans-serif;font-synthesis:none}
main{display:flex;gap:12px;align-items:flex-start}
section{margin:0;line-break:strict;word-break:normal;overflow-wrap:normal;
text-orientation:mixed;inline-size:9em} #rules{inline-size:4em} rt{font-size:50%}
#tcy{text-combine-upright:all} </style><main>
<section id="mix">「<span id="han">臺灣</span>」第<span id="tcy">12</span>期（<span id="latin">Taipei</span>），
<ruby>字<rt id="ruby">ㄗˋ</rt></ruby>與ＡＢ、AB 3.5%！半形, 全形，換行。<span id="fallback">🦦</span></section>
<section id="rules">甲乙丙「丁戊」己庚辛，壬癸。甲乙（丙丁）戊己、庚辛。</section></main></html>"""

MEASURE = """() => {
 const result = {};
 for (const id of ['mix','rules']) {
   const section=document.getElementById(id), origin=section.getBoundingClientRect();
   const vertical=getComputedStyle(section).writingMode==='vertical-rl';
   const tree=document.createTreeWalker(section,NodeFilter.SHOW_TEXT);
   const chars=[], bands=new Map();
   while(tree.nextNode()){
     const n=tree.currentNode;let index=0;
     for(const ch of n.textContent){
       const range=new Range();range.setStart(n,index);index+=ch.length;range.setEnd(n,index);
       const r=range.getBoundingClientRect();
       const box=[r.x-origin.x,r.y-origin.y,r.width,r.height];
       chars.push([ch,n.parentElement.tagName,...box]);
       if(id==='rules'){
         const pos=vertical?r.x:r.y;
         bands.set(pos,(bands.get(pos)||'')+ch);
       }
     }
   }
   result[id]={width:origin.width,height:origin.height,characters:chars,
     lines:[...bands.values()],writingMode:getComputedStyle(section).writingMode};
 }
 result.tcy=getComputedStyle(document.querySelector('#tcy')).textCombineUpright;
 return result;
}"""


def browser_checks(rows: list, out: Path) -> dict:
    results, failures = [],[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome')
        env=dict(browser=browser.version,channel='chrome',headless=True,viewport={'width':900,'height':640},
                 dpr=1,lang='zh-TW',font_px=20,line_height=1.6,inline_em={'mix':9,'rules':4},
                 coordinates={'default':[200,100,0],'combined':[700,80,50]},unit='CSS px')
        for row in rows:
            observations={}
            for side,path in [('source',row['source']),('candidate',row['candidates']['file'])]:
                context=browser.new_context(viewport=env['viewport'],device_scale_factor=1,locale=env['lang'],
                                            service_workers='block')
                page=context.new_page()
                def route_local(route):
                    if route.request.url=='http://stage4.test/font':
                        route.fulfill(path=path,content_type='application/octet-stream')
                    elif route.request.url=='http://stage4.test/':
                        route.fulfill(body=HTML,content_type='text/html; charset=utf-8')
                    else:
                        route.abort()
                page.route('**/*',route_local)
                page.goto('http://stage4.test/',timeout=30000)
                page.evaluate("""async()=>{const faces=await document.fonts.load('20px Probe','臺灣');
                                if(!faces.length||faces.some(f=>f.status!=='loaded'))throw Error('font load failed');
                                await document.fonts.ready}""")
                cdp=context.new_cdp_session(page)
                cdp.send('DOM.enable');cdp.send('CSS.enable')
                root=cdp.send('DOM.getDocument')['root']['nodeId']
                nodes={k:cdp.send('DOM.querySelector',{'nodeId':root,'selector':'#'+k})['nodeId']
                       for k in ('han','latin','ruby','tcy','fallback')}
                for key,coords in env['coordinates'].items():
                    for mode in ('horizontal-tb','vertical-rl'):
                        page.evaluate("""async ([coords,mode])=>{
                            document.body.style.fontVariationSettings=coords.map((v,i)=>
                              '"'+['wght','wdth','IDSP'][i]+'" '+v).join(',');
                            document.querySelectorAll('section').forEach(s=>s.style.writingMode=mode);
                            await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
                        }""",[coords,mode])
                        layout=page.evaluate(MEASURE)
                        fonts={k:cdp.send('CSS.getPlatformFontsForNode',{'nodeId':n})['fonts']
                               for k,n in nodes.items()}
                        observations[(side,key,mode)]=dict(layout=layout,fonts=fonts)
                context.close()
            for key in env['coordinates']:
                for mode in ('horizontal-tb','vertical-rl'):
                    a,b=[observations[(side,key,mode)] for side in ('source','candidate')]
                    diff=[]
                    if a['layout']!=b['layout']:
                        diff.append('layout')
                    for k in a['fonts']:
                        def signature(obs):
                            return sorted((f['isCustomFont'],'' if f['isCustomFont'] else f['postScriptName'],
                                           f['glyphCount']) for f in obs['fonts'][k])
                        if signature(a)!=signature(b):
                            diff.append('font usage '+k)
                        for side,obs in [('source',a),('candidate',b)]:
                            fonts=obs['fonts'][k]
                            if not fonts or not all(f['glyphCount']>0 and f['isCustomFont']==(k!='fallback') for f in fonts):
                                diff.append(side+' unexpected font '+k)
                    lines=b['layout']['rules']['lines']
                    if len(lines)<2:
                        diff.append('wrap control did not wrap')
                    violations=[s for s in lines if s.startswith(tuple('」，。、）')) or s.endswith(tuple('「（'))]
                    sample=dict(source_file=row['source'],candidate_file=row['candidates']['file'],
                                setting=key,mode=mode,source=a,candidate=b,differences=diff,
                                candidate_kinsoku_violations=violations)
                    results.append(sample)
                    if diff:
                        failures.append([row['source'],key,mode,diff])
        browser.close()
    evidence=dict(environment=env,results=results,failures=failures)
    (out/'browser.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=1)+'\n')
    return evidence
