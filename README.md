# AppInsight RCA Agent 🔍

> **Automated Root Cause Analysis using Model Context Protocol and Azure Application Insights**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)

## Overview

AppInsight RCA Agent is an intelligent root cause analysis system that automates incident investigation using the Model Context Protocol (MCP) and Azure Application Insights. It employs a Plan-Act-Reason loop with Claude 3.5 Sonnet to systematically analyze distributed system failures.

### Key Features

- 🤖 **Autonomous Investigation**: Uses AI-driven Plan-Act-Reason loop for systematic analysis
- 🔌 **MCP Architecture**: Clean separation between data access (MCP server) and reasoning (agent)
- 📊 **Multi-Signal Correlation**: Analyzes exceptions, dependencies, traces, and requests together
- ⚡ **Real-time Analysis**: Processes Azure Monitor alerts automatically
- 📝 **Structured Output**: Generates clear timelines, evidence, and actionable recommendations
- 🐳 **Production Ready**: Docker support with Azure deployment scripts

## Architecture

```
┌─────────────────┐
│  User / Alert   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   RCA Agent     │  ← Claude 3.5 Sonnet
│  (Plan-Act-     │     (Reasoning)
│   Reason Loop)  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   MCP Server    │  ← Exposes AI Tools
│ (App Insights)  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Azure App       │  ← Data Source
│ Insights /      │
│ Log Analytics   │
└─────────────────┘
```

## Quick Start

### Prerequisites

- Python 3.9 or higher
- Azure Application Insights workspace
- Azure service principal with Log Analytics Reader role
- Anthropic API key (for Claude) or OpenAI API key

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/divyasingh279/AppinsightAgent.git
cd AppinsightAgent
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Configure environment variables**
```bash
cp .env.example .env
# Edit .env with your credentials
```

Required environment variables:
```bash
# Azure Configuration
AZURE_WORKSPACE_ID=your-log-analytics-workspace-id
AZURE_TENANT_ID=your-tenant-id
AZURE_CLIENT_ID=your-client-id
AZURE_CLIENT_SECRET=your-client-secret

# LLM Configuration
ANTHROPIC_API_KEY=your-anthropic-key
```

### Basic Usage

**Run a basic analysis:**
```bash
python examples/basic_analysis.py
```

**Process an alert:**
```bash
python examples/alert_integration.py
```

**Test MCP tools directly:**
```bash
python examples/custom_tools.py
```

## Usage Examples

### Programmatic Usage

```python
import asyncio
from src.agent.rca_agent import RCAAgent

async def analyze_incident():
    incident = """
    PaymentService experiencing 500 errors starting at 14:30 UTC.
    Error rate jumped from 0.1% to 15%. Users cannot complete checkout.
    """
    
    agent = RCAAgent()
    try:
        analysis = await agent.analyze_incident(incident)
        print(analysis)
    finally:
        await agent.close()

asyncio.run(analyze_incident())
```

### Using MCP Tools Directly

```python
from src.agent.rca_agent import RCAAgent

agent = RCAAgent()
await agent.connect_to_mcp_server()

# Query exceptions
result = await agent.execute_tool(
    "query_exceptions",
    {
        "service_name": "PaymentService",
        "time_range_hours": 24,
        "limit": 100
    }
)

# Cross-signal analysis
correlation = await agent.execute_tool(
    "cross_signal_analysis",
    {
        "service_name": "PaymentService",
        "time_range_hours": 24
    }
)
```

## Available MCP Tools

The MCP server exposes the following tools:

| Tool | Description |
|------|-------------|
| `query_exceptions` | Query Application Insights exceptions by service, time range, and type |
| `query_dependencies` | Query failed dependency calls (DB, Redis, HTTP, external services) |
| `query_traces` | Fetch detailed trace logs for a specific operation_Id |
| `cross_signal_analysis` | Perform automated correlation across multiple signal types |
| `custom_kql_query` | Execute custom KQL queries for advanced analysis |

## Sample Output

