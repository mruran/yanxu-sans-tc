#!/usr/bin/env python3
import argparse
import base64
import json
import os
import platform
import subprocess
from importlib.metadata import version
from pathlib import Path

import ots
from playwright.sync_api import sync_playwright


def save(path: Path, data: object) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')


def validate(source: Path, output: Path) -> None:
    fonts = sorted(p for p in source.rglob('*') if p.suffix in {'.ttf','.otf','.woff2'})
    reports = output / 'fontbakery'
    reports.mkdir(parents=True, exist_ok=True)
    versions = {pkg: version(pkg) for pkg in ('fontbakery','fonttools','opentype-sanitizer','playwright','brotli')}
    versions.update(python=platform.python_version(), os=platform.platform(),
                    ots=subprocess.check_output([ots.OTS_SANITIZE,'--version'], text=True).strip())
    save(output/'versions.json',versions)
    logs = []
    for path in fonts:
        run = subprocess.run([ots.OTS_SANITIZE,str(path),os.devnull], capture_output=True, text=True, timeout=180)
        logs.append(dict(command=['ots-sanitize',str(path),os.devnull],exit=run.returncode,
                         stdout=run.stdout,stderr=run.stderr))
    save(output/'ots.json',logs)
    runs = []
    for path in (p for p in fonts if p.suffix != '.woff2'):
        report = reports / (path.name+'.json')
        cmd = ['fontbakery','check-opentype','--skip-network','--no-colors','--json',str(report),str(path)]
        run = subprocess.run(cmd,text=True,capture_output=True,timeout=1200)
        # Remove the environment prefix from diagnostic messages.
        log = reports / (path.name+'.log')
        log.write_text((run.stdout+run.stderr).replace(str(Path.cwd())+'/', ''))
        runs.append(dict(command=cmd,exit=run.returncode,log=str(log)))
        save(output/'fontbakery.json',runs)


def browser_test(source: Path, output: Path, channel: str) -> None:
    results = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=channel)
        page = browser.new_page()
        for path in sorted(source.rglob('*.woff2')):
            data = base64.b64encode(path.read_bytes()).decode('ascii')
            result = page.evaluate("""async data => {
                const bytes = Uint8Array.from(atob(data), c => c.charCodeAt(0));
                const face = new FontFace('BaselineProbe', bytes);
                try {
                    await face.load();
                    document.fonts.add(face);
                    return {status: face.status, registered: document.fonts.has(face)};
                } catch (error) {
                    return {status: face.status, error: String(error)};
                } finally {
                    document.fonts.delete(face);
                }
            }""",data)
            results.append(dict(path=str(path),**result))
        save(output/'browser.json',dict(channel=channel,version=browser.version,files=results))
        browser.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('step', choices=['validators','browser'])
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--channel',default='chrome')
    args = parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    if args.step == 'browser':
        browser_test(args.source,args.output,args.channel)
    else:
        validate(args.source,args.output)
