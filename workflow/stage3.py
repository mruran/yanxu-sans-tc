#!/usr/bin/env python3
"""Build and verify full-coverage WOFF2 files from the pinned desktop fonts."""
import argparse
import hashlib
import json
import os
import shutil
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.ttLib.woff2 import WOFF2FlavorData, decompress

from validate import browser_test, save, validate
from stage3_report import report


def digest(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def rename(font: TTFont, variant: str) -> None:
    names = font['name']
    family = 'Yanxu Sans TC ' + variant
    prefix = 'YanxuSansTC' + variant
    ps = prefix + '-Regular'
    old_ps = names.getDebugName(6)
    uid = names.getDebugName(3).replace(old_ps, ps)
    fvar = font['fvar']
    defaults = {axis.axisTag: axis.defaultValue for axis in fvar.axes}
    default_ids = {i.postscriptNameID for i in fvar.instances if i.coordinates == defaults}
    instance_ids = {i.postscriptNameID for i in fvar.instances}
    for n in names.names:
        if n.nameID in instance_ids:
            text = n.toUnicode().replace('ZevHeiTC-' + variant, prefix)
            n.string = (ps if n.nameID in default_ids else text).encode(n.getEncoding())
    for key, value in {1:family, 3:uid, 4:family+' Regular', 6:ps}.items():
        names.setName(value, key, 3, 1, 0x409)
    for key, value in {1:'岩序黑體 '+variant, 2:'標準體', 4:'岩序黑體 '+variant+' 標準體'}.items():
        names.setName(value, key, 3, 1, 0x404)


def build(job: tuple, modes: tuple[str, ...] = ('packaging','candidates')) -> dict:
    source, expected, root, variant, kind = job
    if digest(source) != expected['sha256']:
        raise ValueError(f'Baseline hash mismatch: {source}')
    result = dict(source=str(source), sha256=expected['sha256'], bytes=source.stat().st_size,
                  glyphs=expected['glyphs'], codepoints=expected['codepoints'], uvs=len(expected['uvs']))
    for mode in modes:
        renamed = mode == 'candidates'
        stem = 'YanxuSansTC'+variant if renamed else source.stem
        dest = root / mode / kind / (stem+'.woff2')
        dest.parent.mkdir(exist_ok=True,parents=True)
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            pending = Path(tmp)/dest.name
            with TTFont(source,lazy=True,recalcTimestamp=False,recalcBBoxes=False) as font:
                if renamed:
                    rename(font, variant)
                expected_name = font.getTableData('name')
                font.flavor = 'woff2'
                # Preserve glyf and loca byte-for-byte as well as CFF2 and gvar.
                font.flavorData = WOFF2FlavorData(transformedTables=set())
                font.save(pending,reorderTables=False)
            with TTFont(source,lazy=True) as original, TTFont(pending,lazy=True) as candidate:
                tags = sorted(original.reader.keys())
                if set(tags) != set(candidate.reader.keys()) or candidate.flavor != 'woff2':
                    raise ValueError(f'Table inventory or flavor mismatch: {dest}')
                for tag in tags:
                    a = original.getTableData(tag)
                    b = candidate.getTableData(tag)
                    if tag == 'name':
                        a = expected_name
                    if tag == 'head':
                        # Only whole-font checksum and the WOFF2 lossless flag may differ.
                        a = a[:8]+bytes(4)+a[12:16]+(int.from_bytes(a[16:18],'big')|2048).to_bytes(2,'big')+a[18:]
                        b = b[:8]+bytes(4)+b[12:16]+(int.from_bytes(b[16:18],'big')|2048).to_bytes(2,'big')+b[18:]
                    if a != b:
                        raise ValueError(f'Table mismatch: {dest} {tag}')
            size = pending.stat().st_size
            result[mode] = dict(file=str(dest),sha256=digest(pending),bytes=size,
                                reduction_percent=100*(1-size/result['bytes']),verified_tables=tags)
            os.replace(pending,dest)
    return result


def check(root: Path, rows: list[dict], channel: str, modes: tuple[str, ...] = ('packaging','candidates')) -> None:
    for mode in modes:
        out = root/'evidence'/mode
        validate(root/mode,out)
        browser_test(root/mode,out,channel)
        # FontBakery accepts sfnt inputs. Reconstruct them from the tested WOFF2.
        scratch = root/'decoded'/mode
        for row in rows:
            source = Path(row['source'])
            target = scratch/source.parent.name/source.name
            target.parent.mkdir(exist_ok=True,parents=True)
            decompress(row[mode]['file'],target)
        validate(scratch,out/'decoded')
        for row in rows:
            name = Path(row['source']).name
            original = Path('baseline/fontbakery')/(name+'.json')
            tested = out/'decoded/fontbakery'/(name+'.json')
            def findings(path: Path) -> dict:
                data = json.loads(path.read_text())
                return {r['key'][1]:[r['result'],[log['message'] for log in r['logs']
                        if log['status'] in ('FAIL','WARN','ERROR','FATAL')]]
                        for s in data['sections'] for r in s['checks']}
            before, after = findings(original), findings(tested)
            row[mode]['fontbakery_changes'] = {key:[before.get(key),after.get(key)]
                for key in sorted(before.keys()|after.keys()) if before.get(key)!=after.get(key)}
        if any(r['exit'] for r in json.loads((out/'ots.json').read_text())):
            raise ValueError(f'OTS failed: {mode}')
        if any(r.get('status')!='loaded' or not r.get('registered')
               for r in json.loads((out/'browser.json').read_text())['files']):
            raise ValueError(f'Browser load failed: {mode}')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=Path('stage3'))
    parser.add_argument('--channel',default='chrome')
    args = parser.parse_args()
    root = args.output
    root.mkdir(parents=True,exist_ok=True)
    hashes = {r['path']:r for r in json.loads(Path('baseline/files.json').read_text())}
    jobs = []
    for kind in ('OTF','TTF'):
        for variant in ('N','F'):
            source = Path('inputs')/('VAR_'+kind)/f'ZevHeiTC-{variant}-VF.{kind.lower()}'
            jobs.append((source,hashes[str(source)],root,variant,kind))
    with ThreadPoolExecutor(max_workers=2) as pool:
        rows = list(pool.map(build,jobs))
    save(root/'results.json',rows)
    for mode in ('packaging','candidates'):
        shutil.copyfile('licenses/LICENSE.md',root/mode/'LICENSE.md')
    check(root,rows,args.channel)
    save(root/'results.json',rows)
    report(root)


if __name__ == '__main__':
    main()
