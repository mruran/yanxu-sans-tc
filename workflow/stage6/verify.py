"""Validate all delivery containers, sharing FontBakery only across identical sfnt bytes."""
import os
from pathlib import Path
import shutil
import subprocess
import json
from importlib.metadata import version
import ots
from fontTools.ttLib import TTFont
from build import ROOT,CACHE,read,save,digest


def demo():
    site=ROOT/'preview'
    shutil.copytree('stage5/preview',site,dirs_exist_ok=True)
    rows=[]
    for p in sorted(site.glob('*.woff2')):
        with TTFont(p,recalcBBoxes=False,recalcTimestamp=False) as f:
            old={k:f.getTableData(k) for k in f.reader.keys()}
            assert f['OS/2'].fsSelection & 0x21 == 0
            f['OS/2'].fsSelection |= 1<<6
            regular=[i for i in f['fvar'].instances if i.coordinates=={'wght':400,'wdth':100,'IDSP':0}]
            assert len(regular)==1 and f['name'].getDebugName(regular[0].subfamilyNameID)=='400'
            # Use a dedicated name record to avoid changing the shared STAT naming.
            regular[0].subfamilyNameID=f['name'].addName('Regular',platforms=((3,1,0x409),))
            tmp=p.with_suffix('.tmp')
            f.save(tmp);tmp.replace(p)
        with TTFont(p,recalcTimestamp=False,recalcBBoxes=False) as f:
            changed=[k for k in old if old[k]!=f.getTableData(k)]
            # WOFF2's default glyf transform can normalize padding. Retain the stage 5 glyph data.
            assert set(changed)<= {'OS/2','name','fvar','head','loca','glyf'},changed
            sfnt=CACHE/(p.stem+'.ttf');f.flavor=None;f.save(sfnt)
        rows.append(dict(id=p.stem,file=str(p),sfnt=str(sfnt),sha256=digest(p),changed=changed))
    return rows


def main():
    rows=read(ROOT/'manifest.json')['fonts']+demo()
    out=ROOT/'evidence/validation'
    out.mkdir(parents=True,exist_ok=True)
    runs=[]
    checked={}
    for r in rows:
        p=r['file']
        ots_run=subprocess.run([ots.OTS_SANITIZE,p,os.devnull],capture_output=True,text=True,timeout=180)
        sfnt_hash=digest(r['sfnt'])
        if sfnt_hash not in checked:
            dest=out/(r['id']+'.json')
            cmd=['.venv/bin/fontbakery','check-opentype','--skip-network','--no-colors','--json',str(dest),r['sfnt']]
            run=subprocess.run(cmd,capture_output=True,text=True,timeout=1200)
            report=read(dest)
            assert report['sections'] and not report['result'].get('(not finished)',0)
            checked[sfnt_hash]=dict(command=cmd,exit=run.returncode,report=str(dest),result=report['result'])
        runs.append(dict(id=r['id'],sha256=r['sha256'],decoded_sha256=sfnt_hash,
                         ots=dict(command=['ots-sanitize',p,os.devnull],exit=ots_run.returncode,output=ots_run.stdout+ots_run.stderr),
                         fontbakery=checked[sfnt_hash]))
        save(out/'runs.json',runs)
    save(out/'versions.json',{p:version(p) for p in ('fonttools','brotli','fontbakery','opentype-sanitizer','playwright')})
    if any(r['ots']['exit']!=0 for r in runs):raise ValueError('OTS regression')
    for r in runs[-2:]:
        if r['fontbakery']['result'].get('FAIL',0):raise ValueError(f"Subset FAIL: {r['id']}")


if __name__=='__main__':main()
