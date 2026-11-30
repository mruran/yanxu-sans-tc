"""Audit checkpoint completeness before publishing a local report."""
import csv
import subprocess
from collections import Counter
from pathlib import Path
from build import ROOT,CACHE,read,save,digest


def findings(path):
    return {r['key'][1]:[r['result'],[m['message'] for m in r['logs'] if m['status'] in ('FAIL','WARN','FATAL','ERROR')]]
            for s in read(path)['sections'] for r in s['checks']}


def main():
    rows=read(ROOT/'manifest.json')['fonts']
    validators={r['id']:r for r in read(ROOT/'evidence/validation/runs.json')}
    out=ROOT/'evidence'
    work=[]
    issues=[]
    allmarks=[]
    summary=[]
    for r in rows:
        ident=r['id']
        assert digest(r['file'])==r['sha256'] and digest(r['source'])==r['source_sha256']
        fb=validators[ident]
        assert fb['sha256']==r['sha256'] and fb['ots']['exit']==0
        baseline=findings(Path('baseline/fontbakery')/(Path(r['source']).name+'.json'))
        current=findings(fb['fontbakery']['report'])
        fb_changes={k:[baseline.get(k),current.get(k)] for k in baseline.keys()|current.keys() if baseline.get(k)!=current.get(k)}
        atlas=out/'chrome'/ident
        case_count=r['cmap']+r['uvs']
        cases=read(out/(r['group']+'-cases.json'))
        assert len(cases)==case_count
        info=read(atlas/'status.json')
        assert info['complete'] and info['cases']==case_count and info['sha256']==r['sha256']
        hb=out/'harfbuzz'
        hr=read(hb/(ident+'.json'))
        assert hr['sha256']==r['sha256'] and hr['decoded_sha256']==fb['decoded_sha256']
        h=list(csv.DictReader((hb/(ident+'.csv')).read_text().splitlines()[1:]))
        assert len({(x['wght'],x['wdth'],x['IDSP'],x['direction']) for x in h})==14
        assert all(int(x['singles'])==r['cmap'] and int(x['uvs'])==r['uvs'] for x in h)
        dis=sum(int(x[k]) for x in h for k in ('nominal_missing','notdef','shaping_differences'))
        marks=read(out/'marks'/(ident+'.json'))
        assert len(marks)==64
        mark_issues=[x for x in marks if not x['same_cluster_pixels_as_upstream'] or not x['fonts'] or any(not f['isCustomFont'] for f in x['fonts'])]
        allmarks.extend(x for x in marks if x['cp'] in (0x302b,0x302c) and x['mode']=='vertical-rl')
        count=Counter()
        for mode in ('ltr','ttb'):
            data=read(atlas/(mode+'.json'))
            ref=read(out/'chrome'/(r['group']+'-upstream')/(mode+'.json'))
            assert [x['start'] for x in data['pages']]==list(range(0,case_count,1024))
            assert sum(x['count'] for x in data['pages'])==case_count
            for p,q in zip(data['pages'],ref['pages'],strict=True):
                count['different_pages']+=p['pixel_sha256']!=q['pixel_sha256']
            count.update(i['kind'] for i in data['issues'])
            # Empty glyphs and absent platform runs must also appear on the upstream face.
            exceptional=lambda d:{(i['kind'],tuple(i['case'])) for i in d['issues'] if i['kind'] in ('no_visible_ink','no_platform_run')}
            count['new_empty_or_absent']+=len(exceptional(data)-exceptional(ref))
            count['unattributed_ink']+=sum(not i['blank'] for i in data['issues'] if i['kind']=='no_platform_run')
        if dis or hr['exit'] or count['fallback'] or count['pixel_difference'] or count['different_pages'] or count['new_empty_or_absent'] or count['unattributed_ink'] or mark_issues or fb_changes:
            issues.append(ident)
        work.append(dict(id=ident,sha256=r['sha256'],hb_case_pairs=case_count*14,hb_problems=dis,chrome_tiles=case_count*2,
                         chrome_counts=dict(count),mark_problems=mark_issues,fb_changes=fb_changes,ots_exit=fb['ots']['exit']))
        summary.append(f"| [{ident}]({Path(r['file']).relative_to(ROOT).as_posix()}) | {r['bytes']:,} | {case_count*14:,} | {case_count*2:,} | {dis} | {count['fallback']} | {count['pixel_difference']} |")
    assert len(rows)==12 and len(validators)==14
    assert len(allmarks)==24
    extras=[]
    for path in sorted((out/'chrome').glob('extra-*/status.json')):
        status=read(path)
        assert digest(status['source'])==status['sha256']
        counts=Counter()
        for mode in ('ltr','ttb'):
            data=read(path.with_name(mode+'.json'))
            assert sum(p['count'] for p in data['pages'])==status['cases']
            counts.update(i['kind'] for i in data['issues'])
        extras.append(dict(file=status['source'],cases_per_direction=status['cases'],issues=dict(counts)))
        if counts['fallback']:issues.append(status['source'])
    assert len(extras)==4
    demo=[r for k,r in validators.items() if k.startswith('YanxuTest')]
    assert len(demo)==2 and all(x['fontbakery']['result'].get('FAIL',0)==0 and x['ots']['exit']==0 for x in demo)
    proof=read(out/'specimens/fonts.json')
    assert len(proof['records'])==14
    books=[]
    for book in read('stage5/books/validation.json')['records']:
        assert digest(book['file'])==digest(book['kobo_copy'])==book['sha256']
        books.append(dict(file=book['file'],kobo_copy=book['kobo_copy'],sha256=book['sha256']))
    save(out/'device-inputs.json',dict(books=books,card='stage5/books/DEVICE-CARD.md',hardware_acceptance='pending'))
    code=int(bool(issues))
    save(out/'acceptance.json',dict(exit=code,issues=issues,matrix=work,extra_fonts=extras,
                                    chrome=proof['browser'],tone_marks_ink_in_large_cells=sum(x['solo_has_ink'] for x in allmarks)))
    header=['# 岩序黑體 · 本機候選 RC1','',f'全量候選 {len(rows)} 檔。完整矩陣實際退出碼 {code}。逐檔來源、原始／候選 bytes、SHA-256、內嵌版號與座標收錄於 [manifest.json](manifest.json)。','',
            '| 候選檔（款式－輪廓來源－容器） | bytes | HB 成形比對 | Chrome 字格 | HB 問題 | 意外回退 | 像素差異字格 |',
            '|---|---:|---:|---:|---:|---:|---:|']
    text=(Path(__file__).with_name('notes.md')).read_text()
    (ROOT/'README.md').write_text('\n'.join(header+summary)+'\n\n'+text)
    print(f'12 full candidates, {sum(x["hb_case_pairs"] for x in work):,} shaping pairs, {sum(x["chrome_tiles"] for x in work):,} actual candidate tiles. Exit {code}.')
    return code


if __name__=='__main__':raise SystemExit(main())
