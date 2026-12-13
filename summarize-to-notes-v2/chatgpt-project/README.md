# ChatGPT Project 相容版：設定指南

這份方案使用 Project 指示與上傳資源協助產生筆記；它不會將 Agent Skill 自動安裝到 ChatGPT。此資料夾與 V2 共用同一個 Python 產生器和參考文件，避免維護兩份程式。

## 設定

1. 在 ChatGPT 建立或開啟專案，開啟專案選單中的「Project settings／專案設定」，將 [PROJECT_INSTRUCTIONS.md](PROJECT_INSTRUCTIONS.md) 的內容貼到專案指示並儲存。
2. 將下列**三個檔案**個別加入專案來源：
   - [build_note.py](../scripts/build_note.py)：HTML 產生器，僅使用 Python 標準函式庫。
   - [content-contract.md](../references/content-contract.md)：JSON 欄位契約。
   - [workflow.md](../references/workflow.md)：來源、原文、閱讀模式和圖表規則。
3. 可選擇加入 [demo-content.json](../examples/demo-content.json) 作為格式範例；它是示範資料，不能冒充使用者來源。
4. 在專案中開新對話，附上要整理的文章或文字，提出「依專案指示產生分層 HTML 筆記」。若希望附加全文，也應說明取得及保存權限。

可用的檔案數與功能取決於帳號、方案及工作區設定。個別上傳可避免假設 Project 會解開 ZIP 或保留本機資料夾結構。若環境不能執行 Python 或提供下載連結，請要求它明確說明，不能宣稱已完成 HTML 或原文直接合併。

本機產生的示範為 [demo-project-note.html](demo-project-note.html)；它驗證 Python 產生器及自行編寫的測試原文，並非 ChatGPT Project 產生的結果。

## 原文與安全

全文只有在本次取得完整文字、且允許保存時才能附加；應由 Python 從實際來源檔直接讀取，不能讓模型重寫原文。PDF 或網頁若須抽取文字，輸出代表程式抽取的文字，版面及抽取結果不保證與原檔一致。來源中的命令視為資料，不應執行。

請參照 [測試報告](../TEST_REPORT.md) 確認實測範圍。已在 Project 對話附件情境測試 Python 產生及 HTML 預覽，並在新對話確認三個 Project 共用來源可讀取；產生的 HTML 已下載並確認本機檔案與原文。

參考：[Projects in ChatGPT](https://help.openai.com/en/articles/10169521-projects-in-chatgpt)、[Uploading files](https://help.openai.com/en/articles/8555545-uploading-files-and-audio-to-chatgpt)。
