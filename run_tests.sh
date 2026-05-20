#!/usr/bin/env bash
# 一鍵執行所有測試 / One-shot test runner for Linux.
# 用法 / Usage:
#   ./run_tests.sh            # 跑全部 (unit + api + integration) / run everything
#   ./run_tests.sh unit       # 只跑 unit, 離線也能跑 / unit only, works offline
#   ./run_tests.sh api        # 只跑 api / api only
#   ./run_tests.sh integration

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_ROOT"

# venv 不存在就建一個 / create venv if not present
if [[ ! -d ".venv" ]]; then
    echo "[setup] creating .venv ..."
    python3 -m venv .venv
fi

# shellcheck disable=SC1091
source .venv/bin/activate

# 安裝相依 / install deps
echo "[setup] installing requirements ..."
pip install --quiet --upgrade pip
pip install --quiet -r requirements.txt

# 報告資料夾 / reports folder
mkdir -p reports

LAYER="${1:-all}"
REPORT_HTML="reports/report_${LAYER}.html"

case "$LAYER" in
    unit)
        echo "[run] unit tests only"
        pytest tests/test_unit.py -m unit \
            --html="$REPORT_HTML" --self-contained-html
        ;;
    api)
        echo "[run] api tests only"
        pytest tests/test_api.py -m api \
            --html="$REPORT_HTML" --self-contained-html
        ;;
    integration)
        echo "[run] integration tests only"
        pytest tests/test_integration.py -m integration \
            --html="$REPORT_HTML" --self-contained-html
        ;;
    all)
        echo "[run] all layers"
        pytest tests/ \
            --html="reports/report_all.html" --self-contained-html
        ;;
    *)
        echo "unknown layer: $LAYER"
        echo "usage: $0 [unit|api|integration|all]"
        exit 2
        ;;
esac

echo "[done] report saved to $(pwd)/reports/"
