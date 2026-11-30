"""Audit evidence coverage and summarize the local acceptance run."""
from pathlib import Path
from importlib.metadata import version
import hashlib
import json
from visual import inputs,OUT


def read(rel):
    return json.loads((OUT/rel).read_text())


def main():
    inputs()
    visual=read('visual/evidence.json')
    books=read('books/validation.json')['records']
    rendered=read('books/render.json')['results']
    preview=read('preview-tests.json')
    if len(visual['results'])!=24 or len(books)!=6 or len(rendered)!=6 or len(preview)!=2:
        raise ValueError('Incomplete evidence coverage')
    for row in visual['results']:
        assert row['paired_rectangles_equal'] and (OUT/'visual'/row['file']).is_file()
    for row in books:
        assert row['exit']==0 and '0 errors / 0 warnings' in row['log']
        for tag in ('file','kobo_copy'):
            assert hashlib.sha256(Path(row[tag]).read_bytes()).hexdigest()==row['sha256']
    assert {r['file'] for r in rendered}=={Path(r['file']).name for r in books}
    reports=[]
    for r in read('font-checks/runs.json'):
        if r['cmd'][0]=='ots-sanitize':
            assert r['exit']==0
        else:
            result=json.loads(Path(r['cmd'][-2]).read_text())['result']
            reports.append([Path(r['cmd'][-2]).name,result.get('FAIL',0),result.get('WARN',0),r['exit']])
    assert len(reports)==4
    data=dict(local_exit=0,input_sha256_rechecked=8,unverified=['Shawn visual sign-off','Kobo USB','mooInk USB','other browsers'],
              versions={pkg:version(pkg) for pkg in ('playwright','fonttools','opentype-sanitizer','fontbakery','brotli')},
              files={p.relative_to(OUT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in
                     sorted([*(OUT/'visual').glob('*.png'),*(OUT/'preview').glob('*.woff2'),*(OUT/'books/fonts').glob('*.?tf')])},
              fontbakery=reports)
    (OUT/'acceptance.json').write_text(json.dumps(data,indent=2)+'\n')


if __name__=='__main__':main()
