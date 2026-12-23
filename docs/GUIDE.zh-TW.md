# 專案導覽

版本 1.2（2026-12-24）。本文件說明本儲存庫的組成與運作方式。細節見 `README.md` 與 `docs/USAGE.zh-TW.md`。文件內不列會隨變更而改變的測試數量，數量以最近一次 CI 結果為準。

## 一、概要

本專案以 Python、pytest、requests 為兩個對象撰寫自動化測試：公開示範 API（JSONPlaceholder）與本機自製的訂位服務。測試由 GitHub Actions 在 Python 3.11 與 3.13 自動執行並產生報告。每次修改須先寫下預期變更、通過檢查，經合併請求（PR）與人工合併後才進入 `main`。

## 二、三層結構

| 層 | 內容 | 回答的問題 |
|---|---|---|
| A 作品本體 | `app/`、`tests/`、`utils/`、`data/`、`docs/test_plan.md`、`tests.yml` | 測了什麼、結果如何 |
| B 輔助工具 | `tools/explore_api.py`、`tools/traceability/`、`tools/status_page/` | 如何記錄 API、比對測試計畫、發布結果 |
| C 變更管控 | `tools/alaakita/`、`alaakita-gate.yml`、`.alaakita/` | 修改如何確認無誤後才合併 |

C 與 A 只在 `tests.yml` 與必要檢查處相接。測試怎麼跑由 A 的 `tests.yml` 負責，C 不執行作品本體的測試。

```mermaid
flowchart TB
  subgraph A["A 作品本體：測了什麼"]
    A1["app/　tests/　utils/　data/"]
    A2["docs/test_plan.md"]
    A3["tests.yml：執行測試"]
  end
  subgraph B["B 輔助工具：記錄、比對、發布"]
    B1["explore_api.py"]
    B2["traceability/"]
    B3["status_page/"]
  end
  subgraph C["C 變更管控：改得安全"]
    C1["tools/alaakita/"]
    C2["alaakita-gate.yml"]
    C3[".alaakita/"]
  end
  B2 -->|"比對"| A1
  B2 -->|"比對"| A2
  B3 -->|"讀取測試結果"| A3
  C1 -->|"必要檢查"| A3
  style A fill:#F1EFE8,stroke:#5E5E5E,color:#2C2C2C
  style B fill:#F1EFE8,stroke:#5E5E5E,color:#2C2C2C
  style C fill:#F1EFE8,stroke:#5E5E5E,color:#2C2C2C
```

## 三、目錄用途

| 位置 | 內容 |
|---|---|
| `app/` | `booking_service.py`：訂位規則與 SQLite 儲存；`booking_server.py`：HTTP 層，僅供測試 |
| `tests/` | pytest 測試。Test ID 前綴：POS、BND、NEG、ERR、REP（JSONPlaceholder）、BKG（訂位服務），另有冒煙測試 |
| `utils/` | `api_client.py`：請求封裝；`config.py`：設定 |
| `data/` | 測試資料 |
| `tools/explore_api.py` | 記錄實際 API 回應，產生觀察紀錄（見 `docs/observations/`） |
| `tools/traceability/` | `trace_summary.py`：比對測試計畫與測試的 Test ID |
| `tools/status_page/` | `build_status.py`：產生以 GitHub Pages 發布的測試狀態頁 |
| `tools/alaakita/` | `gate.py`、`path_check.py`、`verify.py`、`ship.py`、`studio.py`、`doctor.py`、`lesson_counter.py` 與其測試 |
| `.alaakita/` | `gate.txt`：擋關設定；`expect.txt`：本次預期變更；`required_checks.txt`：必要檢查名稱 |
| `.github/workflows/` | `tests.yml`、`alaakita-gate.yml` |
| `docs/` | 測試計畫、API 觀察紀錄、使用手冊、概覽圖 |
| 根目錄 | `AGENTS.md`：程式代理作業規則；`pytest.ini`；`requirements.txt` |

## 四、一次變更如何進行

