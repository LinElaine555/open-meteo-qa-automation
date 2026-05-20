# Open-Meteo QA Automation Suite

> Python + pytest API 自動化測試套件，跑在 Linux (Ubuntu) 上，三層測試 + HTML 報告 + CI。
> A Python + pytest API automation suite that runs on Linux (Ubuntu), with three test layers, HTML reports, and CI.

---

## 中文版

### 為什麼有這個專案

這份專案模擬「把手動 API 測試轉成自動化測試」的核心任務，用 Open-Meteo 公開氣象 API 當測試對象。三層測試各自負責不同的事情，互不重疊：

1. **Unit Test (`tests/test_unit.py`)**：只測純函式，不發 HTTP，離線也能跑。負責檢查請求建構、參數驗證、回應解析這些工具函式。
2. **API Test (`tests/test_api.py`)**：真的打 Open-Meteo，驗證 status code、回應 schema、必要欄位、邊界參數。
3. **Integration Test (`tests/test_integration.py`)**：模擬使用者完整流程，串連 forecast 跟 archive 兩個 endpoint，做今年 vs 去年的同期比較。

### 環境建置 (WSL2 + Ubuntu 22.04)

如果你還沒裝 WSL2，先在 Windows PowerShell (系統管理員身分) 跑：

```powershell
wsl --install -d Ubuntu-22.04
```

裝好之後開啟 Ubuntu 終端機，跑下面的指令：

```bash
# 更新套件
sudo apt update && sudo apt upgrade -y

# 裝 Python 3.10+ 跟 pip 跟 venv
sudo apt install -y python3 python3-pip python3-venv git

# clone 這個專案
git clone <你的-repo-url>.git open-meteo-qa
cd open-meteo-qa
```

### 一鍵執行

```bash
chmod +x run_tests.sh
./run_tests.sh            # 跑全部
./run_tests.sh unit       # 只跑 unit (離線也能跑)
./run_tests.sh api        # 只跑 api
./run_tests.sh integration
```

`run_tests.sh` 會自動建立 venv、裝相依、跑 pytest、產出 HTML 報告。

### 看報告

```bash
xdg-open reports/report_all.html
# 或在 WSL 裡直接用 Windows 開
explorer.exe reports/report_all.html
```

### 目錄結構

```
OpenMeteoQA/
├── src/
│   └── open_meteo_client.py     # API client 跟驗證函式
├── tests/
│   ├── test_unit.py             # 23 個 unit test
│   ├── test_api.py              # 13 個 API test
│   └── test_integration.py      # 5 個整合測試
├── conftest.py                  # 共用 fixture (client, locations, schema)
├── pytest.ini                   # 標記跟設定
├── requirements.txt
├── run_tests.sh                 # 一鍵執行
├── .github/workflows/ci.yml     # GitHub Actions CI
└── README.md
```

### 測試標記說明

```bash
pytest -m unit          # 只跑 unit
pytest -m api           # 只跑 api
pytest -m integration   # 只跑整合
pytest -m "not slow"    # 跳過慢的
```

### CI

`.github/workflows/ci.yml` 設定好之後，push 到 main 就會自動在 Ubuntu 22.04 上跑全部測試，跨 Python 3.10 / 3.11 / 3.12 三個版本。HTML 報告會上傳到 artifacts。

### 已知限制

* Open-Meteo 沒有需要 API key，但有 rate limit (免費版每天約 10000 次)，跑 CI 不要太頻繁。
* archive endpoint 偶爾會有缺值，integration test 已經處理 None 過濾。
* 預報範圍最多 16 天，超過 API 會回 400，unit test 有覆蓋。

---

## English version

### Why this project

Simulates the "convert manual API testing into automated tests" workflow, using Open-Meteo as the system under test. Three test layers, each with a clear job:

1. **Unit (`tests/test_unit.py`)**: pure functions only, no network. Covers request building, parameter validation, response parsing.
2. **API (`tests/test_api.py`)**: real HTTP to Open-Meteo. Checks status codes, response schema, required fields, boundary parameters.
3. **Integration (`tests/test_integration.py`)**: full user flow that chains the forecast and archive endpoints to compare "this week" vs "the same week last year".

### Setup (WSL2 + Ubuntu 22.04)

If WSL2 is not installed, run in an admin Windows PowerShell:

```powershell
wsl --install -d Ubuntu-22.04
```

Then in the Ubuntu shell:

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3 python3-pip python3-venv git
git clone <your-repo-url>.git open-meteo-qa
cd open-meteo-qa
```

### Run

```bash
chmod +x run_tests.sh
./run_tests.sh             # all layers
./run_tests.sh unit        # unit only, no network needed
./run_tests.sh api
./run_tests.sh integration
```

`run_tests.sh` builds a venv, installs deps, runs pytest, and writes an HTML report under `reports/`.

### Reports

HTML reports land in `reports/`, viewable with any browser:

```bash
xdg-open reports/report_all.html
# or from WSL
explorer.exe reports/report_all.html
```

### Layout

```
OpenMeteoQA/
├── src/open_meteo_client.py     # client + validation
├── tests/
│   ├── test_unit.py             # 23 unit tests
│   ├── test_api.py              # 13 API tests
│   └── test_integration.py      # 5 integration tests
├── conftest.py                  # shared fixtures
├── pytest.ini
├── requirements.txt
├── run_tests.sh
├── .github/workflows/ci.yml
└── README.md
```

### Markers

```bash
pytest -m unit
pytest -m api
pytest -m integration
pytest -m "not slow"
```

### CI

GitHub Actions runs the full suite on every push and PR, across Python 3.10 / 3.11 / 3.12 on `ubuntu-22.04`. HTML reports are uploaded as build artifacts.

### Known limits

* Open-Meteo has a free-tier rate limit (~10000 calls/day). Do not hammer it from CI.
* The archive endpoint can return nulls, the integration test filters them out.
* Forecast range is capped at 16 days, the unit test covers that boundary.
