# 測試報告

## Issue #19（2026-12-17，進行中）

- 57 項自動化測試通過，完整交付包含 Skill ZIP 與 Plugin ZIP；隔離 Codex 已以 Skill 名稱實際呼叫並產生 HTML。
- 新版 ChatGPT Plugin 已上傳，測試對話可讀取 Skill，但未能執行 Plugin 內的 Python 程式；Claude 因帳號與環境限制未測。詳見 [ISSUE_19_VERIFICATION.md](ISSUE_19_VERIFICATION.md)。

## Issue #18（2026-12-17）

- 第一版不輸出學習測驗；54 項自動化測試通過，含舊測驗欄位不輸出的回歸測試。
- 兩種真實來源的摘要回查、修正與具體限制見 [ISSUE_18_VERIFICATION.md](ISSUE_18_VERIFICATION.md)。尚未取得可比較的 Token 用量，沒有節省比例或準確率數據。
- 下方為歷次測試紀錄，不代表本版保留當時的測驗或列印入口。

## 第一版 ZIP 手動安裝（2026-12-12）

- 個人 Codex 安裝（2026-12-13）：取得使用者明確授權後，從 Skill ZIP 安裝到 `C:\Users\user\.codex\skills\summarize-to-notes-v2`，確認目標原先不存在、ZIP 無路徑穿越，入口雜湊與來源一致。新啟動的 Codex 代理在乾淨測試專案讀取該個人安裝的 Skill，首次生成因 `default_mode` 無效遭拒，修正後用安裝版 Python 產生器和 `--original-file` 產生 16,237 bytes HTML；獨立解析確認 28 字元原文與文字檔完全一致。此產物的瀏覽器互動未另行驗證。
- 已產生獨立 Skill ZIP 與 Plugin ZIP，兩者的入口、內容契約及產生器逐位元組一致。新增 ZIP 完整性、隔離解壓、執行產生器及既有輸出保護測試；Python 自動測試 19 項通過，打包程式編譯通過。
- Codex：將 Skill ZIP 解壓到隔離測試專案的 `.agents/skills/`，Codex 代理實際讀取安裝版、建立資料，修正一次 PowerShell 檢查語法後執行 Python 與 `--original-file`，產出 12,337 bytes HTML；獨立解析確認 25 字元原文與文字檔一致。這不是全域或日常 Codex 安裝，也不是 ChatGPT ZIP 上傳。
- ChatGPT 網頁帳號實測：使用者手動上傳 Plugin ZIP 後，頁面顯示一個 Skill；按 Connect 後顯示 Plugin installed。從 Try in chat 開啟新對話並指定 Plugin，ChatGPT 回報已讀取 Skill、契約和工作流程，以 Python 3.12.16 執行 `python scripts/build_note.py content.json note.html --original-file original.txt`，輸出 11,856 bytes HTML，並回報 43 字元、129 bytes 原文逐位元組一致。產出的 HTML 已在 ChatGPT 預覽開啟，實際測試學習、原文、快速閱讀模式，展開原文及選擇正確答案取得「答對了！」；未測該產物列印、手機版、語音及所有測驗分支，亦未確認下載至本機。Project 的獨立驗收見 Issue #9。
- GitHub 發布、npx 遠端安裝、Claude 平台驗證留待後續；V1 未覆蓋，不宣稱未實測效能。

## Issue #10：整合與發布交付（2026-12-12）

- 在 Windows 環境重新執行 `python -m unittest discover -s summarize-to-notes-v2\tests -v`，18 項通過；重新以示範 JSON 產生 `demo-note.html`。各功能的既有瀏覽器驗收及列印 PDF 測試詳見下文；本次重新開啟示範時，本機伺服器連線逾時，未取得新的瀏覽器畫面。
- 新增發布草稿及打包程式，ZIP 收錄安裝說明、Project 指示、示範、測試、來源、由相同來源建立的 Plugin ZIP 與本機 marketplace，排除 Python 快取及測試產生的 PDF。已檢查 ZIP 完整性與必要檔案，比對內含 Skill 和 Plugin 資源，解壓後執行產生器，產物與示範 HTML 逐位元組相同。
- Windows 深層沙箱暫存路徑解壓時遇到路徑長度限制；改用較短的專案內暫存路徑後通過。安裝文件已提示使用較短路徑。
- V1 文件仍位於專案根目錄，SHA-256 為 `29fdc7e555e05d165e64f81c7adf6c61bdbd62c44f3755d4309fc0c14ac9e0ec`；本次整合未修改該檔，但缺少初始版本雜湊，不能憑雜湊獨立證明其先前狀態。
- Codex／Claude Code 代理實際呼叫、Claude Desktop 及 GitHub 遠端安裝仍未驗證，Issue #7、#8 保持開啟。公開提交、正式發布、授權條款及個人 Codex 安裝尚未執行；未宣稱效能實測。