```mermaid
flowchart TB
  S1["1. start：開分支、寫範本<br/>cmd_start"]:::auto
  S2["2. 寫下預期變更<br/>編輯 expect.txt"]:::manual
  S3["3. 修改檔案<br/>依預期清單修改"]:::manual
  S4["4. submit：擋關通過才送出<br/>cmd_submit、local_gate"]:::auto
  subgraph CI["5. GitHub 自動檢查（三項皆需通過）"]
    K1["Python 3.11<br/>tests.yml"]:::auto
    K2["Python 3.13<br/>tests.yml"]:::auto
    K3["gate<br/>run_gate"]:::auto
  end
  S6["6. 檢視並合併<br/>在 GitHub 上人工合併"]:::manual
  S7["7. finish：收尾<br/>cmd_finish"]:::auto
  S1 --> S2 --> S3 --> S4
  S4 --> K1 & K2 & K3
  K1 & K2 & K3 --> S6
  S6 --> S7
  CI -->|"失敗"| S3
  classDef manual fill:#EEEDFE,stroke:#534AB7,color:#3C3489
  classDef auto fill:#E1F5EE,stroke:#0F6E56,color:#085041
  style CI fill:#F1EFE8,stroke:#5E5E5E,color:#2C2C2C
  %% linkStyle 的編號為連線的書寫順序；在「失敗」連線之前增減連線時，須同步調整編號
  linkStyle 10 stroke:#E24B4A,stroke-width:2px
```

紫色為人工操作，青色為自動執行。本機擋關未通過時，不會 commit 與推送。圖中函式名稱為各指令的入口，逐行呼叫關係以原始碼為準。

| 指令 | 入口函式 |
|---|---|
| `ship.py start` | `cmd_start` |
| `ship.py submit` | `cmd_submit`、`local_gate` |
| `ship.py finish` | `cmd_finish` |
| `gate.py` | `main`、`run_gate` |
| `studio.py` | `main`、`Studio` 類別 |

`studio.py` 將 start、submit、finish 做成本機網頁，功能相同，沒有合併按鈕。

### 各步驟的操作與畫面

指令皆在專案根目錄的 PowerShell 執行，以 `.\.venv\Scripts\python.exe` 呼叫直譯器（`docs/USAGE.zh-TW.md` 第 4 節）。下列畫面為實際執行的輸出；`<分支名稱>`、`<編號>` 為依情形替換的部分。

**1. `start`：開分支**

```
.\.venv\Scripts\python.exe tools/alaakita/ship.py start <分支名稱>
```

分支名稱例如 `docs/readme-update`。工作樹須乾淨（未追蹤的檔案也算）。成功時顯示：

```
已從最新 main 建立分支:<分支名稱>
下一步:
  1. 先在 .alaakita/expect.txt 寫下這次的預期
  2. 修改內容
  3. python tools/alaakita/ship.py submit "commit 訊息"
```

提示中的 `python` 在本專案以 `.\.venv\Scripts\python.exe` 呼叫。此時 `.alaakita/expect.txt` 只剩範本。

**2. 寫下預期變更**

編輯 `.alaakita/expect.txt`，在範本註解之後寫規則，格式與意義見第六章。沒有任何規則時，`submit` 會被擋下。

**3. 修改檔案**

依預期清單修改。修改後可用下列指令確認範圍：

```
git status --short
git diff --numstat
```

`git status --short` 每個修改的檔案一行（` M` 開頭表示已修改）；`git diff --numstat` 每個檔案一行，第一欄為新增行數，第二欄為刪除行數，例如 `1       1       README.md`。

**4. `submit`：送出**

```
.\.venv\Scripts\python.exe tools/alaakita/ship.py submit "<英文動詞開頭的提交訊息>"
```

提交訊息須加引號。以只改文件的變更為例，成功時顯示：

```
[1/4] 本機擋關(對照 main 分岔點 <提交代碼>)
      通過
[2/4] commit 並推送
      commit:3 個檔案
[3/4] 建立或更新 PR
      已建立:https://github.com/alaakita-code/api-test-portfolio/pull/<編號>
[4/4] 等待 GitHub 檢查
  ⏭️ Status page
  ⏭️ Status page
  ✅ Tool tests (observe)
  ✅ Python 3.11
  ✅ Python 3.13
  ✅ gate
  ✅ Tool tests (observe)
  ✅ Python 3.11
  ✅ Python 3.13

全部通過。請到 GitHub 看 Files changed,內容正確再按 Merge pull request:
  https://github.com/alaakita-code/api-test-portfolio/pull/<編號>
合併後執行:python tools/alaakita/ship.py finish
```

