#!/bin/bash
# 只分析错误日志
# 用法: ./analyze-error-only.sh [日志文件或目录]

INPUT="${1:-data/sample_logs.json}"

echo "只分析 ERROR 级别日志..."

if [ -d "$INPUT" ]; then
    python -m src.cli --log-dir "$INPUT" --level ERROR --format markdown --table --save-to-db
elif [ -f "$INPUT" ]; then
    python -m src.cli --log-file "$INPUT" --level ERROR --format markdown --table --save-to-db
else
    echo "错误: 输入不存在 - $INPUT"
    exit 1
fi