"""Prepare local full-coverage candidate containers and byte-level evidence."""
import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from fontTools.ttLib import TTFont

ROOT=Path('stage6')
CACHE=ROOT/'.work'
PIN='00274ad1962268eb06743ba956e051d1345a0688'
LICENSE='2d1c972d2367704633c7f0b675bcf8dd58e01669'


def read(path):
    return json.loads(Path(path).read_text())


def save(path,obj):
    path=Path(path)
    path.parent.mkdir(exist_ok=True,parents=True)
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=1)+'\n')
    tmp.replace(path)


def digest(path):
    with open(path,'rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def table_bytes(f,t):
    data=f.getTableData(t)
    if t=='head':
        return data[:8]+bytes(4)+data[12:16]+(int.from_bytes(data[16:18],'big')|2048).to_bytes(2,'big')+data[18:]
    return data


def main():
    CACHE.mkdir(parents=True,exist_ok=True)
    pack=ROOT/'candidates'
    pack.mkdir(exist_ok=True)
    git=lambda *args:subprocess.check_output(['git','-C','inputs',*args]).decode().strip()
    assert git('rev-parse','HEAD')==PIN and git('rev-parse','HEAD:LICENSE.md')==LICENSE
    lic=Path('licenses/LICENSE.md').read_bytes()
    assert lic==subprocess.check_output(['git','-C','inputs','show','HEAD:LICENSE.md'])
    shutil.copyfile('licenses/LICENSE.md',pack/'LICENSE.md')
    rows=[]
    names=[]
    from unicodedata import category
    for row in read('stage3/results.json'):
        src=Path(row['source'])
        cand=Path(row['candidates']['file'])
        assert digest(src)==row['sha256'] and digest(cand)==row['candidates']['sha256']
        group=src.stem.split('-')[1]+'-'+src.suffix[1:]
        folder=pack/src.suffix[1:].upper()
        folder.mkdir(exist_ok=True)
        desktop=folder/(cand.stem+src.suffix)
        with TTFont(cand,lazy=True,recalcTimestamp=False,recalcBBoxes=False) as font:
            font.flavor=None
            font.save(desktop,reorderTables=False)
        woff=desktop.with_suffix('.woff')
        with TTFont(desktop,lazy=True,recalcTimestamp=False,recalcBBoxes=False) as font:
            font.flavor='woff'
            font.save(woff,reorderTables=False)
        web=desktop.with_suffix('.woff2')
        shutil.copyfile(cand,web)
        with TTFont(src,lazy=True) as original,TTFont(cand,lazy=True) as selected:
            cps=sorted({c for t in original['cmap'].tables if t.isUnicode() and t.format!=14 for c in t.cmap})
            uvs=sorted({(cp,vs) for t in original['cmap'].tables if t.format==14 for vs,items in t.uvsDict.items() for cp,_ in items})
            assert len(cps)==46847 and len(uvs)==38
            # One logical sample per mapped codepoint or variation sequence.
            cases=[[cp,0,category(chr(cp))] for cp in cps]+[[cp,vs,'UVS'] for cp,vs in uvs]
            save(ROOT/'evidence'/(group+'-cases.json'),cases)
            (CACHE/(group+'.txt')).write_text(''.join(f'{c} {s}\n' for c,s,_ in cases))
            axes={a.axisTag:[a.minValue,a.defaultValue,a.maxValue] for a in original['fvar'].axes}
            assert axes=={'wght':[200,200,900],'wdth':[75,100,125],'IDSP':[0,0,500]}
            def namemap(f):
                return {f'{n.platformID}/{n.platEncID}/{n.langID}/{n.nameID}':n.toUnicode() for n in f['name'].names}
            before,after=namemap(original),namemap(selected)
            ids={0,1,2,3,4,6,13,14,16,17,25}
            locales={k.rsplit('/',1)[0] for k in before.keys()|after.keys()}
            names.append(dict(group=group,records=[dict(key=k,old=before.get(k,'原無'),new=after.get(k,'現無'))
                      for k in sorted(f'{loc}/{i}' for loc in locales for i in ids)],
                      instance_names=[dict(coordinates=i.coordinates,style=selected['name'].getDebugName(i.subfamilyNameID),
                                      ps=selected['name'].getDebugName(i.postscriptNameID)) for i in selected['fvar'].instances]))
            for p in (desktop,web,woff):
                ident=group+'-'+p.suffix[1:]
                with TTFont(p,lazy=True,recalcTimestamp=False,recalcBBoxes=False) as f:
                    assert set(original.reader.keys())==set(f.reader.keys()) and f.getGlyphOrder()==original.getGlyphOrder()
                    for t in f.reader.keys():
                        ref=selected if t=='name' else original
                        if table_bytes(f,t)!=table_bytes(ref,t):raise ValueError((p,t))
                    decoded=p
                    if f.flavor:
                        decoded=CACHE/(ident+src.suffix)
                        f.flavor=None
                        f.save(decoded,reorderTables=False)
                    rows.append(dict(id=ident,group=group,file=str(p),source=str(src),sha256=digest(p),bytes=p.stat().st_size,
                              sfnt=str(decoded),source_sha256=row['sha256'],source_bytes=src.stat().st_size,glyphs=f['maxp'].numGlyphs,
                              axes=axes,instances=len(f['fvar'].instances),revision=f['head'].fontRevision,
                              version=f['name'].getDebugName(5),cmap=len(cps),uvs=len(uvs)))
    save(ROOT/'manifest.json',dict(commit=PIN,license_blob=LICENSE,license_sha256=hashlib.sha256(lic).hexdigest(),
         local_revision='rc1',fonts=rows))
    save(ROOT/'evidence/names.json',names)


if __name__=='__main__':main()