說明：

- 同一項檢查出現兩次，是因為推送與合併請求各觸發一次工作流程；`gate` 只在合併請求觸發。
- 只改文件時，`Status page` 顯示略過（⏭️），屬正常。
- 輸出約需數分鐘；任一步失敗時的處理見第十章。

**5. GitHub 自動檢查**

由 `submit` 在 [4/4] 等待，不需另外操作。必要檢查為 `Python 3.11`、`Python 3.13`、`gate`，全部通過才可合併。

**6. 檢視並合併**

在 `submit` 輸出的連結開啟合併請求頁面：

1. 開啟 **Files changed**，確認檔案數量與內容符合預期清單。
2. 按綠色的 **Merge pull request**，再按 **Confirm merge**。
3. 頁面顯示紫色的 **Merged**，並顯示遠端分支已刪除。

合併後，`main` 上會再跑一次 `API tests` 與 `AlaAkita Gate`，可在 Actions 頁面查看。

**7. `finish`：收尾**

```
.\.venv\Scripts\python.exe tools/alaakita/ship.py finish
git status --short
git log --oneline -1
```

成功時顯示：

```
已收尾:回到 main 並同步,分支 <分支名稱> 已刪除。
```

`git status --short` 沒有輸出，表示工作樹乾淨；`git log --oneline -1` 顯示該次合併提交，並帶有 `(HEAD -> main, origin/main, origin/HEAD)`，表示本機與遠端 `main` 一致。

### submit 的內部順序

`submit` 依序做四件事。第 1 步未通過時停止，不會 commit 與推送；第 4 步有檢查失敗時，修正後再執行一次 `submit`，會沿用同一個合併請求。失敗後的判斷與處理見第十章。

```mermaid
flowchart TB
  P0["ship.py submit<br/>cmd_submit"]:::plain
  P1["1. 本機擋關<br/>local_gate → run_gate"]:::auto
  P1X["不通過：停止<br/>沒有 commit、沒有推送"]:::stop
  P2["2. commit 並推送<br/>git add -A、commit、push"]:::auto
  P3["3. 建立合併請求<br/>內文帶入 expect.txt 規則"]:::auto
  P4["4. 等待 GitHub 檢查<br/>poll_checks"]:::auto
  P4X["有檢查失敗<br/>修正後再執行 submit"]:::stop
  P5["5. 人工合併，再執行 finish<br/>cmd_finish"]:::manual
  P0 --> P1
  P1 --> P2
  P1 -->|"失敗"| P1X
  P2 --> P3
  P3 --> P4
  P4 -->|"失敗"| P4X
  P4 --> P5
  classDef plain fill:#EFEFEF,stroke:#5E5E5E,color:#2C2C2C
  classDef auto fill:#E1F5EE,stroke:#0F6E56,color:#085041
  classDef manual fill:#EEEDFE,stroke:#534AB7,color:#3C3489
  classDef stop fill:#FCEBEB,stroke:#A32D2D,color:#791F1F
```

青色為自動執行，紫色為人工操作，紅色為停止或失敗。

## 五、檢查與合併規則

| 檢查 | 來源 | 內容 | 必要 |
|---|---|---|---|
| `Python 3.11`、`Python 3.13` | `tests.yml` 的 `test` 工作 | 安裝相依套件、執行各工具單元測試與 pytest、產生報告 | 是 |
| `gate` | `alaakita-gate.yml` | 路徑比對與 `gate.txt` 中的測試指令 | 是 |
| `Tool tests (observe)` | `tests.yml` 的 `tool-tests` 工作 | `tools/alaakita` 單元測試，僅觀察，失敗不阻擋 | 否 |
| `Status page` | `tests.yml` 的 `status-page` 工作 | 僅於 `main` 發布測試狀態頁，PR 時略過 | 否 |

`main` 受 GitHub 規則集 `alaakita-gate` 保護：禁止刪除、禁止非快轉更新、必須經 PR、三項必要檢查全部通過才可合併，無繞過名單。`tests.yml` 於每次推送、每次 PR、每週排程與手動時執行；排程與手動執行沒有比較基準，會略過路徑比對。

## 六、預期變更清單

