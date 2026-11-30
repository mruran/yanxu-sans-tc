"""Generate an offline-capable static site for a relative project URL."""
import json
import shutil
from pathlib import Path
from fontTools import subset
from fontTools.ttLib import TTFont
from visual import inputs,OUT
TEXT='「臺灣的字」第12期（Taipei），鬱鬱蔥蔥。\n〈筆畫與標點〉：字ㄗˋ、\ufe00英數 AV 3.5%，回退🦦。'


def main():
    site=OUT/'preview'
    site.mkdir(exist_ok=True,parents=True)
    data={}
    for r in inputs():
        src=Path(r['source'])
        if src.suffix!='.ttf':continue
        v=src.name.split('-')[1]
        dest=site/f'YanxuTest-{v}.woff2'
        opts=subset.Options()
        opts.recalc_average_width=True
        opts.name_IDs=['*']
        opts.name_languages=['*']
        opts.layout_features=['*']
        with TTFont(r['candidates']['file'],recalcTimestamp=False) as f:
            sub=subset.Subsetter(options=opts)
            sub.populate(text=TEXT)
            sub.subset(f)
            f.save(dest)
        with TTFont(dest,lazy=True) as f:
            names=f['name']
            data[v]=dict(file=dest.name,axes={a.axisTag:[a.minValue,a.defaultValue,a.maxValue] for a in f['fvar'].axes},
                         cps=sorted({c for t in f['cmap'].tables if t.isUnicode() and t.format!=14 for c in t.cmap}),
                         uvs=sorted([c,s] for t in f['cmap'].tables if t.format==14 for s,items in t.uvsDict.items() for c,_ in items),
                         family=[names.getName(1,3,1,lang).toUnicode() for lang in (0x409,0x404)])
    if data['N']['axes']!=data['F']['axes']:raise ValueError('N/F axis limits differ')
    (site/'data.js').write_text('const specimen='+json.dumps(dict(text=TEXT,fonts=data),ensure_ascii=False)+';\n')
    shutil.copyfile('licenses/LICENSE.md',site/'LICENSE.md')
    for name in ('index.html','preview.js'):
        shutil.copyfile(Path(__file__).with_name(name),site/name)


if __name__=='__main__':main()
