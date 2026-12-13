# 第一版：ZIP 手動安裝規格

本規格取代 Issue #1 中第一版必須先完成 GitHub 與 npx 安裝的優先順序；原有筆記功能、V1 保留與安全要求不變。GitHub 公開發布、npx 遠端安裝及 Claude 平台驗收留待後續。

## 交付

- `summarize-to-notes-v2-skill.zip`：標準 Skill，供 Codex 解壓到目標專案的 `.agents/skills/`，不需 npx。
- `summarize-to-notes-v2-plugin.zip`：單一 Plugin 根目錄與 Skill，供 ChatGPT 的 Plugin ZIP 入口測試；實際可用性以帳號和上傳驗收為準。
- 完整交付 ZIP 另保留文件、示範與測試報告，不能假設可直接上傳為 Plugin。

## 驗收

1. 兩個 ZIP 完整且皆由同一份 Skill 來源建立，解壓路徑安全，包含 SKILL.md、參考文件、Python 產生器與示範資料。
2. Codex 在隔離專案解壓 Skill ZIP、發現並實際呼叫，產生 HTML；完整原文由 Python 從原始文字檔直接合併。
3. ChatGPT 帳號上傳 Plugin ZIP、確認安裝後，於新對話實際呼叫並驗證產出。若帳號、上傳或執行環境限制，明確記錄並維持待驗證。
4. 不覆蓋既有 V1 或未經個別授權的日常 Codex Skill；說明安裝目標、更新與移除方法。
5. 提供繁體中文安裝說明與測試報告，列出成功、失敗及未測項目。不得宣稱未實測效能。
