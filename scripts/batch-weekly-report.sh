#!/bin/bash
# 生成周报
# 用法: ./batch-weekly-report.sh [日志目录]

LOG_DIR="${1:-./logs}"
REPORT_FILE="${2:-weekly-report-$(date +%Y%m%d).html}"

echo "生成周报..."

# 分析本周日志，生成汇总
python -m src.cli --log-dir "$LOG_DIR" --level ERROR --format json --summary-only

# 生成 HTML 报告
python -m src.cli --log-dir "$LOG_DIR" --level ERROR --report "$REPORT_FILE" --format markdown

echo ""
echo "周报已生成: $REPORT_FILE"
echo "详细统计请查看: $REPORT_FILE"