## Issue #9：ChatGPT Project 相容版本（2026-12-12）

- 已提供繁體中文 Project 指示與設定指南，使用同一份 `build_note.py`、`content-contract.md`、`workflow.md` 資源，明確要求直接由 Python 合併實際取得且允許保存的原文，並區分 Project 指示與 Agent Skill 安裝。
- 本機 Python 模擬 Project 資源以單一平面目錄提供：逐一讀取三個資源與範例、執行產生器並生成 HTML；測試含 HTML 注入字串、原文換行及特殊字元，確認被安全跳脫、解碼後原文一致。此為本機測試，不代表 ChatGPT Project 自動具備這些能力。
- Python 自動測試 18 項通過。本機已產生 `chatgpt-project/demo-project-note.html`，以自行編寫的測試原文使用 `--original-file` 合併。
- ChatGPT Project 實測：在獨立測試 Project 的對話中附加 `build_note.py`、`content-contract.md`、`workflow.md`。ChatGPT 回報讀取三個檔案，使用 Python 3.13.5 執行 `python build_note.py content.json note.html --original-file original.txt`，結束代碼為 0；其檢查報告顯示 53 字元原文逐字比對一致。產出的 `note.html` 已在 ChatGPT 預覽顯示。
- Project 新對話驗證：三個檔案已加入共用來源，另開新對話後 ChatGPT 回報三者可讀取並成功執行 `build_note.py --help`；報告的 SHA-256 開頭與本機檔案相符。Project 來源不代表自動安裝 Skill。
- 下載驗證：使用者完成下載後，本機 `D:\System\Downloads\note.html` 存在，大小 12,739 bytes；以 Python 解析 HTML 原文區塊，確認 53 字元與測試原文逐字一致。
- 限制：ChatGPT 執行環境內瀏覽器載入被政策阻擋，互動操作未在此次產物上完成驗證；PDF／網頁原文抽取也未實測。

## Issue #8：Codex 與 Claude Code Plugin（2026-12-12，尚未完成）

- Codex 代理補測：在隔離專案明確指定先前隔離安裝的 Plugin 快取路徑，代理實際讀取其中的 Skill 和契約、執行其 Python 產生器，透過 `--original-file` 生成 15,211 bytes HTML；獨立解析確認 36 字元原文逐字一致。第一次產生因 `sections[].body` 使用字串而失敗，修正為陣列後成功；已在主要內容契約明確寫出型別。此測試透過明確路徑指定，不證明新代理透過 Plugin 命名空間自動發現或呼叫該 Skill，且使用的是修正文案之前的隔離快取。
- Plugin 打包不再包含需要其他發布腳本的 `package_release.py`；針對 Plugin ZIP 公開內容的測試先失敗、修正後通過，最終完整 Python 單元測試 18 項通過、Python 編譯通過。新 ZIP 由目前來源建立，與舊隔離安裝的快取分開。
- 新增封裝程式，由同一份 Skill 產生 portable Codex manifest、Codex 相容 manifest、Claude manifest、兩種本機 marketplace 與 Plugin ZIP；套件內只有一份 Skill 資源。
- Python 自動測試 17 項通過，包括核對兩平台身分與版本、ZIP 內檔案和原始 Skill 一致、解壓後實際產生 HTML、避免覆寫非空輸出目錄。
- Claude Code 2.1.341 的 `plugin validate --strict` 對最終 Plugin 和 marketplace 均回報通過；此為 manifest 驗證。該工具另提示公開 Plugin Directory 投稿需要授權條款及較長的 README，並建議提供圖示；未自行替使用者決定授權條款，亦未宣稱已可投稿。
- 在獨立測試設定中，Codex CLI 加入本機 marketplace、安裝並列出 Plugin；Codex app-server `skills/list` 發現已啟用、名稱包含 Plugin 命名空間的 Skill。Claude CLI 以獨立 `CLAUDE_CONFIG_DIR` 安裝並列出 Plugin，`plugin details` 顯示一個 Skill。隔離安裝使用的產物與最終產物的 Skill 及 manifest 一致，最終產物僅調整 Plugin README。
- 尚未通過：Claude Code 因使用者決定暫不付費，尚無可用登入，未實際呼叫 Plugin Skill；Codex 實際 Plugin 呼叫亦未完成。Claude Desktop 的 Plugin 上傳、安裝與呼叫未實測。此 Issue 持續開啟。

