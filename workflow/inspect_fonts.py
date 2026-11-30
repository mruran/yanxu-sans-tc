#!/usr/bin/env python3
import argparse
import hashlib
import io
import json
from pathlib import Path
from itertools import groupby

from fontTools.ttLib import TTFont


def ranges(values: set[int]) -> list[list[int]]:
    return [[group[0], group[-1]] for _, items in groupby(
        enumerate(sorted(values)), key=lambda item: item[1] - item[0])
        if (group := [value for _, value in items])]


def inspect(path: Path, catalog: dict) -> tuple[dict, set, set]:
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    with TTFont(path, lazy=True) as font:
        codepoints, sequences = set(), set()
        for table in font['cmap'].tables:
            if table.format == 14:
                sequences.update((cp, selector) for selector, entries in table.uvsDict.items()
                                 for cp, _ in entries)
            elif table.isUnicode():
                codepoints.update(table.cmap)
        fvar = font['fvar']
        axes = {a.axisTag: [a.minValue, a.defaultValue, a.maxValue] for a in fvar.axes}
        stat = io.StringIO()
        if 'STAT' in font:
            font.saveXML(stat, tables=['STAT'], newlinestr='\n')
        details = dict(
            axes=axes, instances=[dict(name=font['name'].getDebugName(i.subfamilyNameID),
                                       nameID=i.subfamilyNameID, coordinates=i.coordinates,
                                       postscriptNameID=i.postscriptNameID) for i in fvar.instances],
            STAT=stat.getvalue() or None,
            features={tag: sorted({r.FeatureTag for r in font[tag].table.FeatureList.FeatureRecord})
                      if tag in font else [] for tag in ('GSUB', 'GPOS')})
        key = hashlib.sha256(json.dumps(details, sort_keys=True).encode()).hexdigest()
        catalog[key] = details
        row = dict(path=str(path), bytes=path.stat().st_size, sha256=digest,
                   glyphs=font['maxp'].numGlyphs, outline=next(tag for tag in ('CFF2','CFF ','glyf') if tag in font),
                   codepoints=len(codepoints), unicode_ranges=ranges(codepoints),
                   uvs=sorted(sequences), metadata=key)
        return row, codepoints, sequences


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    paths = sorted(p for p in args.source.rglob('*') if p.suffix.lower() in {'.otf','.ttf','.woff2'})
    rows, catalog, groups = [], {}, {}
    for p in paths:
        row, cps, uvs = inspect(p, catalog)
        rows.append(row)
        group = str(p.parent.parent if p.suffix == '.woff2' else p)
        g = groups.setdefault(group, dict(bytes=0, files=0, cps=set(), uvs=set(), axes=set()))
        g['bytes'] += row['bytes']
        g['files'] += 1
        g['cps'].update(cps)
        g['uvs'].update(uvs)
        g['axes'].add(json.dumps(catalog[row['metadata']]['axes'], sort_keys=True))
    comparisons = []
    for stem in ('OTF','TTF'):
        for variant in ('N','F'):
            desktop = str(args.source / f'VAR_{stem}/ZevHeiTC-{variant}-VF.{stem.lower()}')
            web = str(args.source / f'WOFF2_{stem}/woff2/zevheitc_{variant.lower()}')
            a, b = groups[desktop], groups[web]
            item = dict(desktop=desktop, shards=web, files=b['files'], desktop_bytes=a['bytes'],
                        shard_bytes=b['bytes'], missing=ranges(a['cps']-b['cps']),
                        extra=ranges(b['cps']-a['cps']), missing_uvs=sorted(a['uvs']-b['uvs']),
                        extra_uvs=sorted(b['uvs']-a['uvs']), axes_equal=a['axes']==b['axes'])
            if item['axes_equal'] and all(not item[k] for k in ('missing','extra','missing_uvs','extra_uvs')):
                item['upstream_byte_difference'] = b['bytes']-a['bytes']
            comparisons.append(item)
    args.output.mkdir(exist_ok=True, parents=True)
    for name, data in [('files',rows),('metadata',catalog),('comparison',comparisons)]:
        # Keep each file or shared metadata entry on its own line for version control.
        if isinstance(data, dict):
            records = [json.dumps(key) + ': ' + json.dumps(value, ensure_ascii=False)
                       for key, value in sorted(data.items())]
            document = '{\n' + ',\n'.join(records) + '\n}\n'
        else:
            records = [json.dumps(row, ensure_ascii=False) for row in data]
            document = '[\n' + ',\n'.join(records) + '\n]\n'
        (args.output / (name + '.json')).write_text(document)


if __name__ == '__main__':
    main()
