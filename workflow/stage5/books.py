"""Write deterministic EPUB 3 samples, validate embedded bytes, spine and direction."""
import hashlib
from html import escape
import json
from pathlib import Path
import shutil
import subprocess
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED, ZIP_STORED
from visual import OUT, SAMPLE

ROOT=OUT/'books'
LICENSE=Path('licenses/LICENSE.md').read_text()
PAGES=['開卷：臺北的清晨','校樣：注音與標點','末章：翻頁定位']
NS='http://www.idpf.org/2007/opf'


def xhtml(title,body):
    return f'''<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="zh-TW" xml:lang="zh-TW"><head><title>{title}</title><link rel="stylesheet" href="style.css" type="text/css"/></head><body>{body}</body></html>'''


def sample(fmt,mode):
    vertical=mode=='vertical'
    direction='rtl' if vertical else 'ltr'
    name='Yanxu-Test-'+mode+'-'+fmt
    title='岩序黑體測試樣書 · '+('直排' if vertical else '橫排')+' · '+fmt
    css='html{writing-mode:'+('vertical-rl' if vertical else 'horizontal-tb')+'}body{line-height:1.75;line-break:strict;margin:1em}.digits{text-combine-upright:all}rt{font-size:50%}'
    files={}
    if fmt!='control':
        font='YanxuBookTestN-Regular.'+fmt
        files[font]=((ROOT/'fonts'/font).read_bytes(),'font/'+fmt)
        css+='@font-face{font-family:YanxuTest;src:url('+font+');font-weight:400}body{font-family:YanxuTest,serif;font-weight:400}'
    files['style.css']=(css,'text/css')
    for i,chapter in enumerate(PAGES,1):
        text=f'<h1>{chapter}</h1><p>測試用合成內文，第 {i} 章。</p>'
        text+=''.join(f'<p>第 {j} 段。{SAMPLE}甲乙丙「丁戊」己庚辛，壬癸。讀到這裡，請記下斷行與頁末。</p>' for j in range(1,9))
        files[f'part{i}.xhtml']=(xhtml(chapter,text),'application/xhtml+xml')
    files['license.xhtml']=(xhtml('授權與來源','<h1>測試樣書的字型來源</h1><p>上游 commit 00274ad1962268eb06743ba956e051d1345a0688。嵌字版使用岩序黑體 N 樣書專用靜態字型；座標 400／100／0。</p><pre>'+escape(LICENSE)+'</pre>'),'application/xhtml+xml')
    links=''.join(f'<li><a href="part{i}.xhtml">{s}</a></li>' for i,s in enumerate(PAGES,1))
    files['nav.xhtml']=(xhtml('目錄',f'<nav epub:type="toc"><h1>測試樣書目錄</h1><ol>{links}<li><a href="license.xhtml">授權</a></li></ol></nav>'),'application/xhtml+xml')
    manifest=''
    for file,(_,media) in files.items():
        prop=' properties="nav"' if file=='nav.xhtml' else ''
        manifest+=f'<item id="{file.split(".")[0]}" href="{file}" media-type="{media}"{prop}/>'
    spine=''.join(f'<itemref idref="part{i}"/>' for i in range(1,4))+'<itemref idref="license" linear="no"/>'
    opf=f'''<package xmlns="{NS}" version="3.0" unique-identifier="uid" xml:lang="zh-TW"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">urn:yanxu:test:{name}</dc:identifier><dc:title>{title}</dc:title><dc:language>zh-TW</dc:language><meta property="dcterms:modified">2026-11-30T00:00:00Z</meta></metadata><manifest>{manifest}</manifest><spine page-progression-direction="{direction}">{spine}</spine></package>'''
    container='<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0"><rootfiles><rootfile full-path="EPUB/book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>'
    book=ROOT/(name+'.epub')
    with ZipFile(book,'w') as z:
        entries={'mimetype':'application/epub+zip','META-INF/container.xml':container,'EPUB/book.opf':opf}
        entries.update({'EPUB/'+k:v[0] for k,v in files.items()})
        for k,v in entries.items():
            z.writestr(ZipInfo(k,(2026,11,30,0,0,0)),v,compress_type=ZIP_STORED if k=='mimetype' else ZIP_DEFLATED)
    with ZipFile(book) as z:
        assert z.testzip() is None and 'META-INF/encryption.xml' not in z.namelist()
        op=ET.fromstring(z.read('EPUB/book.opf'))
        assert op.find(f'{{{NS}}}spine').get('page-progression-direction')==direction
        embedded=[k for k in z.namelist() if k.endswith(('.ttf','.otf'))]
        assert len(embedded)==int(fmt!='control')
        if embedded:assert z.read(embedded[0])==(ROOT/'fonts'/font).read_bytes()
        text_hash=hashlib.sha256(b''.join(z.read(f'EPUB/part{i}.xhtml') for i in range(1,4))).hexdigest()
    twin=ROOT/(name+'.kepub.epub')
    shutil.copyfile(book,twin)
    digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    assert digest(book)==digest(twin)
    return dict(file=str(book),kobo_copy=str(twin),sha256=digest(book),direction=direction,text_sha256=text_hash,embedded=embedded)


def main():
    ROOT.mkdir(exist_ok=True,parents=True)
    shutil.copyfile('licenses/LICENSE.md',ROOT/'fonts/LICENSE.md')
    records=[sample(fmt,mode) for mode in ('horizontal','vertical') for fmt in ('ttf','otf','control')]
    assert len({r['text_sha256'] for r in records})==1
    local=OUT/'.tools/runtime/jdk4py/java-runtime/bin/java'
    java=str(local) if local.exists() else 'java'
    jar=str(OUT/'.tools/epubcheck-5.4.0/epubcheck.jar')
    version=subprocess.run([java,'-jar',jar,'--version'],capture_output=True,text=True,timeout=60)
    for r in records:
        cmd=[java,'-jar',jar,r['file']]
        proc=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
        r.update(command=cmd,exit=proc.returncode,log=proc.stdout+proc.stderr)
    (ROOT/'validation.json').write_text(json.dumps(dict(checker=version.stdout+version.stderr,records=records),ensure_ascii=False,indent=2))
    if any(r['exit'] for r in records):raise SystemExit('EPUBCheck failed; see books/validation.json')


if __name__=='__main__':main()
