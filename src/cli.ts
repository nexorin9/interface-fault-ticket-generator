#!/usr/bin/env node

import { Command } from 'commander';
import * as fs from 'fs';
import * as path from 'path';
import axios from 'axios';
import pc from 'picocolors';
import {
  formatFullTicket,
  formatSuccess,
  formatWarning,
  formatError,
  formatInfo,
  formatDim,
  TicketDisplayData
} from './formatter.js';
import {
  formatTicketTable,
  formatBatchSummary,
  formatProgress,
  formatSpinner,
  BatchResult
} from './display.js';

interface TicketOptions {
  logFile?: string;
  errorCode?: string;
  startTime?: string;
  endTime?: string;
  format?: string;
  output?: string;
  level?: string;
  api?: boolean;
  verbose?: boolean;
  apiUrl?: string;
  apiKey?: string;
}

async function callPythonApi(data: any, apiUrl: string, apiKey?: string): Promise<any> {
  try {
    const headers: any = { 'Content-Type': 'application/json' };
    if (apiKey) {
      headers['X-API-Key'] = apiKey;
    }
    const response = await axios.post(`${apiUrl}/analyze`, data, {
      timeout: 10000,
      headers
    });
    return response.data;
  } catch (error: any) {
    if (error.code === 'ECONNREFUSED') {
      throw new Error(`无法连接到 Python API 服务 (${apiUrl})，请先启动服务：python -m src.api.main`);
    }
    throw error;
  }
}

async function callPythonScript(logFile: string, errorCode?: string, format?: string, level?: string): Promise<string> {
  return new Promise((resolve, reject) => {
    const args = ['--log-file', logFile];
    if (errorCode) args.push('--error-code', errorCode);
    if (format) args.push('--format', format);
    if (level && level !== 'ALL') args.push('--level', level);

    const { spawn } = require('child_process');
    const child = spawn('python', ['-m', 'src.cli', ...args], {
      cwd: path.join(__dirname, '..'),
      shell: true
    });

    let stdout = '';
    let stderr = '';

    child.stdout.on('data', (data: Buffer) => { stdout += data.toString(); });
    child.stderr.on('data', (data: Buffer) => { stderr += data.toString(); });

    child.on('close', (code: number) => {
      if (code === 0) {
        resolve(stdout);
      } else {
        reject(new Error(stderr || `Python script exited with code ${code}`));
      }
    });
  });
}

function formatTicketResult(data: any, format: string, verbose: boolean): string {
  if (format === 'json') {
    return JSON.stringify(data, null, 2);
  }

  return formatFullTicket(data, verbose);
}

function formatBatchResult(data: any, verbose: boolean): string {
  const { summary, tickets } = data;

  let output = formatBatchSummary(summary);

  if (verbose && tickets && tickets.length > 0) {
    output += '\n';
    output += pc.bold('\n【详细工单列表】');
    output += formatTicketTable(tickets);
  }

  return output;
}

async function main() {
  const packageJson = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'package.json'), 'utf-8'));

  const program = new Command();

  program
    .name('interface-ticket-cli')
    .description(`接口故障工单自动生成器 - 对接 HIS/EMR/LIS/PACS 接口日志，自动归类为「业务语义+可能责任方+建议排查顺序」，生成可直接粘贴进工单系统的结构化工单描述。

Usage:
  # 分析日志文件
  interface-ticket-cli -f data/sample_logs.json

  # 按错误码过滤
  interface-ticket-cli -f data/sample_logs.json -e TIMEOUT

  # 指定时间范围
  interface-ticket-cli -f data/sample_logs.json -s "2024-01-15 10:00:00" -t "2024-01-15 12:00:00"

  # 输出 JSON 格式
  interface-ticket-cli -f data/sample_logs.json --format json

  # 直接调用 Python 脚本（不通过 API）
  interface-ticket-cli -f data/sample_logs.json --no-api

  # 显示详细推理过程
  interface-ticket-cli -f data/sample_logs.json -v

  # 调用远程 API
  interface-ticket-cli -f data/sample_logs.json --api-url http://localhost:8000 --api-key YOUR_KEY`)
    .version(packageJson.version)
    .option('-f, --log-file <path>', '接口日志文件路径 (JSON/CSV/TXT)')
    .option('-e, --error-code <code>', '错误码 (如 TIMEOUT、AUTH_FAIL)')
    .option('-s, --start-time <time>', '开始时间 (ISO 8601 格式)')
    .option('-t, --end-time <time>', '结束时间 (ISO 8601 格式)')
    .option('--format <format>', '输出格式: json/csv/md/text', 'text')
    .option('-o, --output <path>', '输出到文件')
    .option('-l, --level <level>', '日志级别: ERROR/WARN/INFO/ALL', 'ALL')
    .option('--no-api', '直接调用 Python 脚本，不通过 HTTP API')
    .option('-v, --verbose', '显示详细推理过程')
    .option('--api-url <url>', 'Python API 地址', 'http://localhost:8000')
    .option('--api-key <key>', 'API Key (当 FastAPI 服务启用认证时需要提供)');

  program.parse(process.argv);

  const opts = program.opts<TicketOptions>();

  if (!opts.logFile && !opts.errorCode) {
    program.help();
    return;
  }

  try {
    let result: any;
    let output: string = '';

    if (opts.api === false) {
      // Direct Python script invocation
      console.error(formatDim('使用 --no-api 模式，直接调用 Python CLI...'));
      const scriptOutput = await callPythonScript(opts.logFile!, opts.errorCode, opts.format, opts.level);
      output = scriptOutput;
    } else {
      // HTTP API mode
      const requestData: any = {
        log_file: opts.logFile,
        error_code: opts.errorCode,
        start_time: opts.startTime,
        end_time: opts.endTime,
        level: opts.level
      };

      try {
        result = await callPythonApi(requestData, opts.apiUrl!, opts.apiKey);
      } catch (apiError: any) {
        // Fallback to script mode if API is not available (connection refused)
        if (apiError.message.includes('无法连接到') || apiError.code === 'ECONNREFUSED') {
          console.error(formatWarning(apiError.message));
          console.error(formatDim('自动切换到 --no-api 模式...'));
          const scriptOutput = await callPythonScript(opts.logFile!, opts.errorCode, opts.format, opts.level);
          output = scriptOutput;
        } else if (!opts.api) {
          // User explicitly set --no-api, so throw original error
          throw apiError;
        } else {
          // API is running but returned an error (e.g., 404)
          throw apiError;
        }
      }

      if (result) {
        // Check if it's a batch result
        if (result.summary && result.tickets) {
          output = formatBatchResult(result, opts.verbose!);
        } else {
          output = formatTicketResult(result, opts.format!, opts.verbose!);
        }
      }
    }

    if (opts.output) {
      fs.writeFileSync(opts.output, output, 'utf-8');
      console.log(formatSuccess(`结果已保存到 ${opts.output}`));
    } else {
      console.log(output);
    }

  } catch (error: any) {
    console.error(formatError(error.message));
    process.exit(1);
  }
}

main();