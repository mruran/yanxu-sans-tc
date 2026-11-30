"""Record OTS and OpenType profile diagnostics for the four stage-only fonts."""
import os
import json
from pathlib import Path
import subprocess
from fontTools.ttLib.woff2 import decompress
import ots
from visual import OUT


def main():
    folder=OUT/'font-checks'
    folder.mkdir(parents=True,exist_ok=True)
    logs=[]
    for f in sorted((OUT/'books/fonts').glob('*.?tf'))+sorted((OUT/'preview').glob('*.woff2')):
        sfnt=f
        if f.suffix=='.woff2':
            sfnt=folder/(f.stem+'.ttf')
            decompress(f,sfnt)
        for cmd in [[ots.OTS_SANITIZE,str(f),os.devnull],['.venv/bin/fontbakery','check-opentype','--skip-network','--no-colors','--json',str(folder/(f.name+'.json')),str(sfnt)]]:
            result=subprocess.run(cmd,text=True,capture_output=True,timeout=900)
            log=folder/(f.name+('.ots.log' if cmd[0]==ots.OTS_SANITIZE else '.fontbakery.log'))
            log.write_text((result.stdout+result.stderr).replace(str(Path.cwd())+'/',''))
            if cmd[0]==ots.OTS_SANITIZE:cmd[0]='ots-sanitize'
            logs.append(dict(cmd=cmd,exit=result.returncode,log=str(log)))
    (folder/'runs.json').write_text(json.dumps(logs,indent=2))


if __name__=='__main__':main()
