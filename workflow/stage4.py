#!/usr/bin/env python3
"""Compare pinned desktop fonts with their stage 3 full-coverage candidates."""
import argparse
import gzip
import hashlib
import io
import json
import platform
import subprocess
from pathlib import Path
from importlib.metadata import version

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.ttLib.woff2 import decompress
from stage4_browser import browser_checks

PIN = '00274ad1962268eb06743ba956e051d1345a0688'
CASES = {
    'han':'臺灣排版', 'latin':'AV2026', 'mixed':'「臺北（Taipei）」，第 12 期。',
    'punct':'「『測試』」；，。、：！？,.;:!?()', 'bopomofo':'注音ㄓㄨˋㄧㄣ',
    'latin-features':'AV office ffi 1/2', 'combining':'a\u0301', 'missing':'🦦',
}


def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n')


def sha(path: Path) -> str:
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def uvs_map(font: TTFont) -> dict:
    return {(cp,vs):name for table in font['cmap'].tables if table.format == 14
            for vs,entries in table.uvsDict.items() for cp,name in entries}


def axes(font: TTFont) -> dict:
    return {a.axisTag:[a.minValue,a.defaultValue,a.maxValue] for a in font['fvar'].axes}


def settings(limits: dict) -> dict:
    default = {k:x[1] for k,x in limits.items()}
    return {'default':default,'regular':default|{'wght':400},'heavy':default|{'wght':limits['wght'][2]},
            'narrow':default|{'wdth':limits['wdth'][0]},'wide':default|{'wdth':limits['wdth'][2]},
            'spacing':default|{'IDSP':limits['IDSP'][2]},
            'combined':default|{'wght':700,'wdth':80,'IDSP':50}}


def shape(font: hb.Font, text: str, direction: str, features: dict) -> list:
    buf = hb.Buffer()
    buf.add_codepoints(list(map(ord,text)))
    buf.guess_segment_properties()
    buf.language = 'zh-TW'
    buf.direction = direction
    hb.shape(font,buf,features)
    upm = font.face.upem
    return [[i.codepoint,i.cluster,p.x_advance/upm,p.y_advance/upm,p.x_offset/upm,p.y_offset/upm]
            for i,p in zip(buf.glyph_infos,buf.glyph_positions,strict=True)]


