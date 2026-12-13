# GitHub 發布草稿

此文件供發布前審閱；目前尚未提交或發布，也尚未選定授權條款。

## 建議版本：0.1.0 預覽版

Summarize to Notes V2 將文字與可讀文件整理成互動 HTML 筆記，提供分層閱讀、六種圖解、單字與記憶測驗、原文查閱及三種列印範圍。完整且獲准保存的原文由 Python 直接合併。

交付內容包含標準 Agent Skill、Codex／Claude Code Plugin、本機 marketplace 範例、ChatGPT Project 指示、示範筆記及測試報告。安裝方式與相依條件見 INSTALLATION.md；Project 共用來源並不等同安裝 Skill。

## 已知限制

- Codex 與 Claude Code 的代理端完整呼叫尚未通過；Claude Code 目前沒有可用登入。Claude Desktop 的 Plugin 安裝與呼叫未實測。詳見 Issue #7、#8 及 TEST_REPORT.md。
- GitHub 預設分支尚無 Skill，遠端 npx 安裝尚未驗證；現有安裝命令是發布後的預期用法。
- 實體印表機、真實手機、部分語音裝置及 ChatGPT 產物的瀏覽器互動未完整驗證；不提供未實測的效能數據。
- 授權條款、公開提交與正式發布需依使用者已確認的授權邊界處理。

## 發布前確認

1. 檢查 ZIP、README、示範與測試報告，決定可接受的待驗證項目。
2. 由權利人決定授權條款與是否公開提交／發布；不預設選用授權。
3. 發布後以隔離環境實際測試 GitHub 安裝，再更新安裝文件。
4. 個人 Codex 安裝須另獲使用者明確授權。
