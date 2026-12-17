# summarize-to-notes-v2

將可讀取的文章、PDF、Word、Excel 或使用者提供文字，轉成單檔互動 HTML 筆記；V1 未被修改。

## 功能

- 學習模式、原文查閱、快速目錄、手機版、字級調整與深色預設。
- 快速掌握、深入理解、學習複習、原文查閱四層內容；原文預設收合。
- 流程、因果、時間軸、概念、數據、階層六種圖表。
- 英日中單字、日文讀音、例句與瀏覽器發音。
- 單一列印筆記入口，不包含原文。
- 嚴格 JSON 結構檢查、HTML 跳脫、僅允許 HTTP(S) 來源連結。

## 使用

第一版以 ZIP 手動安裝為主；Codex 使用 Skill ZIP，ChatGPT 使用 Plugin ZIP。實際支援狀態、步驟與限制請見 [INSTALLATION.md](INSTALLATION.md) 及 [第一版規格](MANUAL_INSTALL_SPEC.md)。GitHub 與 npx 安裝留待後續。

```powershell
cd 'D:\AI folder\Skill Development\summarize-to-notes-v2'
python .\scripts\build_note.py .\examples\demo-content.json .\demo-note.html
```

用瀏覽器開啟 `demo-note.html`。內容欄位與來源處理規則在 [references/content-contract.md](references/content-contract.md) 與 [references/workflow.md](references/workflow.md)。

`original_text` 僅能填入本次實際取得、且允許保存的完整原文；產生器直接跳脫並附加，並不經 AI 重寫。

## 測試

```powershell
python -m unittest discover -s .\tests -v
```

最近一次結果請見 [TEST_REPORT.md](TEST_REPORT.md)。

## 交付與發布狀態

完整交付 ZIP 包含本 Skill、安裝文件、測試、示範、ChatGPT Project 資源及 `dist/` 內的 Skill ZIP 與 Plugin ZIP。最新版跨平台的實測與未完成項目見 [ISSUE_19_VERIFICATION.md](ISSUE_19_VERIFICATION.md)。發布前審閱內容與已知限制見 [RELEASE_DRAFT.md](RELEASE_DRAFT.md)；公開發布、授權條款和個人 Codex 安裝尚未決定。