def probe(row: dict, output: Path) -> dict:
    source, candidate = Path(row['source']), Path(row['candidates']['file'])
    pair = source.name
    # Decode only in memory. Browser tests open the actual WOFF2.
    decoded = io.BytesIO()
    decompress(candidate,decoded)
    fonts = [hb.Font(hb.Face(data)) for data in (source.read_bytes(),decoded.getvalue())]
    for font in fonts:
        font.scale = (font.face.upem,font.face.upem)
    with TTFont(source,lazy=True) as a, TTFont(candidate,lazy=True) as b:
        same_order = a.getGlyphOrder()==b.getGlyphOrder()
        if not same_order or axes(a)!=axes(b) or a['head'].unitsPerEm!=b['head'].unitsPerEm:
            raise ValueError(f'{pair}: glyph order, axes or UPEM differ')
        uv = uvs_map(a)
        if len(uv)!=38 or uv != uvs_map(b) or a.getBestCmap()!=b.getBestCmap():
            raise ValueError(f'{pair}: cmap precondition failed')
        if ord(CASES['missing']) in a.getBestCmap():
            raise ValueError('Missing-glyph control is covered')
        coords = settings(axes(a))
        static = [{'base':cp,'selector':vs,'type':'default' if name is None else 'alternate',
                   'base_gid':a.getGlyphID(a.getBestCmap()[cp]),
                   'uvs_gid':a.getGlyphID(name or a.getBestCmap()[cp])}
                  for (cp,vs),name in sorted(uv.items())]
    cases = list(CASES.items())
    for item in static:
        base, selector = item['base'],item['selector']
        label = f'U+{base:04X}/U+{selector:04X}'
        cases.extend([(label+' base',chr(base)),(label,chr(base)+chr(selector))])
    errors, missing, control, actual_uvs = [],set(),{},[]
    count = 0
    with gzip.open(output/(pair+'.jsonl.gz'),'wt',encoding='utf-8') as log:
        for setting,coord in coords.items():
            for font in fonts:
                font.set_variations(coord)
            for direction in ('ltr','ttb'):
                shaped = {}
                for label,text in cases:
                    profiles = [{}]
                    if label=='latin-features':
                        profiles += [{'liga':0,'kern':0},{'liga':1,'kern':1,'frac':1}]
                    if label=='punct':
                        profiles += [{'vert':0,'vrt2':0},{'vert':1,'vrt2':1}]
                    for features in profiles:
                        before,after = [shape(f,text,direction,features) for f in fonts]
                        rec = dict(case=label,text=text,codepoints=list(map(ord,text)),axes=coord,
                                   direction=direction,language='zh-TW',features=features,
                                   source=before,candidate=after)
                        log.write(json.dumps(rec,ensure_ascii=False,separators=(',',':'))+'\n')
                        count += 1
                        if before!=after:
                            errors.append(rec)
                        if any(g[0]==0 for g in before):
                            missing.add(label)
                        if not features:
                            shaped[label]=before
                    if label in ('han','latin') and direction=='ltr':
                        control.setdefault(setting,{})[label]=sum(g[2] for g in shaped[label])
                for item in static:
                    key=f"U+{item['base']:04X}/U+{item['selector']:04X}"
                    base_gid=[g[0] for g in shaped[key+' base']]
                    seq_gid=[g[0] for g in shaped[key]]
                    actual_uvs.append(dict(case=key,setting=setting,direction=direction,
                                           base_gids=base_gid,sequence_gids=seq_gid,
                                           distinct=seq_gid!=base_gid))
    write_json(output/(pair+'.uvs.json'),dict(cmap=static,shaping=actual_uvs))
    return dict(source=str(source),candidate=str(candidate),glyph_order_equal=same_order,
                upem=fonts[0].face.upem,axes=coords,checks=count,differences=errors,
                shared_missing_cases=sorted(missing),horizontal_advance_em=control,
                default_ltr_uvs_distinct=sum(x['distinct'] for x in actual_uvs
                                             if x['direction']=='ltr' and x['setting']=='default'))


def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=Path('stage4'))
    args=parser.parse_args()
    out=args.output
    out.mkdir(exist_ok=True,parents=True)
    head=subprocess.check_output(['git','-C','inputs','rev-parse','HEAD'],text=True).strip()
    if head!=PIN:
        raise ValueError('Upstream HEAD differs from pin')
    rows=json.loads(Path('stage3/results.json').read_text())
    expected={f'inputs/VAR_{k}/ZevHeiTC-{v}-VF.{k.lower()}' for k in ('OTF','TTF') for v in 'NF'}
    if len(rows)!=4 or {r['source'] for r in rows}!=expected:
        raise ValueError('Incomplete stage 3 manifest')
    hashes={}
    for r in rows:
        for p,d in [(r['source'],r['sha256']),(r['candidates']['file'],r['candidates']['sha256'])]:
            hashes[p]=sha(Path(p))
            if hashes[p]!=d:
                raise ValueError(f'Hash mismatch: {p}')
    env=dict(commit=head,sha256=hashes,python=platform.python_version(),os=platform.platform(),
             harfbuzz=hb.version_string(),packages={p:version(p) for p in ('uharfbuzz','fonttools','playwright','brotli')},
             glyph_record=['gid','cluster (codepoint index)','x_advance_em','y_advance_em','x_offset_em','y_offset_em'])
    write_json(out/'environment.json',env)
    hb_results=[probe(r,out) for r in rows]
    write_json(out/'harfbuzz.json',hb_results)
    browser=browser_checks(rows,out)
    code=int(any(r['differences'] for r in hb_results) or bool(browser['failures']))
    write_json(out/'status.json',dict(command='workflow/stage4.sh',exit=code,
                                     shaping_cases=sum(r['checks'] for r in hb_results),
                                     browser_pairs=len(browser['results']),browser_failures=browser['failures']))
    return code


if __name__=='__main__':
    raise SystemExit(main())
