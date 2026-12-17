# 安裝方式與驗證狀態

第一版採 ZIP 手動安裝。基本 HTML 產生器需要 Python 3 並使用標準函式庫；PDF、Word、Excel、Podcast 等來源處理可能需要 `requirements.txt` 中的套件，選用本機 Podcast 語音辨識另需 `requirements-podcast-asr.txt` 與模型。ZIP 手動安裝不需要 Node.js、npm 或 npx。

## Codex：手動解壓 Skill ZIP

將 `summarize-to-notes-v2-skill.zip` 解壓到目標專案的 `.agents/skills/`，完成後應有 `.agents/skills/summarize-to-notes-v2/SKILL.md`。請先確認沒有同名資料夾，以免覆蓋；更新時先自行備份舊版，移除時刪除這個 Skill 資料夾。重新載入 Codex 後以 `$summarize-to-notes-v2` 呼叫。亦可經使用者明確授權安裝至個人 Codex `~/.codex/skills/`；先前版本曾依使用者授權安裝並呼叫；更新後 ZIP 不能因此視為已更新或完成呼叫驗證。

## ChatGPT：上傳 Plugin ZIP

在 ChatGPT 網頁版開啟 Plugins → Add → Upload plugin archive，上傳 `summarize-to-notes-v2-plugin.zip`，在 Plugin 詳細頁選 Connect，再以 Try in chat 開始使用。先前版本曾在本帳號實測上傳、安裝和新對話產生筆記；新版 ZIP 仍需分別驗證。範圍與限制見 [TEST_REPORT.md](TEST_REPORT.md)。帳號權限、掃描結果與 Python 執行能力可能不同。完整交付 ZIP 與 Skill ZIP 不是此步驟的 Plugin ZIP。

## 後續項目

GitHub 遠端發布及 npx 安裝留待後續。Claude Code、Claude 網頁版及 Desktop 的安裝與實際呼叫須分別驗證，不能以其他產品的測試代替。以下舊有資訊保留供參考，非第一版完成條件。使用 npx 的方式另需 Node.js 22.20 以上。詳見 [skills CLI](https://github.com/vercel-labs/skills)。

Windows 使用完整 ZIP 時，建議解壓至較短的路徑；部分深層暫存目錄可能因路徑長度限制而無法完整解壓。

## Claude 網頁版與 Desktop：Skill ZIP

依 [Claude 官方自訂 Skill 說明](https://support.claude.com/en/articles/12512180-use-skills-in-claude)，支援的介面可在 Plugins → Add → Upload plugin 上傳包含 Skill 資料夾的 ZIP；舊介面可能是 Customize → Skills → Upload a skill。不同產品、帳號及方案的入口、執行與檔案權限可能不同。`summarize-to-notes-v2-skill.zip` 的根目錄是 Skill 資料夾，符合官方描述的封裝結構；本版本尚未完成 Claude 上傳、發現、呼叫及 HTML 產生的實測，不能宣稱已支援。

## 本機開發版

在要使用 Skill 的專案目錄執行，請將路徑替換為此 Skill 所在目錄：

```powershell
npx skills add 'D:\AI folder\Skill Development\summarize-to-notes-v2' --skill summarize-to-notes-v2 -a codex claude-code -y --copy
```

專案層級會安裝至 `.agents/skills/summarize-to-notes-v2`（Codex）及 `.claude/skills/summarize-to-notes-v2`（Claude Code）。可用 `npx skills list -a codex claude-code` 檢查；`--copy` 保留獨立副本。全域安裝需使用者明確決定，將指令加上 `-g`。

## GitHub 發布後安裝

Skill 提交並發布至 [sheiwan-droid/summarize-to-notes](https://github.com/sheiwan-droid/summarize-to-notes) 預設分支後，可使用：

```powershell
npx skills add sheiwan-droid/summarize-to-notes --skill summarize-to-notes-v2 -a codex claude-code -y --copy
```

目前遠端預設分支只有 README，尚無 Skill，上述遠端安裝命令尚不能使用，也尚未完成遠端安裝測試。安裝後請重新啟動或重新載入代理程式，並在支援的介面明確指定 `summarize-to-notes-v2`；是否能成功呼叫取決於代理程式及登入狀態。安裝器列出 Skill 不等於已驗證代理程式實際執行。

## ChatGPT Project

請依 [ChatGPT Project 設定指南](chatgpt-project/README.md) 貼上中文指示並個別上傳三個資源檔案。Project 的指示及檔案不代表自動安裝 Agent Skill；Python、來源存取與檔案交付能力取決於當次環境。

## Codex 與 Claude Code Plugin

以下指令以唯一的 `summarize-to-notes-v2` 來源建立兩平台共用的套件。目標資料夾必須不存在或為空；請在專案根目錄執行：

```powershell
python .\summarize-to-notes-v2\scripts\package_plugins.py .\plugin-release
```

`plugin-release/plugins/summarize-to-notes-v2` 同時包含 Codex portable manifest、Codex 相容 manifest、Claude manifest 及單一 `skills/` 資源。`plugin-release/summarize-to-notes-v2-plugin.zip` 是 Plugin 資料夾 ZIP；資料夾內的 `.agents/plugins/marketplace.json` 與 `.claude-plugin/marketplace.json` 是本機 marketplace 範例。

Codex 可在 Plugins Directory 新增本機 marketplace 後安裝，或使用 `codex plugin marketplace add <plugin-release 絕對路徑>` 及 `codex plugin add summarize-to-notes-v2@summarize-to-notes-local`。Claude Code 可使用 `claude plugin marketplace add <plugin-release 絕對路徑>`、`claude plugin install summarize-to-notes-v2@summarize-to-notes-local`；也可用 `claude --plugin-dir <Plugin 資料夾>` 暫時載入。這些安裝指令會改變所選設定環境；使用者應自行選擇安裝範圍。

Claude Desktop 可從 Customize → Plugins → Discover 安裝可用項目，官方亦提供上傳自訂 Plugin 檔案的方式。此 ZIP 是否能被該上傳介面接受、安裝後能否執行本機 Python，尚未實測。Claude Code CLI 的本機 marketplace 也不保證自動出現在 Desktop 的帳號層目錄。此套件尚未公開發布。詳見 [Claude 官方 Plugin 說明](https://support.claude.com/en/articles/13837440-use-plugins-in-claude)。

測試結果與尚未驗證的項目見 [TEST_REPORT.md](TEST_REPORT.md)。