## Issue #7：標準 Skill 與 npx 安裝（2026-12-11，尚未完成）

- 使用者重新啟動 Windows 與 ChatGPT 後，未加臨時覆寫的 Codex 沙箱探針輸出 `RESTART_CHECK_OK`、結束碼 0，沙箱日誌顯示 `Windows sandbox selection: mxc`；此為新啟動的 CLI 探針，不能單獨證明所有既有桌面程序均已重新載入設定。
- 在同一桌面工作階段，透過本機迴圈 HTTP 伺服器以 ChatGPT 內建瀏覽器開啟隔離 Codex 產生的 `persistent-check.html`；實際切換快速閱讀、學習及原文模式，展開原文、選擇正確答案取得「答對了！」、使用目錄跳至深入理解，並確認深色模式與字級 17px。此次未重測列印、手機、語音或其他題目的全部分支；先前列印測試見 Issue #6。
- 依客服建議，在保留 `windows.sandbox = "elevated"` 下啟用 `features.prefer_mxc = true`，已先備份 Codex 設定。未加臨時覆寫的沙箱探針成功、結束碼 0；使用新啟動的 `codex exec` 在隔離專案實際呼叫已複製安裝的 Skill，讀取契約、建立 JSON，並以 `--original-file` 成功產生 14,869 bytes HTML。獨立解析確認 35 字元原文與文字檔一致。該次 HTML 瀏覽器互動未驗證；Codex CLI 將 prefer_mxc 標為開發中功能，原 elevated 路徑仍未修復。現有桌面程序是否已重新載入設定尚待確認。
- 客服建議的 MXC 測試（2026-12-12）：設定檔仍為 `windows.sandbox = "elevated"`；使用單次 `-c windows.sandbox=mxc` 執行 `codex sandbox --include-managed-config --permission-profile :workspace -- cmd.exe /d /c echo MXC_OK`，輸出 `MXC_OK`、結束碼 0。沒有更改永久設定。
- 單次 MXC 模式下在隔離測試專案以 `codex exec` 實際呼叫複製安裝的 `$summarize-to-notes-v2`；代理讀取工作流程和內容契約、建立 JSON 與原文檔，第一次因相對路徑錯誤失敗，修正後執行產生器及 `--original-file` 成功，產出 14,324 bytes HTML。獨立以 Python 解析 HTML，確認原文與文字檔 45 字元逐字一致。這是 MXC 模式下的代理實測；預設 elevated 模式仍未修復，本次未重跑 npx 安裝，也未驗證瀏覽器互動。
- 2026-12-12 Codex 重新驗證：在 `.task-deps/codex-free-validation/.agents/skills/summarize-to-notes-v2` 以複製方式隔離安裝，入口 SHA-256 與來源一致。由目前執行環境直接執行隔離副本的產生器成功，輸出與示範 HTML SHA-256 一致；這不是代理完成任務的證據。
- 使用既有 ChatGPT 登入執行 `codex exec` 並指定 `$summarize-to-notes-v2`：代理辨識到 Skill 並嘗試讀取參考文件，但其程序啟動服務回報 `app runtime provisioning service is unavailable`，未能讀取文件、執行產生器或完成代理端到端呼叫。未安裝至使用者全域 Skill 目錄；本次未重新執行 npx 安裝。
- 後續環境診斷：`codex doctor` 回報 elevated Windows sandbox provisioning 不完整或過期；Codex Sandbox Service 顯示執行中，`OpenAI.CodexPrimaryRuntime.v26-1209-1414-0` 的 AppX 狀態為 `NotAvailable`，登入及網路診斷通過。尚未證明執行套件狀態是根因。嘗試 `codex sandbox setup --elevated --current-user` 前，自動審查因可能持續變更 Windows 安全性、帳號或網路規則而拒絕；該修復指令沒有執行，代理驗證仍待完成。
- 使用者明確授權後，先執行官方修復指令，得到需要提升權限；透過 Windows 管理員程序重試後，助手回報 `orchestrator_helper_exit_nonzero`（結束碼 1）。重新診斷仍為設定不完整，沙箱日誌指出 protected Core 註冊缺失或過期；Windows AppX 事件記錄同一 runtime 因使用中而移除失敗（`0x80073D02`）。未證明重開機可修復，尚未重新執行代理驗收。
- Windows 重開機後重試官方修復仍為 `orchestrator_helper_exit_nonzero`。檢查發現新 runtime `26.1210.742.0` 為 `Ok`，但舊版 `26.1209.1414.0` 仍為 `NotAvailable`；後續隔離 `codex exec` 實際命令仍指向舊版，並再次回報 provisioning service 無法使用，未產生 HTML。新 runtime 出現不代表此程序已切換或修復成功。
- 使用者完全關閉並重新開啟 Codex 後重驗：隔離 Skill 入口與來源雜湊一致，但 `codex exec` 仍嘗試使用舊版 runtime，無法啟動命令、讀取參考文件或產生 HTML。`codex doctor` 仍回報 Windows 沙箱設定不完整；它顯示有桌面版更新，桌面應用程式的更新檢查則回報目前發行通道已是最新，兩者結果不一致。
- skill-creator 的 `quick_validate.py`：通過；PyYAML 以隔離方式提供，未安裝至使用者全域 Python。
- skills CLI 1.10.1：由本機路徑以 `--copy` 安裝至乾淨測試專案的 `.agents/skills/summarize-to-notes-v2` 與 `.claude/skills/summarize-to-notes-v2`，兩份副本皆包含入口、三份參考文件及產生器，並成功各自產生示範 HTML。
- CLI `skills list` 列出 Codex 與 Claude Code 目標；`skills use` 成功輸出 Skill 指示及資源目錄。隔離的 Codex app-server `skills/list` 回傳此 Skill 為已啟用的 repo 範圍 Skill。這些結果不代表兩個代理程式已實際依 Skill 完成任務。
- `python -m unittest discover -s summarize-to-notes-v2\tests -v`：15 項通過，包含複製資源至含空格路徑後從不同工作目錄執行的測試。
- 2026-12-12 補測：官方 Claude Code 2.1.341 已下載至隔離暫存目錄並可啟動；以隔離設定呼叫 Skill 時回報 `Not logged in`，尚未完成 Claude 代理執行。
- 使用現有登入在隔離專案執行 `codex exec` 並明確指定 Skill，Codex 辨識了安裝路徑；但執行階段的程序啟動服務不可用，無法讀取資源或產生 HTML，因此代理端到端呼叫仍未通過。
- 後續重試：隔離和預設 Claude Code 的 `auth status` 均回報 `loggedIn: false`；Codex 再次辨識 Skill，但程序啟動服務仍不可用，非互動式授權請求亦失敗。兩個代理的完整呼叫仍待重驗。
- 遠端預設分支目前只有 README，遠端安裝尚未驗證；本機改動尚未提交或推送。沒有執行使用者的全域安裝。