`.alaakita/expect.txt` 每行一條規則，`#` 開頭為註解：

| 規則 | 意義 |
|---|---|
| `+ 檔案 :: 文字` | 該文字在檔案中的出現次數必須增加 |
| `- 檔案 :: 文字` | 該文字原本存在，必須消失 |
| `= 檔案 :: 文字` | 該文字必須在變更前後都存在 |

文字中不得含 `<…>` 範本欄位或 ` :: `。實際改動與預期不符時，擋關失敗。

## 七、對外說明要點

三十秒版：對公開 API 與自製訂位服務撰寫 pytest 自動化測試，CI 於兩個 Python 版本執行並發布報告；修改須先宣告預期、通過檢查與人工合併，`main` 不能直接推送。

| 問題 | 回答依據 |
|---|---|
| 為何需要擋關流程 | `main` 受規則集保護；預期與實際差異不符、或必要檢查未通過，無法合併 |
| 被測 API 為第三方，失敗如何判斷 | 紅燈可能是 API 無法連線而非缺陷，先看報告；每週排程用於偵測 API 本身的變化 |
| 工具單元測試為何只觀察 | `Tool tests (observe)` 目前僅觀察，轉為必要檢查之條件見 USAGE 第 13 節 |

## 八、限制與尚未執行

- `lesson_counter.py` 僅通過單元測試，未以實際資料執行（USAGE 14.5）。
- `verify.py` 用於檢查單檔 HTML 成果；本專案無單檔 HTML，未使用。
- 本機完整擋關受 Windows PATH 長度影響（USAGE 14.3）。
- `Tool tests (observe)` 轉為必要檢查之條件尚未定案（USAGE 第 13 節）。
- 被測的公開 API 為第三方服務，可用性不受本專案控制。

## 九、名詞

| 名詞 | 意義 |
|---|---|
| 擋關（gate） | 合併前自動執行的路徑比對與測試 |
| 預期變更清單 | `expect.txt`，修改前先寫下的規則 |
| 必要檢查 | 未通過就不能合併的檢查 |
| 觀察工作 | 只記錄結果、不阻擋合併的工作 |
| 冒煙測試 | 快速確認基本功能可用的測試 |
| 合併請求（Pull Request，PR） | 在 GitHub 上提出的合併申請，檢查結果與合併按鈕都在該頁面 |
| 分支 | 與 `main` 分開的修改線；每一筆變更各開一條，合併後刪除 |

## 十、疑難排解

本章整理 `submit` 過程中出現的失敗與提醒。測試失敗的分類見 `docs/USAGE.zh-TW.md` 第 8 節與 13.3，本章只處理「提交流程」本身。

### 失敗後的處理順序

```mermaid
flowchart TB
  F0["submit 顯示失敗<br/>看訊息開頭是 [1/4] 還是 [4/4]"]:::plain
  F1["[1/4] 本機擋關失敗<br/>沒有 commit、沒有推送"]:::stop
  F2["[4/4] GitHub 檢查失敗<br/>已推送，合併請求已建立"]:::stop
  F3["看標示失敗的那一列<br/>路徑檢查或測試指令"]:::manual
  F4["點「失敗詳情」連結<br/>開啟 Actions 的紀錄"]:::manual
  F5["找出原因，修正檔案<br/>特殊情形見「特殊狀況」"]:::manual
  F6["再執行一次 submit<br/>沿用同一個合併請求"]:::auto
  F0 --> F1 & F2
  F1 --> F3
  F2 --> F4
  F3 --> F5
  F4 --> F5
  F5 --> F6
  F6 -->|"仍失敗"| F0
  classDef plain fill:#EFEFEF,stroke:#5E5E5E,color:#2C2C2C
  classDef auto fill:#E1F5EE,stroke:#0F6E56,color:#085041
  classDef manual fill:#EEEDFE,stroke:#534AB7,color:#3C3489
  classDef stop fill:#FCEBEB,stroke:#A32D2D,color:#791F1F
```

重新送出時，在專案根目錄執行與第一次相同的指令即可（提交訊息可沿用）：

```
.\.venv\Scripts\python.exe tools/alaakita/ship.py submit "<提交訊息>"
```

「失敗詳情」連結會印在 `submit` 的輸出中，複製到瀏覽器開啟。

