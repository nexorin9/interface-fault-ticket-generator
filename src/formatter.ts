import pc from 'picocolors';

/**
 * 格式化工单结果为彩色终端输出
 */

export interface TicketDisplayData {
  id?: string;
  timestamp?: string;
  priority?: string;
  responsibility?: string;
  confidence?: string;
  semantic?: string;
  description?: string;
  content?: string;
  reasoning?: string;
  order?: string[];
  classification?: {
    semantic: string;
    responsibility: string;
    confidence: string;
    reasoning?: string;
    order?: string[];
  };
  ticket?: {
    id?: string;
    timestamp?: string;
    priority?: string;
    description?: string;
    content?: string;
  };
}

export function formatTicketHeader(): string {
  const line = pc.cyan('═'.repeat(60));
  return `${pc.bold(line)}\n${pc.bold(pc.white(' 接口故障工单 '))}\n${pc.bold(pc.cyan('═'.repeat(60)))}\n\n`;
}

export function formatPriority(priority?: string): string {
  switch (priority?.toUpperCase()) {
    case 'P1': return pc.red('🔴 P1 紧急');
    case 'P2': return pc.yellow('🟡 P2 高');
    case 'P3': return pc.blue('🔵 P3 中');
    case 'P4': return pc.gray('⚪ P4 低');
    default: return pc.gray('未知');
  }
}

export function formatConfidence(confidence?: string): string {
  switch (confidence?.toUpperCase()) {
    case 'HIGH': return pc.green('高');
    case 'MEDIUM': return pc.yellow('中');
    case 'LOW': return pc.red('低 (建议人工复核)');
    default: return pc.gray('未知');
  }
}

export function formatSection(title: string): string {
  return pc.bold(`【${title}】`) + '\n';
}

export function formatKeyValue(key: string, value: string): string {
  return `  ${pc.yellow(key)}: ${value}\n`;
}

export function formatTicketSummary(data: TicketDisplayData): string {
  const classification = data.classification || data;
  const ticket = data.ticket || data;

  let output = '';

  output += formatSection('工单摘要');
  output += formatKeyValue('编号', ticket.id || 'N/A');
  output += formatKeyValue('时间', ticket.timestamp || new Date().toISOString());
  output += formatKeyValue('优先级', formatPriority(ticket.priority));
  output += formatKeyValue('责任方', classification.responsibility || '未知');
  output += formatKeyValue('置信度', formatConfidence(classification.confidence));
  output += '\n';

  return output;
}

export function formatSemantic(data: TicketDisplayData): string {
  const classification = data.classification || data;

  let output = formatSection('业务语义');
  output += `  ${classification.semantic || '无详细信息'}\n\n`;

  return output;
}

export function formatDescription(data: TicketDisplayData): string {
  const ticket = data.ticket || data;

  let output = formatSection('故障描述');
  output += `  ${ticket.description || '无详细描述'}\n\n`;

  return output;
}

export function formatTroubleshootingOrder(data: TicketDisplayData, verbose: boolean = false): string {
  const classification = data.classification || data;

  let output = formatSection('建议排查顺序');

  if (verbose && classification.reasoning) {
    output += `  ${pc.dim('推理过程')}: ${classification.reasoning}\n\n`;
  }

  if (classification.order && classification.order.length > 0) {
    output += '  ' + classification.order.map((o: string, i: number) =>
      `${pc.green(String(i + 1) + '.')} ${o}`
    ).join('\n  ');
  } else {
    output += '  ' + pc.gray('无排查顺序信息');
  }

  output += '\n\n';
  return output;
}

export function formatTicketContent(data: TicketDisplayData): string {
  const ticket = data.ticket || data;

  let output = formatSection('工单内容');
  output += pc.dim(ticket.content || '无工单内容') + '\n';

  return output;
}

export function formatFullTicket(data: TicketDisplayData, verbose: boolean = false): string {
  return [
    formatTicketHeader(),
    formatTicketSummary(data),
    formatSemantic(data),
    formatDescription(data),
    formatTroubleshootingOrder(data, verbose),
    formatTicketContent(data)
  ].join('');
}

export function formatError(message: string): string {
  return pc.red(`✗ 错误: ${message}`);
}

export function formatSuccess(message: string): string {
  return pc.green(`✓ ${message}`);
}

export function formatWarning(message: string): string {
  return pc.yellow(`⚠️ ${message}`);
}

export function formatInfo(message: string): string {
  return pc.blue(`ℹ️ ${message}`);
}

export function formatDim(message: string): string {
  return pc.dim(message);
}