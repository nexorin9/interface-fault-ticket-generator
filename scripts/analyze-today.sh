#!/bin/bash
# 分析今日日志
# 用法: ./analyze-today.sh [日志目录]

LOG_DIR="${1:-./logs}"
TODAY=$(date +"%Y-%m-%d")

echo "分析 $TODAY 的日志..."

python -m src.cli --log-dir "$LOG_DIR" --level ERROR --format markdown --summary-only

echo ""
echo "详细工单输出:"
python -m src.cli --log-dir "$LOG_DIR" --level ERROR --format markdown