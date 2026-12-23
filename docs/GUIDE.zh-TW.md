# 專案導覽

版本 1.0（2026-12-23）。本文件說明本儲存庫的組成與運作方式。細節見 `README.md` 與 `docs/USAGE.zh-TW.md`。文件內不列會隨變更而改變的測試數量，數量以最近一次 CI 結果為準。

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
