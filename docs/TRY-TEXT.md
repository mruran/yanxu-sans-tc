# 網頁試字字集

- 樣張沿用輕量字型；輸入字元超出原樣張字集、但在擴充字集內時，才載入擴充版。超出擴充字集的字仍顯示，並提示可能使用系統字型。
- 擴充字集每款涵蓋 2,345 個 Unicode 碼位。以 Unicode CLDR 48 的 [繁體中文主字集](https://github.com/unicode-org/cldr/blob/release-48/common/main/zh_Hant.xml) 為基礎，加入原樣張字集、ASCII、注音、常用標點與試字範例。附 [Unicode 資料授權](CLDR-LICENSE.txt)。
- 擴充檔取自 [岩序 RC1 的 N／F 完整可變 OTF（CFF2）](https://github.com/mruran/yanxu-sans-tc/releases/tag/v0.008-rc1)，用 FontTools 4.69.1 與 Brotli 1.2.1 產生 WOFF2，保留 OpenType 排版功能。N／F 都保留三軸及既有四組標點異體字序列。
- 「。」使用 U+3002，小數點使用 U+002E。試排依繁體中文及橫／直排設定選用字型原有的標點，不改輪廓，不自動替換使用者輸入。
- 網頁試字檔不等於整套安裝字型。Release、完整下載、EPUB 檔與字型匯出流程不變。
