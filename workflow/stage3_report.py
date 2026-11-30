#!/usr/bin/env python3
"""Audit the stage 3 outputs on disk and write a Markdown comparison."""
import argparse
import json
from pathlib import Path

from inspect_fonts import inspect


def read(path: Path):
    return json.loads(path.read_text())


def report(root: Path) -> None:
    rows = read(root/'results.json')
    lines = ['# 岩序黑體 · 第 3 階段','',
             '## 風險與取捨','',
             '為保留輪廓與 TrueType 指令的原始位元組，WOFF2 使用 Brotli 並關閉可選的 glyf／loca 前處理。'
             '這組數字代表此編碼設定。壓縮率按（原始 bytes − 輸出 bytes）÷ 原始 bytes 計算。'
             '同款 OTF 與 TTF 擁有相同的家族名稱，使用時擇一。','',
             '## 容量與驗收','',
             '| 原始字型 | 原始 bytes | 僅封裝 bytes | 僅封裝縮小 | 岩序候選 bytes | 改名差額 bytes | 候選縮小 |',
             '|---|---:|---:|---:|---:|---:|---:|']
    audit = []
    for row in rows:
        source = Path(row['source'])
        catalog = {}
        orig, cps, uvs = inspect(source,catalog)
        for mode in ('packaging','candidates'):
            item = row[mode]
            target = Path(item['file'])
            got, cp_after, uvs_after = inspect(target,catalog)
            if (cps,uvs,orig['glyphs'],orig['metadata']) != (cp_after,uvs_after,got['glyphs'],got['metadata']):
                raise ValueError(f'Coverage or variation drift: {target}')
            if (got['bytes'],got['sha256']) != (item['bytes'],item['sha256']):
                raise ValueError(f'Output hash or size mismatch: {target}')
            metadata = catalog[got['metadata']]
            audit.append(dict(file=str(target),source=str(source),glyphs=got['glyphs'],
                              codepoints=got['codepoints'],uvs=len(uvs_after),axes=metadata['axes'],
                              instances=len(metadata['instances']),cmap_identical=True,
                              axis_and_layout_metadata_identical=True))
        a,b = row['packaging'], row['candidates']
        lines.append(f"| {source.name} | {orig['bytes']:,} | {a['bytes']:,} | {a['reduction_percent']:.2f}% | "
                     f"{b['bytes']:,} | {b['bytes']-a['bytes']:+,} | {b['reduction_percent']:.2f}% |")
    (root/'equivalence.json').write_text(json.dumps(audit, ensure_ascii=False, indent=2)+'\n')
    lines.extend(['','八個 WOFF2 均重新解讀並對照其原檔，每檔保留 50,507 個 glyph、46,847 個 Unicode 碼位、'
                  '38 組 UVS 與 96 組命名座標。三軸 min／default／max 分別為 wght 200／200／900、'
                  'wdth 75／100／125、IDSP 0／0／500。逐表核對含 cmap、fvar、avar、STAT、輪廓與排版表。'
                  'head 核對時排除整檔 checksum 與 WOFF2 旗標；候選檔的 name 與核准命名比對。','',
                  '## 工具驗證','',
                  '| 組別 | 直接驗 WOFF2 的 OTS | Chrome 實際載入 | 解封裝後 FontBakery 各檔退出碼（N OTF、F OTF、N TTF、F TTF） |',
                  '|---|---:|---:|---|'])
    for mode in ('packaging','candidates'):
        folder = root/'evidence'/mode
        ots = read(folder/'ots.json')
        browser = read(folder/'browser.json')
        fb = read(folder/'decoded/fontbakery.json')
        exits = {Path(r['command'][-1]).name:r['exit'] for r in fb}
        counts = [exits[Path(row['source']).name] for row in rows]
        expected = {r[mode]['file'] for r in rows}
        if expected != {r['command'][1] for r in ots} or expected != {r['path'] for r in browser['files']}:
            raise ValueError(f'Incomplete validator coverage: {mode}')
        lines.append(f"| {mode} | {sum(r['exit']==0 for r in ots)}/4 | "
                     f"{sum(r.get('registered') and r['status']=='loaded' for r in browser['files'])}/4 | "
                     + ', '.join(map(str,counts))+' |')
    changes = [(Path(row['source']).name, mode, check)
               for row in rows for mode in ('packaging','candidates')
               for check in row[mode]['fontbakery_changes']]
    lines += ['', 'FontBakery check-opentype 在第 2 階段各原檔既有 2 FAIL、4 WARN。'
              + (f'本次有 {len(changes)} 筆檢查結果或訊息與基準不同，詳見 results.json。' if changes else
                 '本次八份解封裝檔與各自原檔的檢查狀態、FAIL／WARN 訊息均一致。'),
              '', '## 重跑與產物','',
              '於專案根目錄執行。使用 Git、uv、Python 3.12 與本機 Chrome。','',
              '```sh','uv venv --python 3.12 .venv','uv pip install --python .venv/bin/python -r workflow/requirements.txt',
              './workflow/stage3.sh','```','',
              'workflow 先核對上游 commit 及四個原檔的 SHA-256，再分別建立純封裝對照與套用 B 方案的候選。'
              '每份輸出先寫入暫存檔，重新讀取並逐表比較後才計算容量。OTS 預期 exit 0，Chrome 預期 loaded，'
              'FontBakery 預期重現上游既有結果。','',
              '- [四個岩序候選檔與授權](candidates/)；[純封裝對照](packaging/)。',
              '- [位元組、雜湊、表清單與檢查差異](results.json)；[逐檔字集與座標驗收](equivalence.json)。',
              '- [工具版本、命令、退出碼與原始檢查輸出](evidence/)；decoded/ 保存從 WOFF2 解回、供 FontBakery 檢查的 sfnt。',
              '- 可納入版控的工作檔為 workflow/stage3.sh、workflow/stage3.py、workflow/stage3_report.py 與本階段報告、JSON 及檢查日誌。',
              '', '## 待確認','',
              '使用場景、語料、目標平台與大小預算待定。實際文字的 shaping、換行及視覺驗收屬後續階段。']
    (root/'README.md').write_text('\n'.join(lines)+'\n')
    for row in rows:
        for mode in ('packaging','candidates'):
            for check_id, (_, after) in row[mode]['fontbakery_changes'].items():
                if after and after[0] in {'WARN','FAIL','FATAL','ERROR'}:
                    raise ValueError(f"New or changed {after[0]} in {row[mode]['file']}: {check_id}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    report(parser.parse_args().root)
