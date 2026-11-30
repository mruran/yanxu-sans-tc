"""Verify name references, attribution, subset-only edits and version policy."""
import subprocess
from pathlib import Path
from fontTools.ttLib import TTFont
from build import ROOT,read,save,digest,PIN


def main():
    manifest=read(ROOT/'manifest.json')
    refs=[]
    for row in manifest['fonts']:
        p=row['file']
        with TTFont(p,lazy=True) as f,TTFont(row['source'],lazy=True) as a:
            v=f['fvar'];stat=f['STAT'].table
            ids={x.axisNameID for x in v.axes}|{x.subfamilyNameID for x in v.instances}
            ids.update(x.postscriptNameID for x in v.instances if x.postscriptNameID!=65535)
            ids.update(x.AxisNameID for x in stat.DesignAxisRecord.Axis)
            ids.update(x.ValueNameID for x in stat.AxisValueArray.AxisValue)
            ids.add(stat.ElidedFallbackNameID)
            labels={str(i):f['name'].getDebugName(i) for i in sorted(ids)}
            assert all(labels.values())
            def legal(font):
                return {(x.platformID,x.platEncID,x.langID,x.nameID):x.toUnicode() for x in font['name'].names if x.nameID in (0,7,8,9,10,11,12,13,14)}
            assert legal(f)==legal(a)
            refs.append(dict(id=row['id'],references=labels,legal_records_equal=True))
    demos=[]
    for p in sorted((ROOT/'preview').glob('*.woff2')):
        src=Path('stage5/preview')/p.name
        assert digest(src)==read('stage5/acceptance.json')['files']['preview/'+p.name]
        with TTFont(src,lazy=True) as a, TTFont(p,lazy=True) as b:
            changed=[k for k in a.reader.keys() if a.getTableData(k)!=b.getTableData(k)]
            assert set(changed)=={'head','name','fvar','OS/2'}
            def inst(f):
                return [(x.coordinates,x.postscriptNameID,f['name'].getDebugName(x.subfamilyNameID)) for x in f['fvar'].instances]
            before,after=inst(a),inst(b)
            edits=[(x,y) for x,y in zip(before,after,strict=True) if x!=y]
            assert len(edits)==1 and edits[0][0][:2]==edits[0][1][:2] and edits[0][1][2]=='Regular'
            demos.append(dict(file=str(p),sha256=digest(p),original_sha256=digest(src),changed_tables=changed,
                              old_flags=a['OS/2'].fsSelection,new_flags=b['OS/2'].fsSelection,instance_edit=edits))
    save(ROOT/'evidence/name-refs.json',refs)
    save(ROOT/'evidence/demo-fix.json',demos)
    details={'upstream':PIN,'original_license':manifest['license_blob'],'node':subprocess.check_output(['node','--version'],text=True).strip(),
             'compiler':subprocess.check_output(['cc','--version'],text=True).splitlines()[0]}
    save(ROOT/'evidence/toolchain.json',details)


if __name__=='__main__':main()
