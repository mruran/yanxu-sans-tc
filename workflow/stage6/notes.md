## 範圍與版本

每款有兩個桌面來源及四種網頁封裝（CFF2／TrueType 各有 WOFF、WOFF2）。各檔保留 50,507 個 glyph、46,847 個 Unicode 碼位、38 組 UVS、96 個 named instances，以及 wght 200／200／900、wdth 75／100／125、IDSP 0／0／500（min／default／max）。上游 commit 為 `00274ad1962268eb06743ba956e051d1345a0688`。[上游快照](https://github.com/chiron-fonts/zev-hei-tc/tree/00274ad1962268eb06743ba956e051d1345a0688)

RC1 是本機候選清單版本。內嵌 name ID 5 沿用 Version 0.008，四個 WOFF2 與第 3 階段候選逐位元組相同；其餘封裝解回的 sfnt 亦依組相同。後續內容變更另起下一個 RC 清單並重新產生雜湊。正式升版時需在所有容器同步更新 head.fontRevision、name ID 5／3，重跑安裝、成形與顯示驗證。N 與 F 使用各自的家族名，同款桌面 OTF／TTF 共用安裝識別，安裝時擇一。同時安裝兩個輪廓版本的衝突行為未實機驗證。

[平台／編碼／語言的名稱新舊值、各 instance 名稱](evidence/names.json)涵蓋 name ID 0、1、2、3、4、6、13、14、16、17、25，並明列缺項。[fvar／STAT 名稱參照](evidence/name-refs.json)逐檔核對可解析性。輪廓、cmap、fvar、avar、STAT、GSUB／GPOS 等表重新與同款上游比對，name 另與已選定的岩序名稱比對。head 比較時僅遮蔽整檔 checksum 與封裝旗標。

## 全字集成形與實際顯示

- HarfBuzz 15.2.0 對每個碼位、每組基字＋選擇符獨立成形。先確認 glyph order 相同，再逐筆比較 gid、cluster、x/y advance、x/y offset；原始度量為 1,000 units/em，整數相等表示 em 偏差為 0。語言 zh-TW、預設 features、LTR／TTB。七組座標依序為 (200,100,0)、(200,75,0)、(200,125,0)、(900,100,0)、(200,100,500)、(900,125,500)、(700,80,50)。WOFF／WOFF2 分別從實際候選還原，使用該 sfnt 對照原檔。[各檔命令、退出碼、數量與異常字串](evidence/harfbuzz/)
- Chrome 158.0.8127.37 在 macOS arm64 直接讀取十二個候選容器。每頁最多 1,024 個獨立 DOM 字格、每格 32 × 32 CSS px、字級 18 px、DPR 1、zh-TW，在 200／100／0 做橫排與 vertical-rl。每檔每方向 46 個批次。逐格查 CDP 的平台字型／glyphCount，比對實際截圖的墨跡及同座標上游像素；每頁保存像素 SHA-256。單一字格的 CDP 不提供 glyph ID，該部分由同檔 HarfBuzz 另行驗證。[渲染器版本、逐頁像素指紋、缺字與回退清單](evidence/chrome/)
- 每方向另含 4,423 個補充平面碼位、32 個組合記號；補充平面數是碼位的子集。空白、軟連字號與 Hangul filler 單獨可無墨跡。U+0020 在此 CSS 會折疊，CDP 沒有文字 run，HarfBuzz 仍取得非零 glyph。U+1F9A6 🦦 是額外的字集外控制，每個字型另查系統回退；它不計入 46,847 碼位。
- 小字格橫排有 10 格、直排有 12 格無墨跡，與對應上游相同。直排多出 U+302B、U+302C。另以 64 px 字格、22 px 字級複測全部 32 個組合記號的「基字、基字＋記號、記號單獨」。這兩個記號在較大直排字格可見，搭配「口」時可與純基字區別。拉丁、漢字、日文與韓文記號依腳本選不同基字。[各記號原始紀錄與圖證](evidence/marks/)
- [各格式關鍵圖](evidence/specimens/)保留注音、直排標點、縱中橫、橫行內嵌直排、UVS 與 🦦。另以 Chrome 把既有兩個樣書靜態字型在 400／100／0 的全部 46,847 碼位＋38 UVS，以及修正後兩個展示子集各 43 碼位＋4 UVS，分別做橫直排全掃。這四檔是附加的實際繪製檢查；表中的十二檔另有上游像素與七組座標的 HB 比對。[完整計數與附加字型結果](evidence/acceptance.json)
- 全字集逐碼位檢查涵蓋單字與登錄序列。跨字串連字、混排、換行回歸另見[第 4 階段](../stage4/README.md)。本輪的全字集瀏覽器像素檢查限於實測 Chrome、字級與預設座標；其他軸邊界已做 HB 比對，未逐字截圖。

## 授權及工具告警

- [原文 OFL 與三筆歸屬](candidates/LICENSE.md)逐位元組符合 pinned Git blob `2d1c972d2367704633c7f0b675bcf8dd58e01669`。Tamcy（2026）、Adobe（2014–2025，Source Han Sans）、The Mona Sans Project Authors（2022，Mona Sans）均保留。明列的 RFN 為 Source、Mona。岩序黑體／Yanxu Sans TC 為獨立家族名；內嵌版權與授權紀錄沿用原文。散布包須一併保留 LICENSE.md，內含完整上游歸屬與 OFL 1.1。[上游授權永久連結](https://github.com/chiron-fonts/zev-hei-tc/blob/00274ad1962268eb06743ba956e051d1345a0688/LICENSE.md)
- OTS 9.2.0 直接檢查各容器。FontBakery 1.1.0 使用 check-opentype，對相同 SHA-256 的解封裝 sfnt 共用一次實跑結果（四組全量、兩個子集），各容器的雜湊與報告對應均有記錄。[命令與退出碼](evidence/validation/runs.json)
- 全量候選沿用上游每檔 2 FAIL／4 WARN。兩個 FAIL 分別是 fsSelection 的 Regular 旗標與樣式不一致、400 常規座標的 instance 名稱是數字「400」。四個 WARN 涉及 GDEF 分類及 post 版本。是否將同一命名修正套用至全量版本，留待下一次明確核准變更。
- 僅第 6 階段的展示子集設定 fsSelection bit 6，並將既有 (400,100,0) instance 指向名稱 Regular 的獨立 name 記錄。三軸預設值與座標不變。位元組有變化的表限於 OS/2、fvar、name 與 head。兩個展示子集各為 **0 FAIL／1 WARN**，餘下為 post 表版本。[前後雜湊與精確修改](evidence/demo-fix.json)

## 人工與設備待辦

Shawn 已看過本機網頁。12 px 的黏筆、字腔及注音可讀性尚待逐圖簽核。[看圖索引](../stage5/visual/README.md) · [窄寬 12 px 起始圖](../stage5/visual/ZevHeiTC-N-VF-otf-narrow-horizontal-tb.png)

Kobo 與讀墨機型、韌體、離線字型生效、實際 fallback 與翻頁缺乏實機證據。沿用[六本無 DRM 樣書](../stage5/books/README.md)與[雙設備核對卡](../stage5/books/DEVICE-CARD.md)。正式 EPUB 嵌字格式待實機結果與 Shawn 簽核。

## 重跑與本機預覽

在專案根目錄執行。需既有階段輸入、鎖版 Python 環境、系統 Chrome、Node 26、C 編譯器與 Homebrew HarfBuzz（工具鏈版本見 [toolchain.json](evidence/toolchain.json)）。截圖解碼使用 Pillow 13.0.0；workflow 從本機 uv cache 安裝到 stage6/.work/python。全流程只寫入 stage6。中途可依形態重跑 atlas.py --group，選擇 N-otf、F-otf、N-ttf 或 F-ttf。每個完整字型 checkpoint 位於 evidence/chrome/ 對應子目錄的 status.json；只有經 report.py 對帳才列為完整矩陣。

```sh
./workflow/stage6.sh
.venv/bin/python workflow/stage6/proofs.py --serve --port 18766
```

[開啟本機候選預覽](http://127.0.0.1:18766/candidates.html) · [開啟修正後的展示子集](http://127.0.0.1:18766/) · [可重跑 workflow](../workflow/stage6.sh)
