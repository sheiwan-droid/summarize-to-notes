---
name: summarize-to-notes-v2
description: 將可讀取的文章、PDF、文件、YouTube 影片或 Podcast 整理成含分層閱讀、圖解與單字的互動 HTML 筆記；適用於摘要、學習筆記或複習。
---

# Summarize to Notes V2

將可取得的文件、文章、YouTube 影片或 Podcast 內容做成可離線閱讀的 HTML 筆記。依來源類型與本次任務按需讀取下列參考文件；程式處理擷取、驗證、排版與原文合併。不得猜測讀不到的內容，也不得規避登入、付費牆或存取限制。影片依 [YouTube 影片流程](references/youtube.md)，Podcast 依 [Podcast 流程](references/podcast.md) 取得可用內容並標示讀取範圍。

多個來源依 [多來源流程](references/multiple-sources.md) 分別建立筆記；僅在使用者明確要求時另做附來源歸屬的綜合比較。

1. 取得來源並依 [工作流程](references/workflow.md) 確認完整性與保存權限；文件擷取使用 [來源輸入流程](references/source-input.md)，來源不完整或完整性無法確認時停止並回報，不輸出部分筆記。
2. 依 [摘要方法](references/summary-method.md) 辨識全文的核心主張、論證與限制，再依 [內容契約](references/content-contract.md) 建立 JSON；採快速掌握、深入理解、學習複習及原文查閱四層，選用有助理解的圖表。
3. 將來源完整性與保存權限記入來源紀錄，執行 `python scripts/build_from_source.py <source.json> <content.json> <output.html>`；詳見 [工作流程](references/workflow.md)。原文由程式直接讀取，不能由 AI 重寫。來源判定由代理人負責，程式不會自動證明內容完整。
4. 依 [檢查清單](references/quality-check.md) 驗證並交付 HTML。
