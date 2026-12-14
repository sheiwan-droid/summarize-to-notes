# 多來源筆記與比較

每個來源依類型獨立取得完整內容，建立各自的完整性紀錄與筆記 JSON；依 `source-input.md`、`youtube.md` 或 `podcast.md` 檢查。來源讀取不完整或無法確認時，只停止該來源並向使用者回報，繼續處理其他來源。來源完整性及內容正確性由代理人判定，程式不會自動證明。

預設每個完整來源各產生一份 HTML；只有使用者明確要求綜合比較，才另外建立比較內容。若所需任一來源失敗，停止比較並說明，不以其他來源猜測補足。明確區分來源主張與推論；每項內容指向實際支持它的來源，不能只在全文最後列清單。比較檔僅支援已列出的來源；請人工核對每個歸屬。原文及保存權限依各來源的個別 HTML 處理。

建立 UTF-8 批次檔，路徑相對於批次檔（來源紀錄中的 `source_file` 相對於該紀錄）：

```json
{"sources":[
  {"id":"a","manifest":"a-source.json","content":"a-content.json","output":"a.html"},
  {"id":"b","manifest":"b-source.json","content":"b-content.json","output":"b.html"}
],"comparison":{"content":"comparison.json","output":"comparison.html"}}
```

不要求比較時省略 `comparison`。批次使用檔案來源，不能使用 `source_file: "-"` 的標準輸入；需要此方式時分別執行單來源流程。比較內容以以下結構編寫，來源 ID 應精確對應批次檔。`key_points` 為 3–6 項，`sections` 至少一項；每項 `claims` 必須非空。所有摘要、重點、段落都須附上真實支持該內容的來源：

```json
{"title":"比較標題","required_source_ids":["a","b"],
 "one_liner":{"text":"兩者的核心比較","source_ids":["a","b"]},
 "key_points":[{"text":"甲的重點","source_ids":["a"]},{"text":"乙的重點","source_ids":["b"]},{"text":"共同之處","source_ids":["a","b"]}],
 "sections":[{"heading":"深入比較","claims":[{"text":"有來源支持的敘述","source_ids":["a"]}]}]}
```

執行 `python scripts/build_multiple.py batch.json`。標準輸出為 JSON，逐筆回報 `ok` 或 `error`，比較為 `not_requested`、`ok`、`blocked` 或 `error`；任一失敗回傳狀態碼 2。比較可指定全部來源的子集，但必須包含至少兩個來源且每個被引用。輸出不會覆蓋任何輸入或原文；單筆失敗不覆蓋既有結果。來源內容須先由代理人理解與整理，程式僅驗證結構和來源 ID，無法保證引用語意正確。