## Issue #6：三種獨立列印（2026-12-11）

Windows Chrome 列印預覽實測摘要、完整筆記及原文：摘要僅有重點；完整筆記包含圖解、單字詳解與例句、測驗及其他筆記，不含原文；原文預覽展開並顯示完整示範原文。另以缺少原文的測試資料確認原文預覽顯示「權限未確認，無法保存原文」。取消預覽後確認原文閱讀模式與原本收合狀態恢復。修正完整筆記原先漏印收合的單字詳解與例句後，重新檢查預覽確認已顯示。未實際送印至印表機，列印完成後的狀態恢復未以實體列印驗證。

修正後執行 `python -m unittest discover -s summarize-to-notes-v2\tests -v`，14 項通過；此測試集未自動化瀏覽器列印預覽。

補充完成列印驗證：在 Windows Chrome 的學習模式下，先展開第一題參考答案，其他三個 details 收合，再以「列印完整筆記」及「另存為 PDF」完成輸出。存檔前後的模式皆為 `mode-study`，四個 details 狀態皆為 `[true, false, false, false]`，列印範圍標記已清除；PDF 實際存檔 291852 bytes。此為 PDF 列印流程，未實測實體印表機。

測試日期：2026-12-11（Asia/Taipei）

## Issue #2 補充測試

