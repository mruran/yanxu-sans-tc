#!/usr/bin/env python3
"""Verify evidence coverage against the pinned Git tree."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path


def verify(source: Path, output: Path) -> None:
    def read(name: str):
        return json.loads((output / name).read_text())

    ref = '00274ad1962268eb06743ba956e051d1345a0688'
    tree = subprocess.check_output(['git','-C',str(source),'ls-tree','-r','--name-only',ref], text=True)
    expected = {str(source / p) for p in tree.splitlines() if Path(p).suffix in {'.otf','.ttf','.woff2'}}
    web = {p for p in expected if p.endswith('.woff2')}
    files = read('files.json')
    catalog = read('metadata.json')
    ots = read('ots.json')
    browser = read('browser.json')['files']
    bakery = read('fontbakery.json')
    for label, actual, target in [
        ('inventory',[r['path'] for r in files],expected),
        ('OTS',[r['command'][1] for r in ots],expected),
        ('browser',[r['path'] for r in browser],web),
        ('FontBakery',[r['command'][-1] for r in bakery],expected-web),
    ]:
        if set(actual) != target or len(actual) != len(target):
            raise ValueError(f'Incomplete or duplicated {label} evidence')
    for row in files:
        with Path(row['path']).open('rb') as stream:
            if hashlib.file_digest(stream,'sha256').hexdigest() != row['sha256']:
                raise ValueError(row['path'])
        if row['metadata'] not in catalog:
            raise ValueError('Missing metadata for '+row['path'])
    for run in bakery:
        report = json.loads(Path(run['command'][-2]).read_text())
        if report['result'].get('(not finished)',0) or not report['sections']:
            raise ValueError('Incomplete FontBakery report')
    print(f'Verified {len(files)} file hashes and evidence coverage for {len(ots)} OTS, '
          f'{len(browser)} browser, {len(bakery)} FontBakery runs.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    verify(args.source,args.output)
