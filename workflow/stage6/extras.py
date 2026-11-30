"""Directly rasterize the stage-only book fonts and corrected demo subsets as well."""
from pathlib import Path
import socket
import unicodedata
from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright
from atlas import scan
from build import ROOT,save


def main():
    paths=sorted(Path('stage5/books/fonts').glob('*.?tf'))+sorted((ROOT/'preview').glob('*.woff2'))
    with sync_playwright() as pw:
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        browser=pw.chromium.launch(channel='chrome',args=[f'--remote-debugging-port={port}','--remote-debugging-address=127.0.0.1'])
        for path in paths:
            ident='extra-'+path.name
            with TTFont(path,lazy=True) as f:
                cps=sorted({cp for t in f['cmap'].tables if t.isUnicode() and t.format!=14 for cp in t.cmap})
                uvs=sorted({(cp,vs) for t in f['cmap'].tables if t.format==14 for vs,items in t.uvsDict.items() for cp,_ in items})
                ps=f['name'].getDebugName(6)
            cases=[[c,0,unicodedata.category(chr(c))] for c in cps]+[[c,v,'UVS'] for c,v in uvs]
            save(ROOT/'evidence'/(ident+'-cases.json'),cases)
            scan(browser,port,{'group':ident},str(path),ident,False,standalone=True,
                 explicit_ps=ps,weight=200 if path.suffix=='.woff2' else 400)
        browser.close()


if __name__=='__main__':main()