```
**Root Cause:** Database connection pool exhaustion caused by a memory leak in 
the PaymentService's connection handling code introduced in version 2.3.1.

**Timeline:**
- 14:15:00 - PaymentService v2.3.1 deployed to production
- 14:30:00 - Database connection pool reached 90% utilization
- 14:32:00 - First connection timeout exceptions observed
- 14:35:00 - Error rate crossed 10% threshold, alert triggered
- 14:40:00 - All available connections exhausted, service degraded

**Evidence:**
1. Exception logs show "TimeoutException: Could not obtain connection from pool" 
   starting at 14:32:00 UTC (152 occurrences)
2. Dependency tracking shows SQL query latency increased from 45ms to 3500ms
3. Performance counters indicate connection pool size remained at maximum (100) 
   with 0 available connections
4. Traces reveal connections not being properly disposed in error handling paths

**Correlation Analysis:**
The deployment of v2.3.1 introduced a code change that fails to dispose database 
connections when payment validation fails. Over 30 minutes, leaked connections 
accumulated until the pool was exhausted. This caused all subsequent database 
operations to timeout, resulting in HTTP 500 errors for checkout operations.

**Recommendations:**
1. **Immediate**: Rollback to PaymentService v2.3.0 to restore service
2. **Short-term**: Fix connection disposal in error paths, add connection leak 
   detection to pre-production testing
3. **Long-term**: Implement connection pool monitoring alerts, add circuit breakers 
   for database operations, enhance code review process for resource management
```

## Configuration

### MCP Server Configuration

The MCP server is configured via `mcp_config.json`:

```json
{
  "mcpServers": {
    "application-insights": {
      "command": "python",
      "args": ["-m", "src.mcp_server.app_insights_server"],
      "env": {
        "AZURE_WORKSPACE_ID": "${AZURE_WORKSPACE_ID}",
        "AZURE_TENANT_ID": "${AZURE_TENANT_ID}",
        "AZURE_CLIENT_ID": "${AZURE_CLIENT_ID}",
        "AZURE_CLIENT_SECRET": "${AZURE_CLIENT_SECRET}"
      }
    }
  }
}
```

### Agent Configuration

Configure the RCA agent programmatically:

```python
agent = RCAAgent(
    model="claude-3-5-sonnet-20241022",  # LLM model
    max_iterations=10                     # Max investigation iterations
)
```

## Deployment

### Docker Deployment

**Build and run with Docker Compose:**
```bash
docker-compose up -d
```

**Build standalone image:**
```bash
docker build -t appinsight-agent .
docker run -e AZURE_WORKSPACE_ID=... appinsight-agent
```

### Azure Container Apps

```bash
./scripts/deploy.sh
# Select option 2 for Azure Container Apps
```

### Kubernetes

```bash
./scripts/deploy.sh
# Select option 3 for Kubernetes
```

## Development

### Running Tests

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run all tests
pytest

# Run with coverage
pytest --cov=src tests/
```

### Code Style

```bash
# Format code
black src/ tests/ examples/

# Lint code
ruff check src/ tests/ examples/

# Type checking
mypy src/
```

## Project Structure

```
AppinsightAgent/
├── src/
│   ├── mcp_server/          # MCP server implementation
│   │   └── app_insights_server.py
│   ├── agent/               # RCA agent
│   │   ├── rca_agent.py
│   │   ├── alert_handler.py
│   │   └── prompts.py
│   └── utils/               # Utilities
│       ├── azure_client.py
│       └── logging_config.py
├── tests/                   # Test suite
├── examples/                # Usage examples
├── docs/                    # Documentation
├── scripts/                 # Deployment scripts
├── requirements.txt         # Dependencies
├── pyproject.toml          # Project configuration
└── docker-compose.yml      # Docker setup
```

## Documentation

- [Architecture Guide](docs/architecture.md) - Detailed architecture explanation
- [Setup Guide](docs/setup.md) - Step-by-step setup instructions
- [Usage Guide](docs/usage.md) - Comprehensive usage examples
- [Extending Guide](docs/extending.md) - How to add custom tools

## Contributing

Contributions are welcome! Please follow these guidelines:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Troubleshooting

### Common Issues

**"Missing required Azure credentials"**
- Ensure all Azure environment variables are set in `.env`
- Verify service principal has Log Analytics Reader role

**"ANTHROPIC_API_KEY must be set"**
- Add your Anthropic API key to `.env`
- Or set `OPENAI_API_KEY` if using GPT-4

**"Error executing tool"**
- Check Azure workspace ID is correct
- Verify service principal credentials
- Ensure Application Insights data exists for the queried time range

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## References

- [Model Context Protocol](https://modelcontextprotocol.io)
- [Azure Monitor Query API](https://learn.microsoft.com/en-us/python/api/azure-monitor-query)
- [Anthropic Claude API](https://docs.anthropic.com)
- [Application Insights KQL](https://learn.microsoft.com/en-us/azure/azure-monitor/logs/get-started-queries)

## Acknowledgments

- Built with [MCP](https://modelcontextprotocol.io) by Anthropic
- Powered by [Claude 3.5 Sonnet](https://www.anthropic.com/claude)
- Integrates with [Azure Application Insights](https://azure.microsoft.com/en-us/products/monitor)

---

**Made with ❤️ for SREs and DevOps engineers**