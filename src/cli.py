"""
Python CLI entry point for interface fault ticket generator.

Usage:
    python -m src.cli --log-file <path> [options]
    python -m src.cli --error-code TIMEOUT --source-system HIS --target-system EMR [options]
"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

# Rich imports
try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich import print as rprint
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False

from .adapters.factory import parse_log_file, parse_log_content, get_adapter
from .rules.engine import RulesEngine
from .rules.loader import load_custom_rules, get_global_loader
from .ticket_generator import create_ticket
from .database import TicketDatabase, get_default_db_path
from .report_html import generate_html_report
from .health_score import calculate_health_scores_from_results, calculate_health_scores_from_logs, SystemHealthScore
from .webhook import WebhookPusher


console = Console()


def parse_time(time_str: str) -> Optional[datetime]:
    """Parse time string to datetime."""
    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M:%S.%f",
        "%Y-%m-%d %H:%M:%S.%f",
    ]
    for fmt in formats:
        try:
            return datetime.strptime(time_str, fmt)
        except ValueError:
            continue
    return None


def filter_logs_by_time(
    logs: list,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None
) -> list:
    """Filter logs by time range."""
    result = logs
    if start_time:
        result = [l for l in result if l.timestamp and l.timestamp >= start_time]
    if end_time:
        result = [l for l in result if l.timestamp and l.timestamp <= end_time]
    return result


def filter_logs_by_error_code(logs: list, error_code: Optional[str] = None) -> list:
    """Filter logs by error code."""
    if not error_code:
        return logs
    return [l for l in logs if l.error_code and l.error_code.upper() == error_code.upper()]


def get_log_files_from_dir(log_dir: Path) -> list:
    """Get all log files from a directory."""
    extensions = ['.json', '.log', '.csv', '.txt']
    files = []
    for ext in extensions:
        files.extend(log_dir.glob(f'*{ext}'))
    return sorted(files)


def aggregate_batch_results(results: list) -> dict:
    """Aggregate classification results into summary statistics."""
    total = len(results)
    by_system = {}
    by_error_type = {}
    by_priority = {"P1": 0, "P2": 0, "P3": 0, "P4": 0}
    by_confidence = {"high": 0, "medium": 0, "low": 0}

    for r in results:
        # By system
        system_key = f"{r.log_entry.source_system}→{r.log_entry.target_system}"
        by_system[system_key] = by_system.get(system_key, 0) + 1

        # By error type
        error_type = r.log_entry.error_code or "UNKNOWN"
        by_error_type[error_type] = by_error_type.get(error_type, 0) + 1

        # By priority
        if r.priority in by_priority:
            by_priority[r.priority] += 1

        # By confidence
        if r.confidence in by_confidence:
            by_confidence[r.confidence] += 1

    return {
        "total": total,
        "by_system": by_system,
        "by_error_type": by_error_type,
        "by_priority": by_priority,
        "by_confidence": by_confidence
    }


def display_batch_summary(summary: dict):
    """Display batch analysis summary with Rich formatting."""
    if not RICH_AVAILABLE:
        print("\n=== 批量分析汇总 ===")
        print(f"工单总数: {summary['total']}")
        print("\n按系统分布:")
        for sys, count in sorted(summary['by_system'].items(), key=lambda x: -x[1]):
            print(f"  {sys}: {count}")
        print("\n按错误类型分布:")
        for err, count in sorted(summary['by_error_type'].items(), key=lambda x: -x[1]):
            print(f"  {err}: {count}")
        return

    console.print("\n[bold cyan]批量分析汇总报告[/bold cyan]")
    console.print(f"工单总数: [yellow]{summary['total']}[/yellow]")

    # By system table
    if summary['by_system']:
        sys_table = Table(title="按系统分布", show_header=True, header_style="bold")
        sys_table.add_column("涉及系统", style="green")
        sys_table.add_column("数量", justify="right", style="cyan")
        for sys, count in sorted(summary['by_system'].items(), key=lambda x: -x[1]):
            sys_table.add_row(sys, str(count))
        console.print(sys_table)

    # By error type table
    if summary['by_error_type']:
        err_table = Table(title="按错误类型分布", show_header=True, header_style="bold")
        err_table.add_column("错误码", style="red")
        err_table.add_column("数量", justify="right", style="cyan")
        for err, count in sorted(summary['by_error_type'].items(), key=lambda x: -x[1]):
            err_table.add_row(err, str(count))
        console.print(err_table)

    # By priority
    if summary['by_priority']:
        prio_table = Table(title="按优先级分布", show_header=True, header_style="bold")
        prio_table.add_column("优先级", style="yellow")
        prio_table.add_column("数量", justify="right", style="cyan")
        for prio in ["P1", "P2", "P3", "P4"]:
            if prio in summary['by_priority']:
                prio_style = {"P1": "red bold", "P2": "yellow bold", "P3": "white", "P4": "cyan"}.get(prio, "white")
                prio_table.add_row(f"[{prio_style}]{prio}[/{prio_style}]", str(summary['by_priority'][prio]))
        console.print(prio_table)

    # By confidence
    if summary['by_confidence']:
        conf_table = Table(title="按置信度分布", show_header=True, header_style="bold")
        conf_table.add_column("置信度", style="blue")
        conf_table.add_column("数量", justify="right", style="cyan")
        for conf, count in sorted(summary['by_confidence'].items(), key=lambda x: -x[1]):
            conf_table.add_row(conf, str(count))
        console.print(conf_table)


def print_ticket_rich(ticket_str: str, ticket_format: str):
    """Print ticket with Rich formatting."""
    if not RICH_AVAILABLE:
        print(ticket_str)
        return

    if ticket_format in ("md", "markdown"):
        # Print markdown as-is with slight formatting
        rprint("[bold cyan]工单详情:[/bold cyan]")
        print(ticket_str)
    elif ticket_format == "json":
        # Pretty print JSON
        try:
            data = json.loads(ticket_str)
            rprint("[bold cyan]工单详情 (JSON):[/bold cyan]")
            console.print_json(json.dumps(data, ensure_ascii=False, indent=2))
        except json.JSONDecodeError:
            print(ticket_str)
    else:
        # Plain text
        rprint("[bold cyan]工单详情:[/bold cyan]")
        print(ticket_str)


def display_results_table(results: list, engine: RulesEngine):
    """Display classification results as a Rich table."""
    if not RICH_AVAILABLE:
        for r in results:
            print(f"{r.log_entry.error_code} - {r.business_semantic}")
        return

    table = Table(title="接口故障工单汇总")
    table.add_column("时间", style="cyan", no_wrap=False, width=19)
    table.add_column("错误码", style="red", no_wrap=True)
    table.add_column("业务语义", style="white")
    table.add_column("涉及系统", style="green")
    table.add_column("责任方", style="yellow")
    table.add_column("优先级", justify="center")

    for r in results:
        priority_style = {
            "P1": "red bold",
            "P2": "yellow bold",
            "P3": "white",
            "P4": "cyan",
        }.get(r.priority, "white")

        table.add_row(
            r.log_entry.timestamp.strftime("%Y-%m-%d %H:%M:%S") if r.log_entry.timestamp else "N/A",
            r.log_entry.error_code or "N/A",
            r.business_semantic[:30],
            f"{r.log_entry.source_system}→{r.log_entry.target_system}",
            r.responsibility_party[:15],
            f"[{priority_style}]{r.priority}[/{priority_style}]"
        )

    console.print(table)


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="接口故障工单自动生成器 - 对接 HIS/EMR/LIS/PACS 接口日志，输入错误码和时间范围，"
                    "自动归类为「业务语义+可能责任方+建议排查顺序」，生成可直接粘贴进工单系统的结构化工单描述。",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 分析日志文件
  python -m src.cli --log-file data/sample_logs.json

  # 按错误码过滤
  python -m src.cli --log-file data/sample_logs.json --error-code TIMEOUT

  # 指定时间范围
  python -m src.cli --log-file data/sample_logs.json --start-time "2024-01-15 10:00:00" --end-time "2024-01-15 12:00:00"

  # 输出JSON格式
  python -m src.cli --log-file data/sample_logs.json --format json

  # 输出到文件
  python -m src.cli --log-file data/sample_logs.json --output tickets.txt

  # 从命令行直接指定日志内容
  echo '[{"timestamp":"2024-01-15 10:30:00","level":"ERROR","error_code":"TIMEOUT","source_system":"HIS","target_system":"EMR","message":"timeout"}]' | python -m src.cli
        """
    )

    # Input options
    input_group = parser.add_argument_group("输入选项")
    input_group.add_argument(
        "--log-file", "-f",
        help="日志文件路径 (支持 JSON/CSV/TXT 格式)"
    )
    input_group.add_argument(
        "--log-dir", "-d",
        help="日志目录路径 (批量处理目录下所有 .json/.log/.csv/.txt 文件)"
    )
    input_group.add_argument(
        "--log-content", "-c",
        help="直接传入日志内容 JSON 字符串"
    )
    input_group.add_argument(
        "--error-code",
        help="按错误码过滤 (如 TIMEOUT, AUTH_FAIL)"
    )
    input_group.add_argument(
        "--source-system",
        help="按源系统过滤 (如 HIS, LIS, PACS)"
    )
    input_group.add_argument(
        "--target-system",
        help="按目标系统过滤 (如 EMR, HIS)"
    )
    input_group.add_argument(
        "--start-time",
        help="开始时间 (格式: YYYY-MM-DD HH:MM:SS)"
    )
    input_group.add_argument(
        "--end-time",
        help="结束时间 (格式: YYYY-MM-DD HH:MM:SS)"
    )
    input_group.add_argument(
        "--level",
        choices=["ERROR", "WARN", "INFO", "ALL"],
        default="ALL",
        help="按日志级别过滤 (默认: ALL)"
    )
    input_group.add_argument(
        "--lang",
        choices=["en", "zh", "mixed"],
        default="en",
        help="指定日志语言 (默认: en, mixed=中英文混合)"
    )

    # Output options
    output_group = parser.add_argument_group("输出选项")
    output_group.add_argument(
        "--format", "-o",
        choices=["json", "csv", "md", "markdown", "text", "plain"],
        default="text",
        help="输出格式 (默认: text)"
    )
    output_group.add_argument(
        "--output",
        "-w",
        help="输出到文件而非 stdout"
    )
    output_group.add_argument(
        "--table",
        action="store_true",
        help="以表格形式显示汇总结果"
    )
    output_group.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="显示详细推理过程"
    )
    output_group.add_argument(
        "--summary-only",
        action="store_true",
        help="批量模式下只输出汇总，不输出每个工单详情"
    )
    output_group.add_argument(
        "--parallel",
        type=int,
        default=1,
        help="并行处理工单数 (默认: 1, 使用多进程需 >= 4)"
    )
    output_group.add_argument(
        "--api-key",
        help="API Key (当 FastAPI 服务启用认证时需要提供)"
    )
    output_group.add_argument(
        "--custom-rules",
        help="自定义规则文件路径 (YAML 格式，可指定目录批量加载)"
    )
    output_group.add_argument(
        "--save-to-db",
        action="store_true",
        help="保存工单到本地 SQLite 数据库"
    )
    output_group.add_argument(
        "--history",
        action="store_true",
        help="查询历史工单记录"
    )
    output_group.add_argument(
        "--db-path",
        default=get_default_db_path(),
        help=f"数据库路径 (默认: {get_default_db_path()})"
    )
    output_group.add_argument(
        "--report",
        "-r",
        help="生成 HTML 可视化报告，指定输出路径"
    )
    output_group.add_argument(
        "--webhook-url",
        help="Webhook 推送地址 (支持钉钉/飞书/企微)"
    )
    output_group.add_argument(
        "--health-overview",
        action="store_true",
        help="显示系统健康状态概览（基于日志分析）"
    )

    args = parser.parse_args()

    # Validate input
    if not args.log_file and not args.log_content and not args.log_dir and not args.history:
        # Check if stdin has data
        if not sys.stdin.isatty():
            args.log_content = sys.stdin.read()
        else:
            parser.error("必须指定 --log-file、--log-dir、从 stdin 传入数据 或 --history")

    # Handle history query mode
    if args.history:
        db = TicketDatabase(args.db_path)
        stats = db.get_statistics()

        if RICH_AVAILABLE:
            console.print("[bold cyan]工单历史记录统计[/bold cyan]")
            console.print(f"总记录数: [yellow]{stats['total']}[/yellow]")
            if stats['by_error_code']:
                err_table = Table(title="按错误码分布", show_header=True)
                err_table.add_column("错误码", style="red")
                err_table.add_column("数量", justify="right")
                for err, count in sorted(stats['by_error_code'].items(), key=lambda x: -x[1]):
                    err_table.add_row(err, str(count))
                console.print(err_table)
            if stats['by_system']:
                sys_table = Table(title="按系统分布", show_header=True)
                sys_table.add_column("系统", style="green")
                sys_table.add_column("数量", justify="right")
                for system_key, count in sorted(stats['by_system'].items(), key=lambda x: -x[1]):
                    sys_table.add_row(system_key, str(count))
                console.print(sys_table)
            if stats['by_priority']:
                prio_table = Table(title="按优先级分布", show_header=True)
                prio_table.add_column("优先级", style="yellow")
                prio_table.add_column("数量", justify="right")
                for prio, count in sorted(stats['by_priority'].items()):
                    prio_table.add_row(prio, str(count))
                console.print(prio_table)
        else:
            print("\n=== 工单历史记录统计 ===")
            print(f"总记录数: {stats['total']}")
            print("\n按错误码分布:")
            for err, count in sorted(stats['by_error_code'].items(), key=lambda x: -x[1]):
                print(f"  {err}: {count}")
            print("\n按系统分布:")
            for system_key, count in sorted(stats['by_system'].items(), key=lambda x: -x[1]):
                print(f"  {system_key}: {count}")
            print("\n按优先级分布:")
            for prio, count in sorted(stats['by_priority'].items()):
                print(f"  {prio}: {count}")

        sys.exit(0)

    try:
        # Handle batch mode (log directory)
        if args.log_dir:
            log_dir = Path(args.log_dir)
            if not log_dir.exists() or not log_dir.is_dir():
                print(f"错误: 目录不存在或不是有效目录 - {args.log_dir}", file=sys.stderr)
                sys.exit(1)

            log_files = get_log_files_from_dir(log_dir)
            if not log_files:
                print(f"警告: 目录中没有找到日志文件 - {args.log_dir}", file=sys.stderr)
                sys.exit(0)

            if RICH_AVAILABLE:
                rprint(f"[cyan]找到 {len(log_files)} 个日志文件，开始批量分析...[/cyan]")
            else:
                print(f"找到 {len(log_files)} 个日志文件，开始批量分析...")

            all_logs = []
            all_results = []
            for log_file in log_files:
                logs = parse_log_file(str(log_file), language=args.lang)
                # Apply filters
                if args.level != "ALL":
                    logs = [l for l in logs if l.level == args.level]
                if args.error_code:
                    logs = filter_logs_by_error_code(logs, args.error_code)
                if args.source_system:
                    logs = [l for l in logs if l.source_system.upper() == args.source_system.upper()]
                if args.target_system:
                    logs = [l for l in logs if l.target_system.upper() == args.target_system.upper()]
                start_time = parse_time(args.start_time) if args.start_time else None
                end_time = parse_time(args.end_time) if args.end_time else None
                if start_time or end_time:
                    logs = filter_logs_by_time(logs, start_time, end_time)
                all_logs.extend(logs)

            if not all_logs:
                print("警告: 没有找到符合条件的日志", file=sys.stderr)
                sys.exit(0)

            # Load custom rules if specified
            if args.custom_rules:
                custom_path = Path(args.custom_rules)
                if custom_path.is_dir():
                    count = get_global_loader().load_from_directory(str(custom_path))
                    if RICH_AVAILABLE:
                        rprint(f"[cyan]已从目录加载 {count} 个自定义规则文件[/cyan]")
                else:
                    get_global_loader().load_from_file(str(custom_path))
                    if RICH_AVAILABLE:
                        rprint(f"[cyan]已加载自定义规则文件: {args.custom_rules}[/cyan]")

            # Classify all logs
            engine = RulesEngine()
            if args.parallel >= 4:
                all_results = engine.classify_batch_parallel(all_logs, max_workers=args.parallel)
            else:
                all_results = engine.classify_batch(all_logs)

            # Generate summary
            summary = aggregate_batch_results(all_results)
            display_batch_summary(summary)

            # Generate tickets for all results
            if not args.summary_only:
                tickets = []
                for result in all_results:
                    ticket_data = result.to_dict()
                    ticket_data["original_message"] = result.log_entry.message
                    ticket_data["matched_rule"] = result.business_semantic
                    ticket_data["suggestion"] = "; ".join(result.troubleshooting_steps[:3]) if result.troubleshooting_steps else ""
                    ticket_data["check_order"] = result.troubleshooting_steps
                    ticket_data["system"] = f"{result.log_entry.source_system}→{result.log_entry.target_system}"
                    ticket_data["responsibility"] = result.responsibility_party
                    ticket_str = create_ticket(ticket_data, args.format)
                    tickets.append(ticket_str)

                # Save to database if requested
                if args.save_to_db:
                    db = TicketDatabase(args.db_path)
                    for result in all_results:
                        ticket_data = result.to_dict()
                        ticket_data["original_message"] = result.log_entry.message
                        ticket_data["matched_rule"] = result.business_semantic
                        ticket_data["suggestion"] = "; ".join(result.troubleshooting_steps[:3]) if result.troubleshooting_steps else ""
                        ticket_data["check_order"] = result.troubleshooting_steps
                        ticket_data["system"] = f"{result.log_entry.source_system}→{result.log_entry.target_system}"
                        ticket_data["responsibility"] = result.responsibility_party
                        ticket_data["responsibility_team"] = result.responsibility_team
                        ticket_data["ticket_text"] = create_ticket(ticket_data, args.format)
                        ticket_data["format"] = args.format
                        ticket_data["timestamp"] = result.log_entry.timestamp.strftime("%Y-%m-%d %H:%M:%S") if result.log_entry.timestamp else datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        db.save_ticket(ticket_data)
                    if RICH_AVAILABLE:
                        rprint(f"[green]已保存 {len(all_results)} 条工单到数据库: {args.db_path}[/green]")
                    else:
                        print(f"已保存 {len(all_results)} 条工单到数据库: {args.db_path}")

                output_content = "\n" + "="*60 + "\n".join([f"\n{t}" for t in tickets])

                if args.output:
                    output_path = Path(args.output)
                    output_path.write_text(output_content, encoding="utf-8")
                    if RICH_AVAILABLE:
                        rprint(f"[green]工单已保存到: {args.output}[/green]")
                    else:
                        print(f"工单已保存到: {args.output}")
                else:
                    print(output_content)
            else:
                if RICH_AVAILABLE:
                    rprint("[yellow]已启用汇总模式，只显示统计信息[/yellow]")
                else:
                    print("已启用汇总模式，只显示统计信息")

            # Push to webhook if requested
            if args.webhook_url and not args.summary_only:
                webhook_tickets_data = []
                for result in all_results:
                    ticket_data = result.to_dict()
                    ticket_data["title"] = f"[{result.log_entry.source_system}→{result.log_entry.target_system}] {result.log_entry.error_code} - {result.business_semantic}"
                    ticket_data["system"] = f"{result.log_entry.source_system}→{result.log_entry.target_system}"
                    ticket_data["responsibility"] = result.responsibility_party
                    ticket_data["suggestion"] = "; ".join(result.troubleshooting_steps[:3]) if result.troubleshooting_steps else ""
                    webhook_tickets_data.append(ticket_data)

                try:
                    pusher = WebhookPusher(args.webhook_url)
                    success = pusher.push(webhook_tickets_data)
                    if success:
                        if RICH_AVAILABLE:
                            rprint(f"[green]Webhook 推送成功，共 {len(webhook_tickets_data)} 条工单[/green]")
                        else:
                            print(f"Webhook 推送成功，共 {len(webhook_tickets_data)} 条工单")
                    else:
                        if RICH_AVAILABLE:
                            rprint(f"[red]Webhook 推送失败[/red]")
                        else:
                            print("Webhook 推送失败")
                except Exception as e:
                    if RICH_AVAILABLE:
                        rprint(f"[red]Webhook 错误: {e}[/red]")
                    else:
                        print(f"Webhook 错误: {e}")

            sys.exit(0)

        # Single file or content mode
        # Parse logs
        if args.log_file:
            log_path = Path(args.log_file)
            if not log_path.exists():
                print(f"错误: 文件不存在 - {args.log_file}", file=sys.stderr)
                sys.exit(1)
            logs = parse_log_file(str(log_path), language=args.lang)
        else:
            logs = parse_log_content(args.log_content, language=args.lang)

        # Filter by level
        if args.level != "ALL":
            logs = [l for l in logs if l.level == args.level]

        # Filter by error code
        if args.error_code:
            logs = filter_logs_by_error_code(logs, args.error_code)

        # Filter by source/target system
        if args.source_system:
            logs = [l for l in logs if l.source_system.upper() == args.source_system.upper()]
        if args.target_system:
            logs = [l for l in logs if l.target_system.upper() == args.target_system.upper()]

        # Filter by time
        start_time = parse_time(args.start_time) if args.start_time else None
        end_time = parse_time(args.end_time) if args.end_time else None
        if start_time or end_time:
            logs = filter_logs_by_time(logs, start_time, end_time)

        if not logs:
            print("警告: 没有找到符合条件的日志", file=sys.stderr)
            sys.exit(0)

        # Load custom rules if specified
        if args.custom_rules:
            custom_path = Path(args.custom_rules)
            if custom_path.is_dir():
                count = get_global_loader().load_from_directory(str(custom_path))
                if RICH_AVAILABLE:
                    rprint(f"[cyan]已从目录加载 {count} 个自定义规则文件[/cyan]")
            else:
                get_global_loader().load_from_file(str(custom_path))
                if RICH_AVAILABLE:
                    rprint(f"[cyan]已加载自定义规则文件: {args.custom_rules}[/cyan]")

        # Classify logs
        engine = RulesEngine()
        if args.parallel >= 4:
            results = engine.classify_batch_parallel(logs, max_workers=args.parallel)
        else:
            results = engine.classify_batch(logs)

        # Generate tickets
        tickets = []
        for result in results:
            ticket_data = result.to_dict()
            # Add original message for ticket
            ticket_data["original_message"] = result.log_entry.message
            ticket_data["matched_rule"] = result.business_semantic
            ticket_data["suggestion"] = "; ".join(result.troubleshooting_steps[:3]) if result.troubleshooting_steps else ""
            ticket_data["check_order"] = result.troubleshooting_steps
            # Add system field for ticket title
            ticket_data["system"] = f"{result.log_entry.source_system}→{result.log_entry.target_system}"
            # Map responsibility fields
            ticket_data["responsibility"] = result.responsibility_party

            ticket_str = create_ticket(ticket_data, args.format)
            tickets.append(ticket_str)

            # Save to database if requested
            if args.save_to_db:
                ticket_data["responsibility_team"] = result.responsibility_team
                ticket_data["ticket_text"] = ticket_str
                ticket_data["format"] = args.format
                ticket_data["timestamp"] = result.log_entry.timestamp.strftime("%Y-%m-%d %H:%M:%S") if result.log_entry.timestamp else datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                db = TicketDatabase(args.db_path)
                db.save_ticket(ticket_data)

            if args.verbose:
                print(f"\n{'='*60}")
                print(f"[{result.log_entry.error_code}] {result.business_semantic}")
                print(f"  涉及系统: {result.log_entry.source_system} → {result.log_entry.target_system}")
                print(f"  责任方: {result.responsibility_party} ({result.responsibility_team})")
                print(f"  优先级: {result.priority}")
                print(f"  置信度: {result.confidence}")
                print(f"  排查步骤:")
                for step in result.troubleshooting_steps:
                    print(f"    - {step}")

        # Output
        output_content = "\n" + "="*60 + "\n".join([f"\n{t}" for t in tickets])

        if args.output:
            output_path = Path(args.output)
            output_path.write_text(output_content, encoding="utf-8")
            if RICH_AVAILABLE:
                rprint(f"[green]工单已保存到: {args.output}[/green]")
            else:
                print(f"工单已保存到: {args.output}")
        else:
            if args.table and not args.verbose:
                display_results_table(results, engine)
            print(output_content)

        # Generate HTML report if requested
        if args.report:
            report_tickets_data = []
            for result in results:
                ticket_data = result.to_dict()
                ticket_data["title"] = f"[{result.log_entry.source_system}→{result.log_entry.target_system}] {result.log_entry.error_code} - {result.business_semantic}"
                ticket_data["system"] = f"{result.log_entry.source_system}→{result.log_entry.target_system}"
                ticket_data["responsibility"] = result.responsibility_party
                ticket_data["created_at"] = result.log_entry.timestamp.strftime("%Y-%m-%d %H:%M:%S") if result.log_entry.timestamp else datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                report_tickets_data.append(ticket_data)

            report_path = generate_html_report(report_tickets_data, args.report)
            if RICH_AVAILABLE:
                rprint(f"[green]HTML 报告已生成: {report_path}[/green]")
            else:
                print(f"HTML 报告已生成: {report_path}")

        # Push to webhook if requested
        if args.webhook_url:
            webhook_tickets_data = []
            for result in results:
                ticket_data = result.to_dict()
                ticket_data["title"] = f"[{result.log_entry.source_system}→{result.log_entry.target_system}] {result.log_entry.error_code} - {result.business_semantic}"
                ticket_data["system"] = f"{result.log_entry.source_system}→{result.log_entry.target_system}"
                ticket_data["responsibility"] = result.responsibility_party
                ticket_data["created_at"] = result.log_entry.timestamp.strftime("%Y-%m-%d %H:%M:%S") if result.log_entry.timestamp else datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                ticket_data["suggestion"] = "; ".join(result.troubleshooting_steps[:3]) if result.troubleshooting_steps else ""
                webhook_tickets_data.append(ticket_data)

            try:
                pusher = WebhookPusher(args.webhook_url)
                success = pusher.push(webhook_tickets_data)
                if success:
                    if RICH_AVAILABLE:
                        rprint(f"[green]Webhook 推送成功，共 {len(webhook_tickets_data)} 条工单[/green]")
                    else:
                        print(f"Webhook 推送成功，共 {len(webhook_tickets_data)} 条工单")
                else:
                    if RICH_AVAILABLE:
                        rprint(f"[red]Webhook 推送失败[/red]")
                    else:
                        print("Webhook 推送失败")
            except Exception as e:
                if RICH_AVAILABLE:
                    rprint(f"[red]Webhook 错误: {e}[/red]")
                else:
                    print(f"Webhook 错误: {e}")

        # Health overview mode
        if args.health_overview:
            if not logs and not all_logs:
                print("错误: 没有日志数据可用于健康评估", file=sys.stderr)
                sys.exit(1)

            # Use all_logs in batch mode, otherwise logs
            logs_to_analyze = all_logs if args.log_dir else logs

            # Calculate health scores
            health_scores = calculate_health_scores_from_logs(logs_to_analyze)

            if not health_scores:
                if RICH_AVAILABLE:
                    rprint("[yellow]没有足够的日志数据计算健康评分[/yellow]")
                else:
                    print("没有足够的日志数据计算健康评分")
                sys.exit(0)

            # Display health overview
            if RICH_AVAILABLE:
                console.print("\n[bold cyan]系统健康状态概览[/bold cyan]")

                # Summary table
                summary_table = Table(title="健康评分汇总", show_header=True, header_style="bold")
                summary_table.add_column("系统", style="cyan")
                summary_table.add_column("评分", justify="center", style="yellow")
                summary_table.add_column("等级", style="green")
                summary_table.add_column("错误率", justify="right", style="red")
                summary_table.add_column("超时率", justify="right", style="magenta")

                grade_colors = {
                    "Excellent": "green",
                    "Good": "cyan",
                    "Fair": "yellow",
                    "Poor": "red",
                    "Critical": "red bold"
                }

                for hs in health_scores:
                    grade_style = grade_colors.get(hs.grade, "white")
                    error_rate = f"{hs.metrics.error_rate * 100:.1f}%"
                    timeout_rate = f"{hs.metrics.timeout_rate * 100:.1f}%"

                    summary_table.add_row(
                        hs.system_name,
                        str(hs.score),
                        f"[{grade_style}]{hs.grade}[/{grade_style}]",
                        error_rate,
                        timeout_rate
                    )

                console.print(summary_table)

                # Details for each system
                for hs in health_scores:
                    if hs.issues:
                        console.print(f"\n[bold]{hs.system_name}[/bold] 问题与建议:")
                        for issue in hs.issues:
                            console.print(f"  [red]![/red] {issue}")
                        for rec in hs.recommendations:
                            console.print(f"  [blue]→[/blue] {rec}")
            else:
                print("\n=== 系统健康状态概览 ===")
                for hs in health_scores:
                    print(f"\n{hs.system_name}: 评分 {hs.score}/100 ({hs.grade})")
                    print(f"  错误率: {hs.metrics.error_rate * 100:.1f}%")
                    print(f"  超时率: {hs.metrics.timeout_rate * 100:.1f}%")
                    if hs.issues:
                        print("  问题:")
                        for issue in hs.issues:
                            print(f"    - {issue}")
                    if hs.recommendations:
                        print("  建议:")
                        for rec in hs.recommendations:
                            print(f"    - {rec}")

            sys.exit(0)

    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()