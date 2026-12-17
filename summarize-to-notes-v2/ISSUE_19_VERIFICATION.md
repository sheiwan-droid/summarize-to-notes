# Issue #19 驗證紀錄（進行中）

## 打包與自動化測試

- 由同一個 `summarize-to-notes-v2` 來源產生 Skill ZIP 與 Plugin ZIP；自動化測試逐檔比較兩份 Skill 內全部檔案與位元組、檢查 ZIP 完整性與路徑，並驗證既有 ZIP 不被覆蓋。完整交付 ZIP 包含這兩個安裝 ZIP、中文文件、示範、測試和報告。
- 57 項自動化測試通過。測試依賴另於隔離測試目錄安裝；不宣稱這是效能測試。
- 原版文件 `D:\AI folder\Skill Development\summarize-to-notes..md` 仍存在，這次打包沒有寫入該檔案；本次檢查的 SHA-256 為 `29FDC7E555E05D165E64F81C7ADF6C61BDBD62C44F3755D4309FC0C14AC9E0EC`。沒有此次操作前的雜湊對照，不將現有雜湊當成歷史逐位元組比對證據。

## Codex

- 將本次 Skill ZIP 解壓至隔離測試專案 `.agents/skills/summarize-to-notes-v2`，以 Codex CLI 0.178.0-alpha.5 在新工作階段輸入 `$summarize-to-notes-v2` 與一段完整示範文字。Codex 實際讀取隔離安裝版 `SKILL.md` 與參考資料，呼叫安裝版 Python 產生器，成功產生 `note-invoke.html`。
- 以獨立解析檢查 HTML 中附加的原文，與測試輸入文字相符；輸出沒有互動式測驗。這不是個人全域 Skill 更新，也不代表本次已驗證其他平台。

## ChatGPT

- 先前版本曾實測上傳安裝及新對話呼叫，不能推定此新版已通過。2026-12-17 在已登入的 Chrome 找到 Plugins → Add → Upload plugin archive，但自動選取本機 ZIP 時擴充功能要求啟用「允許存取檔案網址」。新版的實際上傳、安裝、發現與新對話產生 HTML 待完成。

## Claude

- [Claude 官方文件](https://support.claude.com/en/articles/12512180-use-skills-in-claude)說明可用 Skill ZIP 上傳流程；[Claude Code Plugin 文件](https://code.claude.com/docs/en/plugins)描述 Code 的 Plugin 機制。Claude 網頁、Desktop 與 Claude Code 的能力和登入條件分別處理。
- 使用者此前表示暫無可用 Claude Code 帳號或 API，也不打算為此付費；此次環境找不到 `claude` 指令。新版在 Claude 的安裝、發現、呼叫及 HTML 產出均未實測，不能宣稱通過。

Issue #19 保持開啟，直到所需平台驗收完成或使用者另外調整驗收範圍。
