import pc from 'picocolors';
import { formatPriority, formatConfidence } from './formatter.js';

/**
 * 工单列表展示模块
 */

export interface TicketSummary {
  id?: string;
  timestamp?: string;
  priority?: string;
  system?: string;
  errorCode?: string;
  responsibility?: string;
  confidence?: string;
  semantic?: string;
}

export interface BatchResult {
  total: number;
  bySystem: Record<string, number>;
  byPriority: Record<string, number>;
  byConfidence: Record<string, number>;
  tickets: TicketSummary[];
}

export function formatTicketTable(tickets: TicketSummary[]): string {
  if (!tickets || tickets.length === 0) {
    return pc.gray('  无工单数据');
  }

  // Table header
  const header = [
    pc.bold(pc.cyan('编号')),
    pc.bold(pc.cyan('时间')),
    pc.bold(pc.cyan('优先级')),
    pc.bold(pc.cyan('系统')),
    pc.bold(pc.cyan('错误码')),
    pc.bold(pc.cyan('责任方')),
    pc.bold(pc.cyan('置信度'))
  ].join(' │ ');

  const separator = pc.cyan('─'.repeat(80));

  let output = `\n${separator}\n`;
  output += `${header}\n`;
  output += `${separator}\n`;

  // Table rows
  for (const ticket of tickets) {
    const row = [
      ticket.id?.substring(0, 8) || 'N/A',
      formatTime(ticket.timestamp),
      formatPriority(ticket.priority).split(' ')[0], // Just the P1/P2/P3/P4 part
      ticket.system || '未知',
      ticket.errorCode || 'N/A',
      ticket.responsibility || '未知',
      formatConfidence(ticket.confidence).split(' ')[0]
    ];

    // Color coding for priority
    let formattedRow = row.map((cell, idx) => {
      if (idx === 2) { // Priority column
        if (cell.includes('P1')) return pc.red(cell);
        if (cell.includes('P2')) return pc.yellow(cell);
        if (cell.includes('P3')) return pc.blue(cell);
        if (cell.includes('P4')) return pc.gray(cell);
      }
      return cell;
    });

    output += formattedRow.join(' │ ') + '\n';
  }

  output += `${separator}\n`;

  return output;
}

export function formatBatchSummary(result: BatchResult): string {
  const line = pc.cyan('═'.repeat(60));

  let output = '\n' + pc.bold(line) + '\n';
  output += pc.bold(pc.white(' 批量分析汇总报告 ')) + '\n';
  output += pc.bold(line) + '\n\n';

  output += pc.bold('【统计概览】') + '\n';
  output += `  ${pc.yellow('总工单数')}: ${pc.green(String(result.total))}\n\n`;

  // By system
  output += pc.bold('【按系统分布】') + '\n';
  if (Object.keys(result.bySystem).length > 0) {
    for (const [system, count] of Object.entries(result.bySystem)) {
      const bar = '█'.repeat(Math.min(count as number, 20));
      output += `  ${pc.cyan(system)}: ${pc.green(String(count))} ${pc.dim(bar)}\n`;
    }
  } else {
    output += `  ${pc.gray('无数据')}\n`;
  }
  output += '\n';

  // By priority
  output += pc.bold('【按优先级分布】') + '\n';
  const priorityOrder = ['P1', 'P2', 'P3', 'P4'];
  for (const p of priorityOrder) {
    const count = result.byPriority[p] || 0;
    const color = p === 'P1' ? pc.red : p === 'P2' ? pc.yellow : p === 'P3' ? pc.blue : pc.gray;
    output += `  ${color(p)}: ${pc.green(String(count))}\n`;
  }
  output += '\n';

  // By confidence
  output += pc.bold('【按置信度分布】') + '\n';
  const confOrder = ['HIGH', 'MEDIUM', 'LOW'];
  const confLabels = { HIGH: '高', MEDIUM: '中', LOW: '低' };
  for (const c of confOrder) {
    const count = result.byConfidence[c] || 0;
    const color = c === 'HIGH' ? pc.green : c === 'MEDIUM' ? pc.yellow : pc.red;
    output += `  ${color(confLabels[c as keyof typeof confLabels])}: ${pc.green(String(count))}\n`;
  }

  return output;
}

export function formatTicketList(tickets: TicketSummary[], summary?: BatchResult): string {
  let output = '';

  if (summary) {
    output += formatBatchSummary(summary);
  }

  output += pc.bold('\n【工单列表】');
  output += formatTicketTable(tickets);

  return output;
}

export function formatProgress(current: number, total: number, message?: string): string {
  const percent = Math.round((current / total) * 100);
  const filled = Math.round(percent / 5);
  const bar = '█'.repeat(filled) + '░'.repeat(20 - filled);

  let output = pc.bold('\r进度: [') + pc.cyan(bar) + pc.bold('] ') + pc.green(`${percent}%`);
  if (message) {
    output += ` ${pc.dim(message)}`;
  }

  return output;
}

export function formatSpinner(frame: number): string {
  const spinners = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏'];
  return spinners[frame % spinners.length];
}

export function formatTime(timestamp?: string): string {
  if (!timestamp) return 'N/A';
  try {
    const date = new Date(timestamp);
    return date.toLocaleString('zh-CN', {
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit'
    });
  } catch {
    return timestamp.substring(0, 16);
  }
}

export function formatSimpleList(items: string[], options?: {
  bullet?: string;
  color?: (s: string) => string;
}): string {
  const bullet = options?.bullet || '•';
  const colorFn = options?.color || ((s: string) => s);

  return items.map(item => `  ${colorFn(bullet)} ${item}`).join('\n');
}

export function formatKeyValueTable(data: Record<string, string>, options?: {
  keyColor?: (s: string) => string;
  valueColor?: (s: string) => string;
}): string {
  const keyFn = options?.keyColor || pc.yellow;
  const valFn = options?.valueColor || ((s: string) => s);

  return Object.entries(data)
    .map(([key, value]) => `  ${keyFn(key)}: ${valFn(value)}`)
    .join('\n');
}