執行 `python -m unittest discover -s summarize-to-notes-v2\tests -v`：7 項通過。覆蓋無效巢狀型別、輸入錯誤保留既有輸出、缺少原文的原因，以及 Python 從 UTF-8 檔案直接合併包含換行與 HTML 字元的原文。既有 V1 來源未修改。此結果不代表已完成瀏覽器、列印或安裝驗收。

### Issue #2 Chrome 驗收

以本機伺服器開啟測試筆記：標題與摘要中的 HTML 標籤顯示為文字；`javascript:` 來源沒有變成連結；原文位於筆記最後、初始收合，展開後文字及換行與測試資料一致。DOM 檢查未產生注入的圖片或額外腳本。另以 Chrome 開啟示範筆記，確認標題、來源、摘要及內容可閱讀。上述僅驗證 #2 範圍；列印、手機、安裝與其他互動功能仍由後續項目驗證。

### Issue #3 閱讀模式驗收

Python 自動測試 8 項通過。Chrome 實測快速閱讀、學習與原文模式；快速目錄兩個示範連結能切換至學習模式並顯示目標。以 Enter 操作原文模式、深色、字級及目錄，確認狀態變化。在 390×844 模擬視窗中，畫面截圖確認導覽、摘要、目錄與原文模式無遮擋；深色模式來源文字與選取按鈕對比經調整後重驗。單字表在視覺檢查中發現欄位過窄，已調整為橫向捲動；調整後 DOM 測得容器 334px、表格 600px、橫向捲動啟用，頁面寬度 375px。調整後的表格截圖逾時，非真實手機實測。列印與其他功能由後續工作驗證。

### Issue #4 圖表與 V1 區塊驗收

Python 自動測試 12 項通過，新增階層循環與缺失父節點、表格欄數、正負數、缺資料區塊省略，以及 V1 圖解與純條列測試。Chrome 開啟示範筆記，確認六種圖表、對照表、事實、概念、記憶輔助及行動建議顯示，並實際展開記憶題；以頁面元素位置確認正值在零軸右側、負值在左側。V1 原始文件未修改，單字與列印功能仍由後續 Issue 驗收。

### Issue #5 單字與互動測驗

Python 自動測試 14 項通過。Chrome 實測單字點擊展開中文解釋與例句、缺少英文語音的提示、鍵盤展開、選擇題答對與答錯、參考答案及自由作答。以受控語音替身在瀏覽器驗證有可用語音時送出正確文字，及缺少日語語音時提示；替身不實際發聲，實際裝置發聲品質未驗證。390×844 模擬視窗實際選答並顯示答對回饋，頁面寬度檢查無整體橫向溢出；截圖逾時，未進行真實手機實測。

## 執行結果

| 項目 | 結果 | 證據 |
|---|---|---|
| 示範資料端到端產生 | 通過 | 成功產出 `demo-note.html`（8,814 bytes） |
| 自動化單元測試 | 通過 | 3/3 通過，耗時 0.443 秒 |
| 六種圖表與測驗/原文存在性 | 通過 | `test_demo_all_features` |
| HTML/URL 安全跳脫 | 通過 | `test_escapes_script_and_bad_url` |
| 非法數據圖值拒絕 | 通過 | `test_rejects_bad_chart_number` |
| Python 編譯 | 通過 | `py_compile` 無輸出且結束成功 |
| 原廠 skill validator | 未執行 | 目前 Python 環境缺少 `yaml`（PyYAML），validator 無法啟動；未為此安裝相依套件。 |

## 實測範圍與限制

本報告只記錄上述本機自動測試。未宣稱載入效能、列印實體裝置、瀏覽器語音可用性或所有行動瀏覽器相容性為實測結果。互動按鈕的程式碼已產出，仍建議安裝後以目標瀏覽器進行人工驗收。
