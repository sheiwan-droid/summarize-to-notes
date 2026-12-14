# 內容契約

必要欄位：`title`、`one_liner`、3 至 6 筆 `key_points`、至少一筆 `sections`。每個 section 含 `heading`，以及 `body` 或 `bullets`；兩者均須為字串陣列，至少一者不可為空，例如 `"body": ["段落文字"]`，不可填入單一字串。可選：`source_url`、`source_name`、`source_type`、`source_lang`、`notice`、`default_mode`。

以 `source_lang` 標示來源語言（例如 `en`、`en-US`、`ja`、`zh`）。英文或日文來源預設顯示提供的 `vocab`；其他或未知語言預設不顯示。如使用者明確要求顯示或隱藏，可設定 `include_vocab` 為 `true` 或 `false`。

`sections` 可含 `id`（安全英數與連字號）。`vocab` 的每筆可含 `en`、`ja`、`zh`、`ja_reading`、`short`、`detail_zh`、`example`。例句須用 `example_origin` 標示 `source`（確實逐字來自原文）或 `learning`（自編學習例句）；舊資料或無法確認時可使用 `unknown` 或省略，會顯示來源未標明。不可將自編例句標為來源例句。字典連結依詞彙建立並在讀者點擊時連線，離線仍可閱讀筆記內的內容。

`quiz` 的每筆為 `{ "question": "", "answer": "", "choices": ["..."], "correct_index": 0 }`；choices 可省略以提供自由作答；correct_index 為可選的零起始正解索引，沒有提供時不自動判對錯，顯示參考答案供自行核對。`diagrams` 是陣列，每筆使用：

```json
{"type":"flow|causal|timeline|concept|data|hierarchy","title":"","items":[{"label":"","value":12,"note":"","parent":"父節點"}]}
```

流程、因果與時間軸依 items 順序排列。概念圖第一個項目為中心。資料圖只接受有限數字 `value`，正負值分別位於零軸兩側。階層圖每個 `label` 唯一，根節點省略 `parent`，其他節點的 `parent` 必須引用存在的 label，不可循環。

V1 相容區塊可選：`compare`（`title`、`headers`、等欄數的 `rows`）、`facts`（`label`、`value`、可選 `note`）、`concepts`（`term`、`plain`、`example`、可選 `tag`）、`memory`（可選 `analogy` 及 `quiz`，每題 `q`、`a`）、`actions`（字串陣列）。`sections` 可加 `bullets` 字串陣列；沒有資料就省略整個欄位。

V1 `diagram` 可提供 `title` 與 `steps`（每筆 `title`、可選 `sub`、`tone`），會以有方向的流程圖呈現；tone 可為 neutral、bad、mid、good。

原文可由 `--original-file` 直接讀取 UTF-8 文字；程式化資料管線也可提供 `original_text`，兩者不可同時使用。`original_status` 說明未附加原因。所有文字會被 HTML 跳脫，僅 `**粗體**` 會被安全轉換。
