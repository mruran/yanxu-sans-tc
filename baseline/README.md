# 岩序黑體 · 第 2 階段基準

## 風險與取捨

可變字型的預設座標會影響後續所有比較。桌面版與上游 WOFF2 也可能涵蓋不同字元，因此以二進位資料判定預設值，分別保存各變體、輪廓與封裝的觀測值。此輪名稱決議只記在文件。

## 實測

固定上游 commit `00274ad1962268eb06743ba956e051d1345a0688`。桌面檔各含 50,507 個 glyph、46,847 個 Unicode 碼位、38 組 Unicode variation sequence（UVS）與 96 個 named instances。四個桌面檔的 STAT 各有 3 個設計軸與 19 筆 AxisValue，另有 38 個 GSUB 與 8 個 GPOS feature tags。[上游快照](https://github.com/chiron-fonts/zev-hei-tc/tree/00274ad1962268eb06743ba956e051d1345a0688)

| 三軸實讀 | min | default | max |
|---|---:|---:|---:|
| wght 字重 | 200 | 200 | 900 |
| wdth 字寬 | 75 | 100 | 125 |
| IDSP 表意文字字距 | 0 | 0 | 500 |

四個桌面檔與全部 588 個分片均有上述範圍與預設。README 的比較段把字寬寫作 wght 80–120%，其字重段亦寫預設 400。實檔中 400 是可指定的 instance；若要重現該字重，應明確使用 wght=400。

| 款式 | 輪廓 | 桌面檔 bytes | 上游 WOFF2 分片數 | 上游全部分片 bytes |
|---|---|---:|---:|---:|
| N | CFF2 | 32,559,152 | 147 | 19,648,036 |
| F | CFF2 | 32,753,272 | 147 | 19,691,300 |
| N | glyf | 58,748,932 | 147 | 26,107,944 |
| F | glyf | 58,978,704 | 147 | 26,191,104 |

每列分片合併 t0、t1、t2 後的 cmap 聯集均為 32,412 個碼位，較對應桌面檔少 14,435 個，額外碼位為 0。38 組 UVS 在兩邊均登錄。此處比對 Unicode 子表聯集與 format 14 的碼位／選擇符組合，字形與排版行為另待後續階段驗證。四組均未達等字集比較條件，故只列容量盤點。分片總量是磁碟檔案加總，網頁實際傳輸量另受文字內容、CSS 及快取影響。

## 重跑與證據

在專案根目錄執行。需 Git、uv、Python 3.12 及本機安裝的 Chrome。以下 workflow 會取得固定 commit、核對授權與工作樹、讀取所有字型，然後執行 OTS、FontBakery 與瀏覽器測試。

```sh
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r workflow/requirements.txt
./workflow/stage2.sh
```

- [檔案清冊](files.json) 逐檔提供相對路徑、SHA-256、bytes、glyph 數、輪廓、Unicode 碼位數、閉區間清單與 UVS 數對，碼位採十進位。以 metadata 欄索引[字型表資料](metadata.json)，含三軸、每個 instance 的名稱與座標、STAT 反組譯及 GSUB／GPOS 標籤。
- [同款式比對](comparison.json) 逐組列出缺少及額外的碼位區間與 UVS、軸範圍一致性和容量。
- [工具版本](versions.json)、[OTS 逐檔輸出](ots.json)、[FontBakery 命令與退出碼](fontbakery.json)、[FontBakery 原始報告](fontbakery/) 與 [Chrome 實際載入記錄](browser.json) 可納入版控。原始授權另存於 licenses/，下載的輸入與工具環境由 workflow 重建。
- 本輪 OTS 9.2.0 直接讀取所有 592 個上游檔，輸出導向系統空裝置。每檔 exit 0，stderr 均為空。對 WOFF2 使用原始壓縮檔。
- Chrome 158.0.8127.37 在 macOS 上，以 FontFace API 逐一解碼並註冊原始 WOFF2 位元組，588/588 均回報 loaded 且成功註冊。此項驗收涵蓋字型載入。CSS 分片選擇、實際文字渲染、其他平台及小字可讀性尚未測試。
- FontBakery 1.1.0 使用完整 check-opentype profile，逐一檢查四個獨立桌面檔，網路檢查停用。此版本的 Font 輸入只接受 otf、ttf 副檔名，分片未執行 FontBakery；分片的 OTS 與瀏覽器結果另列。

分片聯集缺少的碼位例子包括 U+00AD（SOFT HYPHEN）及 U+0391（GREEK CAPITAL LETTER ALPHA）。完整清單可直接由 comparison.json 的 missing 區間查詢，實際產品需要哪些碼位仍待代表語料確認。

如需個別重跑，先執行 `./workflow/fetch.sh` 並啟用 `.venv`，再執行下列命令。最後一步會比對 Git tree、逐檔重算 SHA-256 並檢查驗證紀錄涵蓋的路徑。

```sh
. .venv/bin/activate
python workflow/inspect_fonts.py inputs baseline
python workflow/validate.py validators inputs baseline
python workflow/validate.py browser inputs baseline --channel chrome
python workflow/check_evidence.py inputs baseline
```

## FontBakery 基準與驗收

| 上游檔案 | PASS | SKIP | WARN | FAIL | exit |
|---|---:|---:|---:|---:|---:|
| ZevHeiTC-F-VF.otf | 37 | 10 | 4 | 2 | 1 |
| ZevHeiTC-N-VF.otf | 37 | 10 | 4 | 2 | 1 |
| ZevHeiTC-F-VF.ttf | 40 | 7 | 4 | 2 | 1 |
| ZevHeiTC-N-VF.ttf | 40 | 7 | 4 | 2 | 1 |

四檔共有兩項相同的既有 FAIL：fsSelection 的 Regular 旗標與樣式名稱不符，以及未找到名為 Regular 的 fvar instance。四項 WARN 涉及 GDEF 結合符號分類、非結合符號分類、帶寬度的 mark glyph，以及 post 表版本。各檔的 SKIP 與適用條件見原始 JSON。

已按固定 Git tree 核對 592 個檔案的 SHA-256 與各驗證器的輸入涵蓋。本階段完成基準採集。下一個決策是是否開始第 3 階段，以四個桌面原檔各自建立保留完整字集與三軸的 WOFF2 封裝實驗。使用情境、平台、字級、直排需求、語料與大小預算均待定。
