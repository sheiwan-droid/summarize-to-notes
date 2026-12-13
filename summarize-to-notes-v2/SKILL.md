---
name: summarize-to-notes-v2
description: 將可讀取的文章、PDF、文件或 YouTube 影片整理成含分層閱讀、圖解、單字與測驗的互動 HTML 筆記；適用於摘要、學習筆記或複習。
---

# Summarize to Notes V2

將可取得的文件、文章或 YouTube 影片內容做成可離線閱讀的 HTML 筆記。不得猜測讀不到的內容，也不得規避登入、付費牆或存取限制。影片依 [YouTube 影片流程](references/youtube.md) 取得可用內容並標示讀取範圍。

1. 取得來源並判斷語言與完整性；若只能讀到部分內容，明確標示。需要來源取得與保存規則時，讀取 [工作流程](references/workflow.md)。
2. 依 [摘要方法](references/summary-method.md) 辨識全文的核心主張、論證與限制，再依 [內容契約](references/content-contract.md) 建立 JSON；採快速掌握、深入理解、學習複習及原文查閱四層，選用有助理解的圖表。
3. 從本 `SKILL.md` 所在目錄執行 `python scripts/build_note.py <content.json> <output.html>`；路徑有空格時加引號。取得且允許保存的完整原文以 `--original-file <原文檔>` 直接交給 Python，不由模型重寫；否則以 `original_status` 說明原因。
4. 依 [檢查清單](references/quality-check.md) 驗證並交付 HTML。
