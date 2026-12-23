# API 自動化測試作品集

[![API tests](https://github.com/alaakita-code/api-test-portfolio/actions/workflows/tests.yml/badge.svg)](https://github.com/alaakita-code/api-test-portfolio/actions/workflows/tests.yml)
[![AlaAkita Gate](https://github.com/alaakita-code/api-test-portfolio/actions/workflows/alaakita-gate.yml/badge.svg)](https://github.com/alaakita-code/api-test-portfolio/actions/workflows/alaakita-gate.yml)

最近一次測試結果：[狀態頁](https://alaakita-code.github.io/api-test-portfolio/)

![專案概覽：兩個被測對象共 69 個自動化測試、追溯對照，並於 Python 3.11 與 3.13 以 CI 執行](docs/overview_v4.png)

本專案以 pytest 與 requests 撰寫 API 自動化測試，被測對象為 [JSONPlaceholder](https://jsonplaceholder.typicode.com) 之 `/posts` 資源。各項預期值皆可追溯至對實際 API 之觀察紀錄。

本專案另含自建之會議室訂位服務（`app/`，SQLite）作為第二個被測對象，用以驗證示範 API 無法支援之業務規則、資料庫儲存結果與併發請求。

English: [README.md](README.md)

## 專案目的

本專案呈現 API 測試之設計與自動化方法：

- 先設計、後實作。每個測試皆對應[測試計畫](docs/test_plan.md)所列之案例。
- 預期值以證據為依據：JSONPlaceholder 取自[實際回應之紀錄](docs/api_observed.md)，訂位服務依訂位規則訂定。
- 驗證內容不以狀態碼為限，並涵蓋欄位、資料型別、內容與標頭。
- 已知限制均如實記載。

## 測試涵蓋範圍

共 27 個測試，包含 26 個測試案例及 1 個冒煙測試。以上之被測對象為 JSONPlaceholder。

另有 42 個測試以本機訂位服務為被測對象（BKG-01 至 BKG-33），其預期值依訂位規則訂定。

| 類別 | 數量 | 驗證內容 |
|---|---|---|
| 正向 | 11 | 正確之請求回傳預期之狀態碼、欄位、型別與內容；清單中每筆文章皆符合 JSON Schema |
| 邊界 | 6 | 有效範圍（1 至 100）之邊界及範圍外之 id |
| 負向 | 5 | 不存在之路徑、無符合資料之篩選、空白之請求內容、不存在之 id |
| 錯誤處理 | 2 | API 回應緩慢或無回應時，測試明確失敗而非停滯 |
| 重複請求 | 2 | 重複送出相同請求時結果一致 |
| 冒煙 | 1 | 環境與連線可用 |
| 訂位 API | 28 | 重疊規則、輸入驗證、修改、取消、10 個同時請求 |
| 訂位規則 | 2 | 500 組隨機訂位與 500 組修改，與參照模型比對 |
| 訂位資料庫 | 12 | 以 SQL 查驗資料列、限制條件、資料持久性 |

## 系統架構

各測試檔以三種方式接觸被測對象。JSONPlaceholder 測試經由請求封裝 `utils/api_client.py`。訂位測試於每個測試啟動一次訂位服務（`tests/conftest.py` 之 `booking_server` fixture），並以 HTTP 呼叫；資料庫測試另以 SQL 直接讀取 SQLite 檔案。訂位規則測試直接呼叫訂位儲存層，不經 HTTP。

```mermaid
flowchart LR
    subgraph T["tests/（pytest）"]
        J["JSONPlaceholder 測試<br/>smoke、POS、BND、NEG、ERR、REP"]
        BA["訂位 API 測試<br/>test_booking_api.py"]
        BD["訂位資料庫測試<br/>test_booking_db.py"]
        BR["訂位規則測試<br/>test_booking_rules.py"]
    end
    J -->|"utils/api_client.py"| API["JSONPlaceholder /posts<br/>（第三方，HTTPS）"]
    BA -->|"HTTP"| SRV["app/booking_server.py<br/>（每個測試啟動一次）"]
    BD -->|"HTTP"| SRV
    SRV --> SVC["app/booking_service.py<br/>BookingStore"]
    SVC --> DB[("SQLite")]
    BD -. "SQL 查驗" .-> DB
    BR -->|"直接呼叫"| SVC
```

輔助工具位於測試之外：`tools/explore_api.py` 記錄實際 API 回應；`tools/traceability/` 比對 `docs/test_plan.md` 與 `tests/` 之 Test ID；`tools/status_page/` 產生狀態頁。資料夾配置見[專案結構](#專案結構)。

## 技術堆疊

| 工具 | 版本 | 用途 |
|---|---|---|
| Python | 3.11、3.13 | 程式語言 |
| SQLite | Python 內建 | 訂位服務之資料儲存 |
| pytest | 9.1.1 | 測試框架 |
| requests | 2.34.2 | HTTP 用戶端 |
| pytest-html | 4.2.0 | HTML 報告 |
| GitHub Actions | - | 持續整合 |

## 專案結構

```text
api-test-portfolio/
├── .alaakita/                    合併擋關設定與預期變更清單
├── .github/workflows/
│   ├── tests.yml                 CI 工作流程：API 測試
│   └── alaakita-gate.yml         CI 工作流程：AlaAkita 擋關（合併檢查）
├── app/
│   ├── booking_service.py        訂位規則與 SQLite 儲存
│   └── booking_server.py         HTTP 層（僅供測試）
├── tests/
│   ├── conftest.py               共用設定：報告環境資訊過濾
│   ├── test_smoke.py             冒煙測試
│   ├── test_posts_positive.py    POS-01 至 POS-09
│   ├── test_posts_schema.py      POS-10、POS-11
│   ├── test_posts_boundary.py    BND-01 至 BND-06
│   ├── test_posts_negative.py    NEG-01 至 NEG-05
│   ├── test_error_handling.py    ERR-01、ERR-02
│   ├── test_repeat_requests.py   REP-01、REP-02
│   ├── test_booking_api.py       BKG-01 至 14、23 至 28、31
│   ├── test_booking_rules.py     BKG-15、32
│   └── test_booking_db.py        BKG-16 至 22、29、30、33
├── utils/
│   ├── api_client.py             請求封裝：基底網址、逾時、記錄
│   └── config.py                 設定
├── data/                         測試資料
├── tools/
│   ├── explore_api.py            觀察工具：記錄實際 API 回應
│   ├── test_explore_api.py       explore_api.py 之單元測試
│   ├── traceability/             比對測試計畫與測試之 Test ID
│   ├── status_page/              產生以 GitHub Pages 發布之測試狀態頁
│   └── alaakita/                 AlaAkita 擋關、變更工作室、發布流程、環境檢查、重複錯誤計數器
├── docs/
│   ├── test_plan.md              範圍、優先級、測試案例及其依據
│   ├── api_observed.md           初次記錄之 API 回應
│   ├── api_notes.md              探索摘要與已知限制
│   ├── observations/             附時間戳記之觀察紀錄與索引
│   ├── overview_v4.png           README 所示之概覽圖
│   ├── overview_v3.png           前一版，保留備查（67 個測試）
│   ├── overview_v2.png           前一版，保留備查（54 個測試）
│   ├── overview.png              更早版本，保留備查（25 個測試）
│   ├── GUIDE.zh-TW.md            專案導覽（繁體中文）
│   └── USAGE.zh-TW.md            使用手冊（繁體中文）
├── AGENTS.md                     給程式代理使用之作業規則
├── Dockerfile                    執行測試之容器映像
├── .dockerignore                 建置容器時排除之檔案
├── pytest.ini
└── requirements.txt
```

## 先決條件

- Python 3.11 或更新版本
- 可連線至 `https://jsonplaceholder.typicode.com`

本專案無須帳號或金鑰；SQLite 為 Python 內建，無須另設資料庫伺服器。

訂位測試僅使用本機，無須網路。

## 安裝

指令以 Windows PowerShell 為例，於專案根目錄執行。

```
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

於 macOS 或 Linux，請以 `.venv/bin/python` 取代 `.\.venv\Scripts\python.exe`。

## 環境變數

皆為選用。

| 變數 | 預設值 | 用途 |
|---|---|---|
| `API_BASE_URL` | `https://jsonplaceholder.typicode.com` | 被測 API 之基底網址 |
| `REPORT_FULL_ENVIRONMENT` | 未設定 | 設為 `1` 時，本機報告保留完整之機器資訊；於 CI 忽略 |

## 快速開始

| 目的 | 指令 |
|---|---|
| 執行全部測試 | `.\.venv\Scripts\python.exe -m pytest` |
| 以容器執行全部測試 | 先執行 `docker build -t api-test-portfolio .`，再執行 `docker run --rm -v "${PWD}\reports:/work/reports" api-test-portfolio` |
| 僅執行訂位測試 | `.\.venv\Scripts\python.exe -m pytest tests/test_booking_api.py tests/test_booking_rules.py tests/test_booking_db.py` |
| 僅執行不需網路之測試 | `.\.venv\Scripts\python.exe -m pytest -m "not external"` |
| 手動啟動訂位服務 | `.\.venv\Scripts\python.exe -m app.booking_server --port 8000` |
| 僅執行冒煙測試 | `.\.venv\Scripts\python.exe -m pytest -m smoke` |
| 執行單一檔案 | `.\.venv\Scripts\python.exe -m pytest tests/test_posts_positive.py` |
| 記錄目前 API 行為 | `.\.venv\Scripts\python.exe tools/explore_api.py` |
| 比對測試計畫與測試之 Test ID | `.\.venv\Scripts\python.exe tools/traceability/trace_summary.py` |
| 執行追溯工具之單元測試 | `.\.venv\Scripts\python.exe -m unittest discover -s tools/traceability -p "test_*.py"` |

容器以 Python 3.13 執行與 `pytest` 相同之測試，並將 HTML 報告寫入掛載之 `reports` 資料夾。本項於 Windows 之 Docker Desktop 建置並執行過；CI 不建置映像，故 `Dockerfile` 若損壞，CI 不會偵測到。測試會呼叫 JSONPlaceholder，容器需要網路連線。

全部通過時，最後一行之格式如下：

```
69 passed in ...s
```

## 測試報告

- **本機**：每次執行產生 `reports/report.html`，為可離線開啟之單一檔案。
- **CI**：工作流程於每次推送、每次合併請求及每週排程時執行，亦可手動執行，並為各 Python 版本發布一份報告，可於 [Actions 頁面](https://github.com/alaakita-code/api-test-portfolio/actions)之 Artifacts 區塊下載。
- **狀態頁**：`main` 分支執行測試後，產生最近一次執行之通過與未通過數量頁面，並以 GitHub Pages 發布；不含測試名稱、錯誤訊息與檔案路徑。
- **追溯對照**：每次 CI 執行皆比對 `docs/test_plan.md` 與 `tests/` 所載之 Test ID，並將結果表寫入該次執行之摘要；任一編號僅存在於單邊時，該步驟判定為失敗。
- **合併檢查**：`main` 僅接受經合併請求（pull request）之變更。合併請求須通過兩個 Python 版本之 API 測試及 AlaAkita 擋關，始得合併；擋關會確認各項變更確實發生於 `.alaakita/expect.txt` 所列之位置。

報告預設僅保留版本資訊，不含執行環境之其他細節。

## CI/CD

[![API tests](https://github.com/alaakita-code/api-test-portfolio/actions/workflows/tests.yml/badge.svg)](https://github.com/alaakita-code/api-test-portfolio/actions/workflows/tests.yml)
[![AlaAkita Gate](https://github.com/alaakita-code/api-test-portfolio/actions/workflows/alaakita-gate.yml/badge.svg)](https://github.com/alaakita-code/api-test-portfolio/actions/workflows/alaakita-gate.yml)

| 工作流程 | 檔案 | 觸發時機 | 內容 |
|---|---|---|---|
| API tests | `.github/workflows/tests.yml` | 每次推送、每次合併請求、每週排程、手動執行 | 工作 `Python 3.11` 與 `Python 3.13`（ubuntu-latest）：安裝相依套件、執行追溯工具、狀態頁工具與 `tools/explore_api.py` 之單元測試、以 JUnit 檔執行 pytest、寫入追溯摘要、上傳 HTML 報告與測試結果。工作 `Status page`：僅於 `main` 在測試之後執行，並以 GitHub Pages 發布狀態頁。工作 `Tool tests (observe)`：於 ubuntu-latest、Python 3.13 執行 `tools/alaakita` 之單元測試；僅供觀察，非必要檢查，測試失敗不使整體流程失敗 |
| AlaAkita Gate | `.github/workflows/alaakita-gate.yml` | 合併請求、推送至 `main` 與手動執行 | 以基底提交為準執行 `tools/alaakita/gate.py`，並將變更與 `.alaakita/expect.txt` 比對 |

`main` 僅接受經合併請求之變更。必要檢查為 `API tests / Python 3.11`、`API tests / Python 3.13` 及 `AlaAkita Gate / gate`。檔案、追溯摘要與狀態頁見[測試報告](#測試報告)。變更如何由分支進入 `main`，見[專案導覽](docs/GUIDE.zh-TW.md)。

## 成果

| 結果 | 數值 | 來源 |
|---|---|---|
| 自動化測試 | 69 個（JSONPlaceholder 27 個、訂位服務 42 個） | [測試涵蓋範圍](#測試涵蓋範圍) |
| `app/` 之敘述句覆蓋率 | 87%（175 句中 152 句被執行） | CI 執行摘要中之覆蓋率表；未量測分支覆蓋率 |
| 測試計畫之 Test ID | 規劃 59、已實作 59、通過 59、未通過 0；另有 1 個冒煙測試無 Test ID | 2026-12-24 該次 CI 執行之追溯摘要 |
| Python 3.11 與 3.13 之通過率 | 各為 69 / 69 | [狀態頁](https://alaakita-code.github.io/api-test-portfolio/) |
| 與參照模型比對之產生案例 | 500 組隨機訂位與 500 組隨機修改 | [測試涵蓋範圍](#測試涵蓋範圍) |
| 每週排程執行 | 2026-12-14 與 2026-12-21 之執行，所有工作皆成功 | [Actions 頁面](https://github.com/alaakita-code/api-test-portfolio/actions) |
| 單一 Python 工作之耗時 | 近期執行約 30 至 45 秒 | [Actions 頁面](https://github.com/alaakita-code/api-test-portfolio/actions) |
| 合併前之必要檢查 | 3 項 | [CI/CD](#cicd) |

## API 觀察紀錄

`tools/explore_api.py` 記錄 API 之實際回應，並與前一次執行比對，使 API 行為之變動被偵測，而非被假設。

每次執行寫出兩份紀錄：

| 紀錄 | 位置 | 是否提交 | 內容 |
|---|---|---|---|
| 公開 | `docs/observations/` | 是 | 狀態碼、回應本文結構、選定之標頭 |
| 完整 | `observations_local/` | 否 | 全部標頭、完整錯誤訊息、機器資訊 |

完整紀錄僅留在本機供排錯，只發布公開紀錄。

已提交之公開紀錄列於 `docs/observations/INDEX.md`，每次執行一列。

## 已知限制

訂位服務：

- 僅供測試，無身分驗證，不處理時區，亦不部署。
- SQLite 同一時間僅允許一個寫入者，結果不代表高併發系統之行為。
- 併發缺陷屬機率性，通過不代表不存在競爭條件。

JSONPlaceholder：

- 被測對象之寫入操作僅回傳模擬結果而不保存資料，故無法驗證寫入後查詢之一致性。
- 被測對象未設驗證機制，亦不驗證輸入，故權限與輸入驗證不在測試範圍內。
- 對不存在之 id，PUT 回應 404，DELETE 回應 200；測試如實記錄此行為。
- GET 回應由 CDN 快取提供，故重複請求測試所驗證者可能為快取之一致性。
- 測試依賴第三方服務；因服務中斷所致之失敗屬環境問題。
- 未對此第三方服務執行併發與負載測試。

測試通過表示涵蓋範圍內之行為符合紀錄所載之預期，不代表被測對象無缺陷。

## 未來改善

以下為候選項目，皆尚未排程。

- 於本 README 補上 HTML 報告與狀態頁之截圖。
- 將 `tools/alaakita` 之單元測試列為必要檢查。該等測試現於 `Tool tests (observe)` 工作執行，僅供觀察，失敗不阻擋合併。

## 文件

- [專案導覽](docs/GUIDE.zh-TW.md)：三層結構、目錄用途、變更流程與對外說明要點
- [使用手冊](docs/USAGE.zh-TW.md)：安裝、執行、設定、失敗分析流程、維護、持續整合與程式碼導讀
- [測試計畫](docs/test_plan.md)：範圍、優先級、測試案例及其依據
- [API 探索筆記](docs/api_notes.md)：探索摘要與已知限制
