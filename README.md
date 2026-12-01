# 岩序黑體 · Yanxu Sans TC

源自宙黑體（Zev Hei TC）的繁體中文可變黑體。N 完全拔腳，F 保留底腳。兩款各保留 46,847 個 Unicode 碼位、38 組異體字序列，支援字重、字寬和字面間距三軸。

## 試字與下載

- [線上展示：N／F、可變軸與橫直排](https://mruran.github.io/yanxu-sans-tc/)
- [完整 RC1 字型：fonts-dist 分支](https://github.com/mruran/yanxu-sans-tc/tree/fonts-dist/fonts)
- [下載 RC1 ZIP 與 SHA-256](https://github.com/mruran/yanxu-sans-tc/releases/tag/v0.008-rc1)（SHA-256 清單涵蓋原四個可變字型包）
- [靜態 Regular OTF（N／F）](https://github.com/mruran/yanxu-sans-tc/releases/download/v0.008-rc1/YanxuSansTC-Static-Regular-OTF.zip)（固定字重，不含可變軸）
- [EPUB3 試讀包](https://github.com/mruran/yanxu-sans-tc/releases/download/v0.008-rc1/Yanxu-EPUB3-samples.zip)（橫／直排與嵌字對照，尚待 Kobo／讀墨實機驗收）

只拉字型：

```sh
git clone --single-branch --branch fonts-dist https://github.com/mruran/yanxu-sans-tc.git yanxu-fonts
```

字型在 `yanxu-fonts/fonts/`，共 12 個 RC1 檔案，不含開發階段測試產物。

| 用途 | 資料夾 | 怎麼選 |
| --- | --- | --- |
| 桌面安裝 | [OTF](https://github.com/mruran/yanxu-sans-tc/tree/fonts-dist/fonts/desktop/otf) · [TTF](https://github.com/mruran/yanxu-sans-tc/tree/fonts-dist/fonts/desktop/ttf) | 同款選一種安裝；N、F 是不同款。 |
| 網站 | [OTF 輪廓](https://github.com/mruran/yanxu-sans-tc/tree/fonts-dist/fonts/web/otf) · [TTF 輪廓](https://github.com/mruran/yanxu-sans-tc/tree/fonts-dist/fonts/web/ttf) | 優先用 WOFF2，WOFF 作相容備援。 |

字型分支附原文 OFL 與 SHA-256 清單。下載後可執行 `cd yanxu-fonts/fonts && shasum -a 256 -c SHA256SUMS.txt`。

RC1 是預發布候選，內嵌字型版號仍為 0.008。全量候選已完成 HarfBuzz 排版、Chrome 橫直排全字集與 OTS 檢查；保留上游兩項 Regular 相關 FontBakery 失敗。12 px 人眼判讀與 Kobo／讀墨試讀未簽核，沒有宣稱已定電子書嵌字格式。

## 原始來源與授權

[宙黑體固定來源](https://github.com/chiron-fonts/zev-hei-tc/tree/00274ad1962268eb06743ba956e051d1345a0688) · [SIL Open Font License 1.1 與完整歸屬](LICENSE.md) · [RC1 逐檔清單及雜湊](docs/rc1-manifest.json)

`workflow/` 保留本機建置與檢查流程。上游輸入、虛擬環境和產生的測試資料不進 Git；`workflow/fetch.sh` 取回固定上游輸入，依階段執行工作流程以重建資料。下載字型不需要這些工具。