一般的失敗依下列各表處理。由環境或檢查本身造成、無法依一般方式處理者，列於本章「特殊狀況」，依當時的實際狀況決定處置並記錄，不視為一般流程的一部分。

### 一開始就停止

訊息開頭為 `[停止]`。

| 訊息 | 原因 | 處理 |
|---|---|---|
| 找不到 GitHub CLI(gh) | 電腦沒有 `gh` | 依訊息安裝，重開 PowerShell 後執行 `gh auth login` |
| 目前在 main，請先用 ship.py start 開分支 | 在 `main` 上直接送出 | 程式已停止，沒有提交。不要在 `main` 上提交；修改的處理方式待確認，見本章「待確認」 |
| 請提供 commit 訊息 | 指令缺少訊息 | 例如 `submit "Update README"` |
| 目前不在 git repo 裡 | 資料夾不對 | 回到專案根目錄 |
| 這個 repo 沒有 .alaakita/gate.txt | 資料夾不對，或擋關設定不存在 | 確認位於專案根目錄 |

### 本機擋關失敗

訊息為 `[1/4]`，輸出為擋關報告，失敗的列標示 ❌。

| 輸出中的字樣 | 代表什麼 | 處理 |
|---|---|---|
| 預期檔沒有任何規則 | `expect.txt` 仍是範本 | 先寫規則，再改檔案 |
| 預期檔第 N 行格式錯誤、沒有標記內容 | 該行不是以 `+ `、`- `、`= ` 開頭，或後面沒有內容 | 依行號修正 |
| 修改後找不到檔案 | 規則的檔案路徑有誤，或檔案未建立 | 核對路徑 |
| 修改前就已存在，次數沒有增加 | 標記在修改前已存在，不能證明有改動 | 改用只會出現在本次新增內容的文字 |
| 修改前就不存在，這條規則無法證明任何事 | `-` 規則的標記原本就沒有 | 修正或刪除該規則 |
| 沒有任何檔案變動 | 只改了 `expect.txt`，其他檔案沒有變動 | 確認要改的檔案已存檔 |
| 大小檢查：異常縮水 | 某個檔案縮到舊版的一半以下 | 先確認是否誤刪內容；確認屬正當縮減而檢查本身不合理時，屬特殊狀況，見「特殊狀況」 |
| 找不到預期檔、有比較基準卻沒有預期檔 | `.alaakita/expect.txt` 不存在 | 補回 |
| test … exit N | `gate.txt` 所列測試失敗 | 依輸出尾段修正；`cmd.exe` 無法解析 `python` 時見 `docs/USAGE.zh-TW.md` 14.3 |

### 推送與 GitHub 檢查階段

| 訊息 | 處理 |
|---|---|
| 指令失敗：git push、gh pr create | 本機擋關已通過，問題在推送或建立合併請求。程式只轉出 git 或 gh 的原文，原因待確認，依原文處理 |
| 沿用既有 commit、沿用既有 PR、`Status page` 略過 | 正常訊息，不是問題 |
| 逾時、缺少必要檢查 | 檢查沒有出現，不算通過。預設等待 900 秒，可由環境變數 `SHIP_TIMEOUT_SECONDS` 調整。到 Actions 頁面確認工作流程是否執行 |
| 檢查失敗，連結為「失敗詳情」 | 開啟連結查看紀錄。`Python 3.11`、`Python 3.13` 依 `docs/USAGE.zh-TW.md` 13.3 判讀；`gate` 與本機擋關相同 |

依程式碼，`submit` 在任何一項檢查失敗時都判定為未全綠，包含 `Tool tests (observe)`；GitHub 是否仍允許合併，以合併請求頁面為準，待確認。

### 已踩過的情形

