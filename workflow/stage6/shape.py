"""Run and checkpoint one exhaustive HarfBuzz comparison per container."""
import subprocess
from concurrent.futures import ThreadPoolExecutor
from build import ROOT,CACHE,read,save,digest
from pathlib import Path


def main():
    prefix=subprocess.check_output(['brew','--prefix','harfbuzz'],text=True).strip()
    exe=CACHE/'shape'
    code=Path(__file__).with_name('shape.c')
    subprocess.run(['cc','-O2','-Wall','-Wextra','-std=c11','-I'+prefix+'/include/harfbuzz',str(code),
                    '-L'+prefix+'/lib','-lharfbuzz','-o',exe],check=True)
    out=ROOT/'evidence/harfbuzz'
    out.mkdir(exist_ok=True,parents=True)
    def run(r):
        stem=r['id']
        cmd=[str(exe),r['source'],r['sfnt'],str(CACHE/(r['group']+'.txt'))]
        result=subprocess.run(cmd,text=True,capture_output=True,timeout=1200)
        (out/(stem+'.csv')).write_text(result.stdout)
        (out/(stem+'.issues.txt')).write_text(result.stderr)
        save(out/(stem+'.json'),dict(command=cmd,sha256=r['sha256'],decoded_sha256=digest(r['sfnt']),exit=result.returncode))
        return result.returncode
    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses=list(pool.map(run,read(ROOT/'manifest.json')['fonts']))
    return max(statuses)


if __name__=='__main__':raise SystemExit(main())
