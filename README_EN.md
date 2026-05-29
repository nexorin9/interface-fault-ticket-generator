# Interface Fault Ticket Generator

Interface Fault Ticket Generator — Given HIS/EMR/LIS/PACS interface logs, input error codes and time range, automatically classify as "business semantics + possible responsible party + suggested investigation order", generate structured ticket descriptions that can be directly pasted into the ticket system. For IT department engineers.

## Features

- **Multi-format Log Parsing**: Supports JSON, CSV, plain text regex matching
- **Intelligent Error Code Classification**: Maps error codes to business semantics
- **Responsible Party Inference**: Infers possible responsible party based on system source (IT department/vendor/business department)
- **Investigation Order Topological Sorting**: Generates optimal investigation order based on system dependencies
- **Multi-format Ticket Output**: Supports JSON/CSV/Markdown/plain text
- **Confidence Evaluation**: Evaluates confidence of classification results, prompts for manual review
- **Batch Analysis**: Supports directory batch processing and summary reports
- **System Health Scoring**: Calculates health scores for each system within the time range
- **Webhook Push**: Supports DingTalk/Feishu/Enterprise WeChat Webhook

## Tech Stack

- Python (core engine: log parsing, rule engine, ticket generation)
- TypeScript/Node.js (CLI tool)
- FastAPI (HTTP API service)

## Installation

### Python Environment

```bash
# Clone the project
git clone <repository-url>
cd interface-fault-ticket-generator

# Install dependencies
pip install -r requirements.txt

# Local install
pip install -e .
```

### Node.js CLI

```bash
npm install
npm run build
npm link
```

### Quick Start

```bash
# Analyze log file
python -m src.cli --log-file data/sample_logs.json --format markdown

# Filter by log level (ERROR/WARN/INFO)
python -m src.cli --log-file data/sample_logs.json --level ERROR

# Specify log language (default en, supports zh/mixed Chinese-English)
python -m src.cli --log-file data/sample_logs.json --lang zh

# Batch analysis
python -m src.cli --log-dir ./logs --summary-only

# Start API service
python -m src.api.main

# Use CLI to call API
interface-ticket-cli --log-file data/sample_logs.json --format table
```

## Example Output

### Markdown Format Ticket

```markdown
## Interface Fault Ticket

- **Error Code**: TIMEOUT_001
- **Business Semantic**: EMR connection timeout
- **Possible Responsible Party**: IT Department (Network Team) / EMR Vendor
- **Investigation Order**: 1. Check network connectivity 2. Check EMR service status 3. Check interface configuration
- **Confidence**: High
- **Suggestion**: Prioritize checking network layer issues, then contact EMR vendor to confirm service status
```

## Project Structure

```
interface-fault-ticket-generator/
├── src/
│   ├── adapters/       # Log adapter layer
│   ├── rules/         # Rule engine
│   ├── simulator/      # Log simulator
│   ├── api/            # FastAPI service
│   ├── cli.py          # Python CLI
│   └── ticket_generator.py
├── data/
│   ├── error_codes.yaml
│   ├── systems.yaml
│   ├── topology.yaml
│   └── sample_logs.json
├── tests/
└── README.md
```

### Docker Startup

```bash
# Start API service
docker-compose up api

# Use CLI container (need to start api first)
docker-compose run --rm cli --log-file data/sample_logs.json --format table

# One-click start development environment
docker-compose -f docker-compose.yml -f Dockerfile.dev up
```

## One-Click Scripts

The project provides common analysis scripts in the `scripts/` directory for one-click execution of common scenarios:

```bash
# Analyze today's logs (show only ERROR level)
./scripts/analyze-today.sh

# Analyze custom directory
./scripts/analyze-today.sh /path/to/logs

# Error logs only
./scripts/analyze-error-only.sh

# Specify log file
./scripts/analyze-error-only.sh data/sample_logs.json

# Generate weekly report HTML
./scripts/batch-weekly-report.sh

# Specify log directory and output file
./scripts/batch-weekly-report.sh /path/to/logs weekly-report.html
```

## Configuration

Rule configuration files are in the `data/` directory:

- `error_codes.yaml`: Error code to business semantic mapping
- `systems.yaml`: System definitions and responsible parties
- `topology.yaml`: System dependency topology
- `responsibility.yaml`: Responsible parties and investigation order rules

## Custom Rule Extension

Supports extending the rule library via YAML files without modifying code.

### Basic Usage

```bash
# Specify custom rule file
python -m src.cli --log-file data/sample_logs.json --custom-rules my_custom_rules.yaml

# Specify custom rule directory (batch load)
python -m src.cli --log-file data/sample_logs.json --custom-rules ./custom_rules/
```

### Custom Rule File Format

```yaml
# Custom error codes
error_codes:
  CUSTOM_ERROR:
    business_semantic: "Custom error"
    description: "User defined error description"
    default_priority: "P2"

# Custom systems
systems:
  CUSTOM_SYSTEM:
    name: "Custom System"
    description: "Custom system description"
    category: "Test"
    responsibility_party: "Test Team"

# Custom topology
topology:
  CUSTOM_SYSTEM:
    depends_on: ["HIS"]

# Custom responsibility
responsibility:
  parties:
    CustomParty:
      name: "Custom Responsible Party"
      team: "Custom Team"
      contact: "custom@example.com"
```

### Merging Rules

Custom rules are automatically merged with built-in rules. Custom rules with the same key values will override built-in rules.

## API Authentication

The FastAPI service supports optional API Key authentication:

### Enable Authentication

Set the environment variable `API_KEYS` (multiple keys separated by commas):

```bash
# Linux/macOS
export API_KEYS="your-secret-api-key-1,your-secret-api-key-2"

# Windows
set API_KEYS=your-secret-api-key-1,your-secret-api-key-2

# Or use single key
export INTERFACE_TICKET_API_KEY=your-secret-api-key
```

### Calling Method

Use the `X-API-Key` request header to carry the API key:

```bash
# Python CLI
python -m src.cli --log-file data/sample_logs.json --api-key your-secret-api-key

# TypeScript CLI
interface-ticket-cli --log-file data/sample_logs.json --api-key your-secret-api-key

# HTTP API
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-secret-api-key" \
  -d '{"logs": [...]}'
```

If `API_KEYS` environment variable is not set, API authentication is disabled (allows all requests).

## API Documentation

After starting the API service, interactive documentation can be accessed at:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json
- **Endpoint Description**: http://localhost:8000/api/v1/endpoints

## License

MIT

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