| 情形 | 現象與處理 | 出處 |
|---|---|---|
| 未追蹤的檔案 | `start` 要求工作樹乾淨，未追蹤檔案也算；`git add -A` 會一併加入。要使用的外部檔案放在儲存庫之外 | USAGE 14.4 |
| `start` 重設 `expect.txt` | 開分支後 `expect.txt` 只剩範本。要套用含 `expect.txt` 的修補檔時，先 `git restore .alaakita/expect.txt` | USAGE 14.4 |
| `expect.txt` 規則變少 | 舊版大小檢查把每次重寫的 `expect.txt` 也納入，規則少於上一次的一半時被擋。`path_check.py` v1.3 起以 `--shrink-ignore` 排除該檔，其他檔案照常檢查 | 合併請求 #46 |
| 分支落後 `main`，兩邊都改過 `expect.txt` | 接上最新 `main` 會衝突。改從最新 `main` 開新分支，以 `git checkout 舊分支 -- 檔案` 取回需要的檔案 | 本章 |
| 中文亂碼 | 兩種情形。其一，設定檔含中文時，Windows 預設編碼非 UTF-8，安裝工具讀取會解碼錯誤，故 `requirements.txt`、`pytest.ini`、`.gitignore` 的註解只用英文。其二，終端機顯示中文為亂碼：`tools/alaakita` 的程式以 `_fix_console` 將自身輸出設為 UTF-8；自行撰寫的腳本需先執行 `[Console]::OutputEncoding = [System.Text.Encoding]::UTF8`（此項為作業經驗，USAGE 未記載） | USAGE 7.3 |
| 指令與路徑寫法 | 指令以 PowerShell 為例，皆於專案根目錄執行，並以 `.\.venv\Scripts\python.exe` 呼叫直譯器，路徑以 `.\` 起始；`submit` 的提交訊息須加引號 | USAGE 第 4 節 |
| 送出順序 | 正確順序為 `start`、寫 `expect.txt`、改檔、`submit`、在 GitHub 合併、`finish`。合併前執行 `finish` 會停止並顯示「PR 還沒合併」；在 `main` 上執行 `submit` 或 `finish` 也會停止 | `ship.py` 的 `cmd_submit`、`cmd_finish` |
| PATH 過長 | `cmd.exe` 無法解析 `python`，本機擋關失敗。處理：在目前的 PowerShell 視窗執行 USAGE 14.3 的去除重複指令（僅對該視窗生效，不改系統設定），再重新執行 `submit` | USAGE 14.3 |
| 新增測試編號 | 追溯工具只認既有前綴（POS、BND、NEG、ERR、REP 加兩位數編號）；編號只出現在 `test_plan.md` 或只出現在測試其中一邊時，追溯檢查失敗。處理：兩邊補成一致 | USAGE 14.6 |
| 本機通過、CI 失敗 | 測試隱含對環境的假設，例如網路。處理：開啟 Actions 紀錄，依 USAGE 13.3 判讀；屬連線或逾時類的失敗時，重新執行以確認 | `docs/test_plan.md` 第 4 節 ERR-01 修訂紀錄 |
| `Status page` 部署失敗 | 發布步驟偶發失敗，次一次推送後恢復。不重新執行較舊的執行紀錄，因為會以較舊結果覆蓋較新頁面 | USAGE 13 節「狀態頁」 |

### 特殊狀況

下列情形不屬於一般流程：由環境因素（例如網路、編碼、工具版本）造成，或檢查結果與實際內容不符，無法依上列各表處理。處置依當時的實際狀況決定，不預設固定做法；處理後將原因與做法記錄於變更說明。

### 待確認

- 第三方 API 暫時無法連線造成的紅燈，USAGE 8.2 與 13.3 的處置為重新執行確認；在 GitHub 畫面上重新執行的操作位置尚未記錄。2026-12-24 補記：全部成功的執行頁面，右上角有「Re-run all jobs」按鈕；失敗狀態下的畫面尚未觀察。
- `Tool tests (observe)` 失敗時，合併請求是否仍可合併，尚未實際觀察。
- `git push`、`gh pr create` 失敗的常見原因尚未遇過，未列入。
- 在 `main` 上已經修改檔案才執行 `submit` 被停止時，如何把修改移到新分支並接回 `start` 流程，尚未實際操作。

## 十一、變更紀錄

| 版本 | 日期 | 內容 |
|---|---|---|
| 1.0 | 2026-12-23 | 初版 |
| 1.1 | 2026-12-24 | 第四章新增 submit 的內部順序；新增第十章疑難排解與本章；第九章新增「合併請求」「分支」 |
| 1.2 | 2026-12-24 | 第四章新增各步驟的操作與畫面；第十章待確認補記重新執行按鈕的位置 |
