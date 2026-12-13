# 工作流程

## 來源

支援文章、PDF、Word、Excel、純文字、YouTube 影片與 Podcast。影片參照 [YouTube 影片流程](youtube.md)，Podcast 參照 [Podcast 流程](podcast.md)。先使用目前環境可用的讀取工具；需要登入、付費、CAPTCHA 或只能取得標題時，要求使用者提供可讀內容，不得臆測。

完整性與保存權限分開判斷。來源未完整取得或無法確認完整性時，停止且不產生 HTML。完整取得後建立來源紀錄 JSON：`status` 為 `complete`、`evidence` 記錄具體判定依據、`source_file` 為既有來源文字檔路徑（相對來源紀錄或絕對路徑），或 `-` 代表由標準輸入直接傳入 UTF-8 來源文字，`save_permission` 為 `allowed`、`denied` 或 `unknown`。只在確實有權保存完整原文時使用 `allowed`；其他情況用 `denied` 或 `unknown`，可製作筆記但不附原文，且不得為了處理而未經允許另存完整原文。

執行 `python scripts/build_from_source.py <source.json> <content.json> <output.html>`。代理人需先依來源的頁數、讀取範圍等證據判斷，來源紀錄是判定結果，不是程式對完整性或權利的獨立證明。程式依紀錄從來源檔直接讀取原文，不接收模型生成的 `original_text`；未附原文時顯示原因。筆記資料的核心訊息、主要依據、歸屬與限制應以可讀的頁碼、章節或其他可核對位置標示，不可編造來源位置。對話交付簡短核心摘要與 HTML 連結。

## 三種模式

- `quick`：一句話、重點、快速目錄與可選流程或因果圖。
- `study`：加入深入段落、概念/階層/時間軸/數據圖表、單字及互動記憶測驗。
- `source`：突出來源資訊與原文查閱；仍保留最短摘要。

同一筆記保留三個可切換模式，輸出時以 `default_mode` 決定初始視圖。

## 圖表選擇

流程用 `flow`；因果關係用 `causal`；順序與日期用 `timeline`；中心概念及分支用 `concept`；有可比較數字才用 `data`；父子關係用 `hierarchy`。每個圖表都必須有標題與有意義的資料。

## 語言與單字

英文或日文來源可附 `vocab`。每筆保留英、日、中對照；日文可有 `ja_reading`，例句放 `example`。瀏覽器語音僅在裝置提供對應語音時播放，不能承諾所有裝置都可發音。
