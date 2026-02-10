# Extending Guide

Learn how to extend the AppInsight RCA Agent with custom tools, data sources, and integrations.

## Table of Contents

1. [Adding Custom MCP Tools](#adding-custom-mcp-tools)
2. [Custom Data Sources](#custom-data-sources)
3. [Custom LLM Integration](#custom-llm-integration)
4. [Custom Alert Integrations](#custom-alert-integrations)
5. [Advanced Customization](#advanced-customization)

## Adding Custom MCP Tools

### Step 1: Define the Tool

Add a new tool to the MCP server in `src/mcp_server/app_insights_server.py`:

```python
@app.list_tools()
async def list_tools() -> List[Tool]:
    return [
        # ... existing tools ...
        Tool(
            name="query_performance_counters",
            description=(
                "Query performance counters like CPU, memory, and disk I/O. "
                "Helps identify resource exhaustion issues."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "service_name": {
                        "type": "string",
                        "description": "Name of the service to query"
                    },
                    "counter_name": {
                        "type": "string",
                        "description": "Performance counter name (e.g., 'Processor Time', 'Available Memory')"
                    },
                    "time_range_hours": {
                        "type": "number",
                        "description": "Time range in hours (default: 24)",
                        "default": 24
                    }
                },
                "required": ["service_name", "counter_name"]
            }
        )
    ]
```

### Step 2: Implement the Tool

```python
async def query_performance_counters(args: Dict[str, Any]) -> Dict[str, Any]:
    """Query performance counters from Application Insights."""
    service_name = args["service_name"]
    counter_name = args["counter_name"]
    time_range_hours = args.get("time_range_hours", 24)
    
    # Build KQL query for performance counters
    query = f"""
    performanceCounters
    | where cloud_RoleName == '{service_name}'
    | where name == '{counter_name}'
    | summarize 
        avg_value = avg(value),
        min_value = min(value),
        max_value = max(value),
        p95_value = percentile(value, 95)
      by bin(timestamp, 5m)
    | order by timestamp desc
    """
    
    result = await azure_client.execute_query(
        query,
        timespan=timedelta(hours=time_range_hours)
    )
    
    result["tool"] = "query_performance_counters"
    result["parameters"] = args
    
    return result
```

### Step 3: Register the Tool Handler

```python
@app.call_tool()
async def call_tool(name: str, arguments: Any) -> List[TextContent]:
    """Handle tool calls."""
    try:
        if name == "query_exceptions":
            result = await query_exceptions(arguments)
        # ... other tools ...
        elif name == "query_performance_counters":
            result = await query_performance_counters(arguments)
        else:
            result = {"error": f"Unknown tool: {name}"}
        
        import json
        return [TextContent(type="text", text=json.dumps(result, indent=2))]
        
    except Exception as e:
        # ... error handling ...
```

### Step 4: Test the New Tool

```python
# test_custom_tool.py
import asyncio
from src.agent.rca_agent import RCAAgent

async def test_performance_counter():
    agent = RCAAgent()
    
    try:
        await agent.connect_to_mcp_server()
        
        result = await agent.execute_tool(
            "query_performance_counters",
            {
                "service_name": "PaymentService",
                "counter_name": "Processor Time",
                "time_range_hours": 24
            }
        )
        
        print(f"Performance data points: {result['row_count']}")
        print(result)
        
    finally:
        await agent.close()

asyncio.run(test_performance_counter())
```

## Custom Data Sources

### Adding Prometheus Integration

Create a new MCP tool for Prometheus:

```python
# src/mcp_server/prometheus_tools.py

from typing import Dict, Any
from datetime import datetime, timedelta
import requests

class PrometheusClient:
    """Client for querying Prometheus."""
    
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip('/')
    
    async def query_range(
        self,
        query: str,
        start_time: datetime,
        end_time: datetime,
        step: str = "1m"
    ) -> Dict[str, Any]:
        """Execute a Prometheus range query."""
        
        url = f"{self.base_url}/api/v1/query_range"
        
        params = {
            "query": query,
            "start": start_time.timestamp(),
            "end": end_time.timestamp(),
            "step": step
        }
        
        try:
            response = requests.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            
            if data["status"] == "success":
                return {
                    "success": True,
                    "results": data["data"]["result"],
                    "row_count": len(data["data"]["result"]),
                    "query": query
                }
            else:
                return {
                    "success": False,
                    "error": data.get("error", "Unknown error"),
                    "query": query
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "query": query
            }

# Tool implementation
async def query_prometheus_metrics(args: Dict[str, Any]) -> Dict[str, Any]:
    """Query Prometheus for metrics."""
    
    prometheus_url = os.getenv("PROMETHEUS_URL", "http://localhost:9090")
    client = PrometheusClient(prometheus_url)
    
    metric_query = args["query"]
    time_range_hours = args.get("time_range_hours", 1)
    
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(hours=time_range_hours)
    
    result = await client.query_range(
        query=metric_query,
        start_time=start_time,
        end_time=end_time
    )
    
    result["tool"] = "query_prometheus_metrics"
    result["parameters"] = args
    
    return result
```

### Integrating Multiple Data Sources

Create a unified MCP server:

```python
# src/mcp_server/unified_server.py

from src.mcp_server.app_insights_server import (
    query_exceptions,
    query_dependencies,
    query_traces
)
from src.mcp_server.prometheus_tools import query_prometheus_metrics

app = Server("unified-observability")

@app.list_tools()
async def list_tools() -> List[Tool]:
    return [
        # Application Insights tools
        Tool(name="query_exceptions", ...),
        Tool(name="query_dependencies", ...),
        
        # Prometheus tools
        Tool(name="query_prometheus_metrics", ...),
        
        # Add more data sources...
    ]
```

## Custom LLM Integration

### Using OpenAI Instead of Anthropic

```python
# src/agent/openai_rca_agent.py

from openai import OpenAI
from typing import Any, Dict, List

class OpenAIRCAAgent(RCAAgent):
    """RCA Agent using OpenAI GPT-4."""
    
    def __init__(
        self,
        openai_api_key: Optional[str] = None,
        model: str = "gpt-4-turbo-preview",
        max_iterations: int = 10
    ):
        # Don't call super().__init__ to avoid Anthropic client creation
        self.api_key = openai_api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY must be set")
        
        self.client = OpenAI(api_key=self.api_key)
        self.model = model
        self.max_iterations = max_iterations
        
        self.session: Optional[ClientSession] = None
        self.conversation_history: List[Dict[str, Any]] = []
    
    async def analyze_incident(self, incident_description: str) -> str:
        """Analyze incident using OpenAI."""
        
        if not self.session:
            await self.connect_to_mcp_server()
        
        tools = await self.list_available_tools()
        
        # Convert tools to OpenAI format
        openai_tools = []
        for tool in tools:
            openai_tools.append({
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": tool["description"],
                    "parameters": tool["input_schema"]
                }
            })
        
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Incident: {incident_description}"}
        ]
        
        for iteration in range(self.max_iterations):
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=openai_tools,
                tool_choice="auto"
            )
            
            message = response.choices[0].message
            
            # Handle tool calls
            if message.tool_calls:
                for tool_call in message.tool_calls:
                    result = await self.execute_tool(
                        tool_call.function.name,
                        json.loads(tool_call.function.arguments)
                    )
                    
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": json.dumps(result)
                    })
            else:
                # No more tool calls, return final response
                return message.content
        
        # Max iterations reached
        messages.append({"role": "user", "content": FINAL_ANALYSIS_PROMPT})
        final_response = self.client.chat.completions.create(
            model=self.model,
            messages=messages
        )
        
        return final_response.choices[0].message.content
```

### Using Local LLMs (Ollama)

```python
# src/agent/ollama_rca_agent.py

import requests
import json

class OllamaRCAAgent(RCAAgent):
    """RCA Agent using Ollama for local LLM."""
    
    def __init__(
        self,
        ollama_url: str = "http://localhost:11434",
        model: str = "llama2",
        max_iterations: int = 10
    ):
        self.ollama_url = ollama_url
        self.model = model
        self.max_iterations = max_iterations
        
        self.session: Optional[ClientSession] = None
        self.conversation_history: List[Dict[str, Any]] = []
    
    def _call_llm(self, messages: List[Dict[str, str]]) -> str:
        """Call Ollama API."""
        
        # Combine messages into a single prompt
        prompt = "\n\n".join([
            f"{msg['role'].upper()}: {msg['content']}"
            for msg in messages
        ])
        
        response = requests.post(
            f"{self.ollama_url}/api/generate",
            json={
                "model": self.model,
                "prompt": prompt,
                "stream": False
            }
        )
        
        return response.json()["response"]
    
    # Implement analyze_incident with Ollama-specific logic...
```

## Custom Alert Integrations

### Slack Integration

```python
# src/integrations/slack_notifier.py

import requests
from typing import Dict, Any

class SlackNotifier:
    """Send RCA results to Slack."""
    
    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url
    
    def send_analysis(
        self,
        alert_name: str,
        analysis: str,
        severity: str = "high"
    ) -> bool:
        """Send RCA analysis to Slack."""
        
        # Extract root cause from analysis
        root_cause = ""
        for line in analysis.split('\n'):
            if line.startswith('**Root Cause:**'):
                root_cause = line.replace('**Root Cause:**', '').strip()
                break
        
        # Build Slack message
        message = {
            "blocks": [
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": f"🚨 RCA Complete: {alert_name}"
                    }
                },
                {
                    "type": "section",
                    "fields": [
                        {
                            "type": "mrkdwn",
                            "text": f"*Severity:*\n{severity}"
                        },
                        {
                            "type": "mrkdwn",
                            "text": f"*Root Cause:*\n{root_cause}"
                        }
                    ]
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"```{analysis[:500]}...```"
                    }
                }
            ]
        }
        
        try:
            response = requests.post(self.webhook_url, json=message)
            return response.status_code == 200
        except Exception as e:
            print(f"Error sending to Slack: {e}")
            return False

# Update alert_handler.py
async def _post_results(self, alert_data: Dict[str, Any], analysis: str) -> None:
    """Post results to configured channels."""
    
    slack_webhook = os.getenv("SLACK_WEBHOOK_URL")
    if slack_webhook:
        notifier = SlackNotifier(slack_webhook)
        alert_name = alert_data.get("data", {}).get("essentials", {}).get("alertRule", "Unknown")
        severity = alert_data.get("data", {}).get("essentials", {}).get("severity", "Unknown")
        
        notifier.send_analysis(alert_name, analysis, severity)
```

### Azure DevOps Work Item Creation

```python
# src/integrations/azure_devops.py

from azure.devops.connection import Connection
from msrest.authentication import BasicAuthentication

class AzureDevOpsIntegration:
    """Create work items in Azure DevOps from RCA results."""
    
    def __init__(self, organization_url: str, personal_access_token: str):
        credentials = BasicAuthentication('', personal_access_token)
        self.connection = Connection(base_url=organization_url, creds=credentials)
        self.wit_client = self.connection.clients.get_work_item_tracking_client()
    
    def create_incident_work_item(
        self,
        project: str,
        title: str,
        description: str,
        analysis: str,
        priority: int = 1
    ) -> int:
        """Create incident work item."""
        
        document = [
            {
                "op": "add",
                "path": "/fields/System.Title",
                "value": title
            },
            {
                "op": "add",
                "path": "/fields/System.Description",
                "value": description
            },
            {
                "op": "add",
                "path": "/fields/Microsoft.VSTS.Common.Priority",
                "value": priority
            },
            {
                "op": "add",
                "path": "/fields/System.Tags",
                "value": "RCA; Automated"
            },
            {
                "op": "add",
                "path": "/fields/Custom.RCAAnalysis",
                "value": analysis
            }
        ]
        
        work_item = self.wit_client.create_work_item(
            document=document,
            project=project,
            type="Incident"
        )
        
        return work_item.id
```

## Advanced Customization

### Custom System Prompts

```python
# src/agent/custom_prompts.py

CUSTOM_SYSTEM_PROMPT = """
You are a specialized RCA agent for e-commerce platforms.

Focus areas:
1. Payment processing failures
2. Inventory synchronization issues
3. Order fulfillment problems
4. Customer authentication issues

Key metrics to consider:
- Cart abandonment rate
- Payment gateway response times
- Inventory accuracy
- Order processing SLA

Always correlate issues with:
- Peak shopping hours
- Marketing campaigns
- Flash sales
- Major product launches

[Rest of custom prompt...]
"""

# Use in agent
agent = RCAAgent()
# Override system prompt (requires modification to RCAAgent class)
```

### Custom Output Formatters

```python
# src/utils/formatters.py

class JSONFormatter:
    """Format RCA output as JSON."""
    
    @staticmethod
    def format(analysis: str) -> Dict[str, Any]:
        """Convert text analysis to structured JSON."""
        
        sections = {
            "root_cause": "",
            "timeline": [],
            "evidence": [],
            "recommendations": {
                "immediate": [],
                "short_term": [],
                "long_term": []
            }
        }
        
        current_section = None
        
        for line in analysis.split('\n'):
            if line.startswith('**Root Cause:**'):
                sections["root_cause"] = line.replace('**Root Cause:**', '').strip()
            elif line.startswith('**Timeline:**'):
                current_section = "timeline"
            elif line.startswith('**Evidence:**'):
                current_section = "evidence"
            # ... parse other sections ...
        
        return sections

# Usage
analysis_text = await agent.analyze_incident(incident)
analysis_json = JSONFormatter.format(analysis_text)
```

### Adding Metrics and Monitoring

```python
# src/utils/metrics.py

from prometheus_client import Counter, Histogram
import time

# Define metrics
rca_analyses_total = Counter('rca_analyses_total', 'Total RCA analyses performed')
rca_duration_seconds = Histogram('rca_duration_seconds', 'RCA analysis duration')
rca_tool_calls_total = Counter('rca_tool_calls_total', 'Total tool calls', ['tool_name'])

class MetricsRCAAgent(RCAAgent):
    """RCA Agent with metrics collection."""
    
    async def analyze_incident(self, incident_description: str) -> str:
        """Analyze with metrics."""
        
        rca_analyses_total.inc()
        
        start_time = time.time()
        try:
            result = await super().analyze_incident(incident_description)
            return result
        finally:
            duration = time.time() - start_time
            rca_duration_seconds.observe(duration)
    
    async def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Execute tool with metrics."""
        
        rca_tool_calls_total.labels(tool_name=tool_name).inc()
        return await super().execute_tool(tool_name, arguments)
```

## Testing Custom Extensions

```python
# tests/test_custom_tools.py

import pytest
from src.mcp_server.app_insights_server import query_performance_counters

@pytest.mark.asyncio
async def test_custom_performance_tool():
    """Test custom performance counter tool."""
    
    result = await query_performance_counters({
        "service_name": "TestService",
        "counter_name": "Processor Time",
        "time_range_hours": 1
    })
    
    assert result["tool"] == "query_performance_counters"
    assert "results" in result
```

## Contributing Extensions

When contributing extensions:

1. Follow the existing code structure
2. Add comprehensive tests
3. Update documentation
4. Add usage examples
5. Consider backward compatibility

## Resources

- [MCP Specification](https://modelcontextprotocol.io)
- [Azure Monitor KQL Reference](https://learn.microsoft.com/en-us/azure/data-explorer/kusto/query/)
- [Anthropic Tool Use](https://docs.anthropic.com/claude/docs/tool-use)
- [OpenAI Function Calling](https://platform.openai.com/docs/guides/function-calling)
