"""HTML 可视化报告生成器"""

from datetime import datetime
from pathlib import Path
from typing import Optional


# HTML 报告模板 - 使用 {{ }} 作为 Jinja2 风格占位符
HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>接口故障工单分析报告</title>
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; background: #f5f7fa; color: #333; line-height: 1.6; }
        .container { max-width: 1400px; margin: 0 auto; padding: 20px; }
        .header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; border-radius: 12px; margin-bottom: 24px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }
        .header h1 { font-size: 28px; margin-bottom: 8px; }
        .header .meta { opacity: 0.9; font-size: 14px; }
        .stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px; margin-bottom: 24px; }
        .stat-card { background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); }
        .stat-card .label { font-size: 13px; color: #666; margin-bottom: 4px; }
        .stat-card .value { font-size: 32px; font-weight: 700; }
        .stat-card .value.high { color: #e74c3c; }
        .stat-card .value.medium { color: #f39c12; }
        .stat-card .value.low { color: #27ae60; }
        .charts-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(450px, 1fr)); gap: 20px; margin-bottom: 24px; }
        .chart-card { background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); }
        .chart-card h3 { font-size: 16px; color: #333; margin-bottom: 16px; padding-bottom: 8px; border-bottom: 2px solid #f0f0f0; }
        .chart { height: 300px; }
        .filter-section { background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); margin-bottom: 24px; }
        .filter-section h3 { font-size: 16px; color: #333; margin-bottom: 16px; }
        .filters { display: flex; flex-wrap: wrap; gap: 12px; }
        .filter-group { display: flex; align-items: center; gap: 8px; }
        .filter-group label { font-size: 13px; color: #666; }
        .filter-group select, .filter-group input { padding: 8px 12px; border: 1px solid #ddd; border-radius: 6px; font-size: 14px; min-width: 150px; }
        .filter-group select:focus, .filter-group input:focus { outline: none; border-color: #667eea; }
        .tickets-table-section { background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); }
        .tickets-table-section h3 { font-size: 16px; color: #333; margin-bottom: 16px; }
        table { width: 100%; border-collapse: collapse; }
        th, td { text-align: left; padding: 12px; border-bottom: 1px solid #eee; }
        th { background: #f8f9fa; font-weight: 600; color: #555; font-size: 13px; }
        tr:hover { background: #f8f9fa; }
        .priority-tag { display: inline-block; padding: 4px 10px; border-radius: 12px; font-size: 12px; font-weight: 600; }
        .priority-tag.high { background: #fde8e8; color: #e74c3c; }
        .priority-tag.medium { background: #fef3cd; color: #f39c12; }
        .priority-tag.low { background: #e8f8f0; color: #27ae60; }
        .confidence-tag { display: inline-block; padding: 4px 10px; border-radius: 12px; font-size: 12px; }
        .confidence-tag.high { background: #e8f8f0; color: #27ae60; }
        .confidence-tag.medium { background: #fef3cd; color: #f39c12; }
        .confidence-tag.low { background: #fde8e8; color: #e74c3c; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>接口故障工单分析报告</h1>
            <div class="meta">
                <span>生成时间: {{GENERATE_TIME}}</span> |
                <span>工单总数: {{TOTAL_COUNT}}</span>
            </div>
        </div>

        <div class="stats-grid">
            <div class="stat-card">
                <div class="label">工单总数</div>
                <div class="value">{{TOTAL_COUNT}}</div>
            </div>
            <div class="stat-card">
                <div class="label">高优先级</div>
                <div class="value high">{{HIGH_COUNT}}</div>
            </div>
            <div class="stat-card">
                <div class="label">中优先级</div>
                <div class="value medium">{{MEDIUM_COUNT}}</div>
            </div>
            <div class="stat-card">
                <div class="label">低优先级</div>
                <div class="value low">{{LOW_COUNT}}</div>
            </div>
            <div class="stat-card">
                <div class="label">高置信度</div>
                <div class="value">{{HIGH_CONF}}</div>
            </div>
            <div class="stat-card">
                <div class="label">低置信度</div>
                <div class="value">{{LOW_CONF}}</div>
            </div>
        </div>

        <div class="charts-grid">
            <div class="chart-card">
                <h3>工单优先级分布</h3>
                <div id="priorityChart" class="chart"></div>
            </div>
            <div class="chart-card">
                <h3>按系统分布</h3>
                <div id="systemChart" class="chart"></div>
            </div>
            <div class="chart-card">
                <h3>按错误类型分布</h3>
                <div id="errorChart" class="chart"></div>
            </div>
            <div class="chart-card">
                <h3>工单时间趋势</h3>
                <div id="timelineChart" class="chart"></div>
            </div>
        </div>

        <div class="filter-section">
            <h3>筛选条件</h3>
            <div class="filters">
                <div class="filter-group">
                    <label>系统:</label>
                    <select id="filterSystem" onchange="filterTable()">
                        <option value="">全部</option>
                        {{SYSTEM_OPTIONS}}
                    </select>
                </div>
                <div class="filter-group">
                    <label>错误类型:</label>
                    <select id="filterError" onchange="filterTable()">
                        <option value="">全部</option>
                        {{ERROR_OPTIONS}}
                    </select>
                </div>
                <div class="filter-group">
                    <label>优先级:</label>
                    <select id="filterPriority" onchange="filterTable()">
                        <option value="">全部</option>
                        <option value="HIGH">高</option>
                        <option value="MEDIUM">中</option>
                        <option value="LOW">低</option>
                    </select>
                </div>
                <div class="filter-group">
                    <label>日期:</label>
                    <input type="date" id="filterDate" onchange="filterTable()">
                </div>
                <button onclick="resetFilters()" style="padding: 8px 16px; background: #667eea; color: white; border: none; border-radius: 6px; cursor: pointer;">重置筛选</button>
            </div>
        </div>

        <div class="tickets-table-section">
            <h3>工单详情列表</h3>
            <table id="ticketsTable">
                <thead>
                    <tr>
                        <th>时间</th>
                        <th>标题</th>
                        <th>涉及系统</th>
                        <th>错误码</th>
                        <th>优先级</th>
                        <th>责任方</th>
                        <th>置信度</th>
                    </tr>
                </thead>
                <tbody>
                    {{TABLE_ROWS}}
                </tbody>
            </table>
        </div>
    </div>

    <script>
        const priorityChart = echarts.init(document.getElementById('priorityChart'));
        const systemChart = echarts.init(document.getElementById('systemChart'));
        const errorChart = echarts.init(document.getElementById('errorChart'));
        const timelineChart = echarts.init(document.getElementById('timelineChart'));

        priorityChart.setOption({
            tooltip: { trigger: 'item' },
            legend: { bottom: 0 },
            color: ['#e74c3c', '#f39c12', '#27ae60'],
            series: [{
                name: '优先级分布',
                type: 'pie',
                radius: ['40%', '70%'],
                avoidLabelOverlap: false,
                itemStyle: { borderRadius: 8, borderColor: '#fff', borderWidth: 2 },
                label: { show: true, formatter: '{b}: {c} ({d}%)' },
                data: [
                    { value: {{HIGH_COUNT}}, name: '高优先级' },
                    { value: {{MEDIUM_COUNT}}, name: '中优先级' },
                    { value: {{LOW_COUNT}}, name: '低优先级' }
                ]
            }]
        });

        systemChart.setOption({
            tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
            color: ['#667eea'],
            xAxis: { type: 'category', data: {{SYSTEM_LABELS}} },
            yAxis: { type: 'value' },
            series: [{
                name: '工单数量',
                type: 'bar',
                data: {{SYSTEM_DATA}},
                itemStyle: { borderRadius: [4, 4, 0, 0] }
            }]
        });

        errorChart.setOption({
            tooltip: { trigger: 'item' },
            color: ['#e74c3c', '#f39c12', '#27ae60', '#3498db', '#9b59b6'],
            series: [{
                name: '错误类型',
                type: 'pie',
                radius: '60%',
                center: ['50%', '50%'],
                data: {{ERROR_DATA}},
                emphasis: { itemStyle: { shadowBlur: 10, shadowOffsetX: 0, shadowColor: 'rgba(0, 0, 0, 0.5)' } }
            }]
        });

        timelineChart.setOption({
            tooltip: { trigger: 'axis' },
            legend: { data: ['工单数量'], bottom: 0 },
            color: ['#667eea'],
            xAxis: { type: 'category', data: {{TIMELINE_LABELS}} },
            yAxis: { type: 'value' },
            series: [{
                name: '工单数量',
                type: 'line',
                smooth: true,
                data: {{TIMELINE_DATA}},
                areaStyle: { opacity: 0.3 }
            }]
        });

        function filterTable() {
            const systemFilter = document.getElementById('filterSystem').value;
            const errorFilter = document.getElementById('filterError').value;
            const priorityFilter = document.getElementById('filterPriority').value;
            const dateFilter = document.getElementById('filterDate').value;

            const rows = document.querySelectorAll('#ticketsTable tbody tr');
            rows.forEach(row => {
                const system = row.getAttribute('data-system');
                const error = row.getAttribute('data-error');
                const priority = row.getAttribute('data-priority');
                const date = row.getAttribute('data-date');

                let show = true;
                if (systemFilter && system !== systemFilter) show = false;
                if (errorFilter && error !== errorFilter) show = false;
                if (priorityFilter && priority !== priorityFilter) show = false;
                if (dateFilter && date && !date.startsWith(dateFilter)) show = false;

                row.style.display = show ? '' : 'none';
            });
        }

        function resetFilters() {
            document.getElementById('filterSystem').value = '';
            document.getElementById('filterError').value = '';
            document.getElementById('filterPriority').value = '';
            document.getElementById('filterDate').value = '';
            filterTable();
        }

        window.addEventListener('resize', function() {
            priorityChart.resize();
            systemChart.resize();
            errorChart.resize();
            timelineChart.resize();
        });
    </script>
</body>
</html>"""


class HTMLReportGenerator:
    """HTML 报告生成器"""

    def __init__(self, tickets_data: list, title: str = "接口故障工单分析报告"):
        self.tickets_data = tickets_data
        self.title = title

    def _calculate_stats(self) -> dict:
        stats = {
            "总数": len(self.tickets_data),
            "高优先级": 0,
            "中优先级": 0,
            "低优先级": 0,
            "高置信度": 0,
            "低置信度": 0,
        }

        for ticket in self.tickets_data:
            priority = ticket.get("priority", "MEDIUM")
            confidence = ticket.get("confidence", 1.0)

            if priority == "HIGH":
                stats["高优先级"] += 1
            elif priority == "MEDIUM":
                stats["中优先级"] += 1
            elif priority == "LOW":
                stats["低优先级"] += 1

            if isinstance(confidence, str):
                if confidence.lower() == "high":
                    stats["高置信度"] += 1
                elif confidence.lower() == "low":
                    stats["低置信度"] += 1
            elif isinstance(confidence, (int, float)):
                if confidence >= 0.7:
                    stats["高置信度"] += 1
                elif confidence < 0.5:
                    stats["低置信度"] += 1

        return stats

    def _extract_filter_options(self) -> dict:
        systems = set()
        errors = set()

        for ticket in self.tickets_data:
            system = ticket.get("system", "")
            if "→" in system:
                systems.add(system)
            error_code = ticket.get("error_code", "")
            if error_code:
                errors.add(error_code)

        return {
            "系统列表": sorted(list(systems)),
            "错误类型列表": sorted(list(errors)),
        }

    def _prepare_chart_data(self) -> dict:
        by_system = {}
        by_error = {}
        by_date = {}

        for ticket in self.tickets_data:
            system = ticket.get("system", "未知")
            error_code = ticket.get("error_code", "UNKNOWN")
            created_at = ticket.get("created_at", "")
            date_key = created_at[:10] if created_at else "未知"

            by_system[system] = by_system.get(system, 0) + 1
            by_error[error_code] = by_error.get(error_code, 0) + 1
            by_date[date_key] = by_date.get(date_key, 0) + 1

        sorted_dates = sorted(by_date.keys())

        return {
            "系统标签": list(by_system.keys()),
            "系统数据": list(by_system.values()),
            "错误类型数据": sorted(by_error.items(), key=lambda x: -x[1])[:10],
            "时间标签": sorted_dates,
            "时间数据": [by_date[d] for d in sorted_dates],
        }

    def generate(self, output_path: str) -> str:
        stats = self._calculate_stats()
        filter_options = self._extract_filter_options()
        chart_data = self._prepare_chart_data()

        # Build system options HTML
        system_options = "\n".join([f'<option value="{s}">{s}</option>' for s in filter_options["系统列表"]])
        error_options = "\n".join([f'<option value="{e}">{e}</option>' for e in filter_options["错误类型列表"]])

        # Build table rows
        table_rows = []
        for ticket in self.tickets_data:
            confidence = ticket.get("confidence", 1.0)
            if isinstance(confidence, str):
                conf_str = confidence
                conf_level = confidence.lower()
            else:
                conf_str = f"{confidence:.0%}"
                conf_level = "high" if confidence >= 0.7 else "medium" if confidence >= 0.5 else "low"

            priority = ticket.get("priority", "MEDIUM")
            created_at = ticket.get("created_at", "N/A")
            date_val = created_at[:10] if created_at else ""

            table_rows.append(f'''
                <tr data-system="{ticket.get('system', '')}" data-error="{ticket.get('error_code', '')}" data-priority="{priority}" data-date="{date_val}">
                    <td>{created_at}</td>
                    <td>{ticket.get('title', '未知')}</td>
                    <td>{ticket.get('system', '未知')}</td>
                    <td>{ticket.get('error_code', 'N/A')}</td>
                    <td><span class="priority-tag {priority.lower()}">{priority}</span></td>
                    <td>{ticket.get('responsibility', '待确认')}</td>
                    <td><span class="confidence-tag {conf_level}">{conf_str}</span></td>
                </tr>
            ''')

        # Build error chart data
        error_chart_data = []
        for name, val in chart_data["错误类型数据"]:
            error_chart_data.append(f'{{ name: "{name}", value: {val} }}')
        error_data_str = "[" + ", ".join(error_chart_data) + "]"

        # Replace placeholders
        html_content = HTML_TEMPLATE
        html_content = html_content.replace("{{GENERATE_TIME}}", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        html_content = html_content.replace("{{TOTAL_COUNT}}", str(stats["总数"]))
        html_content = html_content.replace("{{HIGH_COUNT}}", str(stats["高优先级"]))
        html_content = html_content.replace("{{MEDIUM_COUNT}}", str(stats["中优先级"]))
        html_content = html_content.replace("{{LOW_COUNT}}", str(stats["低优先级"]))
        html_content = html_content.replace("{{HIGH_CONF}}", str(stats["高置信度"]))
        html_content = html_content.replace("{{LOW_CONF}}", str(stats["低置信度"]))
        html_content = html_content.replace("{{SYSTEM_OPTIONS}}", system_options)
        html_content = html_content.replace("{{ERROR_OPTIONS}}", error_options)
        html_content = html_content.replace("{{SYSTEM_LABELS}}", str(chart_data["系统标签"]))
        html_content = html_content.replace("{{SYSTEM_DATA}}", str(chart_data["系统数据"]))
        html_content = html_content.replace("{{ERROR_DATA}}", error_data_str)
        html_content = html_content.replace("{{TIMELINE_LABELS}}", str(chart_data["时间标签"]))
        html_content = html_content.replace("{{TIMELINE_DATA}}", str(chart_data["时间数据"]))
        html_content = html_content.replace("{{TABLE_ROWS}}", "\n".join(table_rows))

        output = Path(output_path)
        output.write_text(html_content, encoding="utf-8")
        return str(output)


def generate_html_report(tickets_data: list, output_path: str, title: str = "接口故障工单分析报告") -> str:
    """快捷函数：生成 HTML 报告"""
    generator = HTMLReportGenerator(tickets_data, title)
    return generator.generate(output_path)