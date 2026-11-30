"""Build full-glyph static reading samples only."""
from pathlib import Path
import sys
import json
import hashlib
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from visual import inputs, OUT


def build(kind):
    row=next(r for r in inputs() if r['source'].endswith(f'N-VF.{kind}'))
    folder=OUT/'books'/'fonts'
    folder.mkdir(parents=True,exist_ok=True)
    with TTFont(row['candidates']['file'],recalcTimestamp=False) as f:
        cmap=f.getBestCmap().copy()
        seq={(cp,vs) for t in f['cmap'].tables if t.format==14 for vs,entries in t.uvsDict.items() for cp,_ in entries}
        glyphs=f['maxp'].numGlyphs
        f.flavor=None
        coords=dict(wght=400,wdth=100,IDSP=0)
        f=instantiateVariableFont(f,coords,inplace=True,downgradeCFF2=kind=='otf',static=True)
        f['OS/2'].fsSelection |= (1 << 6)
        ps='YanxuBookTestN-Regular'
        name=f['name']
        for n in list(name.names):
            if n.nameID in (1,2,3,4,6,16,17,21,22,25):
                name.names.remove(n)
        for lang,family,style in [(0x409,'Yanxu Book Test N','Regular'),(0x404,'岩序黑體樣書測試 N','標準體')]:
            for k,v in {1:family,2:style,3:'YanxuBookTestN-Regular-0.008-'+kind,4:family+' '+style,6:ps}.items():
                name.setName(v,k,3,1,lang)
        # Static specimens use plain name records; remove now-unused variable style metadata.
        if 'STAT' in f: del f['STAT']
        if 'CFF ' in f:
            cff=f['CFF '].cff
            cff.fontNames[0]=ps
            top=cff.topDictIndex[0]
            top.FullName='Yanxu Book Test N Regular'
            top.FamilyName='Yanxu Book Test N'
            for i,fd in enumerate(getattr(top,'FDArray',[])):
                fd.FontName=f'YanxuBookTestN-FD{i}'
        target=folder/('YanxuBookTestN-Regular.'+kind)
        f.save(target)
    with TTFont(target,lazy=True) as f:
        uv={(cp,vs) for t in f['cmap'].tables if t.format==14 for vs,entries in t.uvsDict.items() for cp,_ in entries}
        assert 'fvar' not in f and 'gvar' not in f and 'CFF2' not in f
        assert f['maxp'].numGlyphs==glyphs and set(f.getBestCmap())==set(cmap) and uv==seq
        rec=dict(source=row['candidates']['file'],file=str(target),coordinates=coords,glyphs=glyphs,
                 codepoints=len(cmap),uvs=len(seq),outline='CFF' if kind=='otf' else 'glyf',
                 sha256=hashlib.sha256(target.read_bytes()).hexdigest())
        (folder/(kind+'.json')).write_text(json.dumps(rec,indent=2))


if __name__=='__main__':
    build(sys.argv[1])
