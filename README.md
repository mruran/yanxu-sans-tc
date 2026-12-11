# 岩序黑體 · Yanxu Sans TC

源自宙黑體（Zev Hei TC）的繁體中文可變黑體。N 完全拔腳，F 保留底腳。兩款各保留 46,847 個 Unicode 碼位、38 組異體字序列，支援字重、字寬和字面間距三軸。

## 岩切二版預覽 v0.010-rc1

[開啟《千字文》對照頁](https://mruran.github.io/yanxu-sans-tc/rockcut-02/)。原字在左，岩切二版在右，可切換橫排與直排。點任一字即可放大，選「疊圖」查看原字獨有的藍色、岩切二版獨有的橘色及兩版重合的深綠色。

[下載 24 檔全套 ZIP（680.84 MB）](https://github.com/mruran/yanxu-sans-tc/releases/download/v0.010-rc1/Yanxu-Rockcut-02-Colab.zip) · [SHA-256 校驗檔](https://github.com/mruran/yanxu-sans-tc/releases/download/v0.010-rc1/SHA256SUMS.txt)。內含 N、F 兩款的靜態 Regular 與三軸可變版，各有 OTF、TTF 及對應的 WOFF、WOFF2。

## 試字與下載

第一次安裝可先選正式版 v0.008 的靜態 Regular OTF。想使用岩切二版，請從預覽 ZIP 的 `fonts/Regular/TTF/` 選取 N 或 F。[依裝置選擇下載與安裝方式](https://mruran.github.io/yanxu-sans-tc/#download)

- [線上展示：N／F、可變軸與橫直排](https://mruran.github.io/yanxu-sans-tc/)
- [完整字型：fonts-dist 分支](https://github.com/mruran/yanxu-sans-tc/tree/fonts-dist/fonts)
- [下載正式版 v0.008 與 SHA-256](https://github.com/mruran/yanxu-sans-tc/releases/tag/v0.008)（SHA-256 清單涵蓋五個 ZIP）
- [靜態 Regular OTF（N／F，15.61 MB）](https://github.com/mruran/yanxu-sans-tc/releases/download/v0.008/YanxuSansTC-Static-Regular-OTF.zip)（固定字重，不含可變軸）

只拉字型：

```sh
git clone --single-branch --branch fonts-dist https://github.com/mruran/yanxu-sans-tc.git yanxu-fonts
```

字型在 `yanxu-fonts/fonts/`，共 12 個完整字型檔，不含開發階段測試產物。

| 用途 | 資料夾 | 怎麼選 |
| --- | --- | --- |
| 桌面安裝 | [OTF](https://github.com/mruran/yanxu-sans-tc/tree/fonts-dist/fonts/desktop/otf) · [TTF](https://github.com/mruran/yanxu-sans-tc/tree/fonts-dist/fonts/desktop/ttf) | 同款選一種安裝；N、F 是不同款。 |
| 網站 | [OTF 輪廓](https://github.com/mruran/yanxu-sans-tc/tree/fonts-dist/fonts/web/otf) · [TTF 輪廓](https://github.com/mruran/yanxu-sans-tc/tree/fonts-dist/fonts/web/ttf) | 優先用 WOFF2，WOFF 作相容備援。 |

字型分支附原文 OFL 與 SHA-256 清單。下載後可執行 `cd yanxu-fonts/fonts && shasum -a 256 -c SHA256SUMS.txt`。

正式版 v0.008 沿用 RC1 的字型檔，安裝過 RC1 不需重裝。全量字型已完成 HarfBuzz 橫直排與 OTS 檢查，仍有兩項上游 Regular 相關 FontBakery 例外。

## 原始來源與授權

[宙黑體固定來源](https://github.com/chiron-fonts/zev-hei-tc/tree/00274ad1962268eb06743ba956e051d1345a0688) · [SIL Open Font License 1.1 與完整歸屬](LICENSE.md) · [RC1 逐檔清單及雜湊](docs/rc1-manifest.json)

`workflow/` 保留本機建置與檢查流程。上游輸入、虛擬環境和產生的測試資料不進 Git；`workflow/fetch.sh` 取回固定上游輸入，依階段執行工作流程以重建資料。下載字型不需要這些工具。
