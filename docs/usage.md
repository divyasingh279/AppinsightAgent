# Usage Guide

This guide provides comprehensive examples of using the AppInsight RCA Agent for various scenarios.

## Table of Contents

1. [Basic Usage](#basic-usage)
2. [Advanced Scenarios](#advanced-scenarios)
3. [Alert Integration](#alert-integration)
4. [Custom Queries](#custom-queries)
5. [Best Practices](#best-practices)

## Basic Usage

### Simple Incident Analysis

```python
import asyncio
from src.agent.rca_agent import RCAAgent

async def analyze_simple_incident():
    incident = """
    Service: PaymentService
    Issue: HTTP 500 errors
    Started: 2026-02-10 14:30 UTC
    Impact: Users cannot complete checkout
    Error Rate: 15% (up from 0.1%)
    """
    
    agent = RCAAgent()
    try:
        analysis = await agent.analyze_incident(incident)
        print(analysis)
    finally:
        await agent.close()

asyncio.run(analyze_simple_incident())
```

### Running from Command Line

```bash
# Basic analysis
python examples/basic_analysis.py

# Alert integration
python examples/alert_integration.py

# Direct tool usage
python examples/custom_tools.py
```

## Advanced Scenarios

### Scenario 1: Database Performance Degradation

```python
import asyncio
from src.agent.rca_agent import RCAAgent

async def analyze_database_issue():
    incident = """
    Database queries experiencing high latency starting at 08:00 UTC.
    
    Symptoms:
    - SQL query duration increased from 50ms to 2000ms
    - Connection pool utilization at 95%
    - Timeout exceptions in UserService and OrderService
    
    Impact:
    - Page load times increased 10x
    - 30% of requests timing out
    
    Recent Changes:
    - Database maintenance performed at 07:45 UTC
    - No application deployments in last 24h
    """
    
    agent = RCAAgent(max_iterations=15)  # Allow more iterations for complex case
    
    try:
        analysis = await agent.analyze_incident(incident)
        
        # Save to file
        with open('rca_database_issue.txt', 'w') as f:
            f.write(analysis)
        
        print("Analysis saved to rca_database_issue.txt")
        print("\n" + "="*80)
        print(analysis)
        
    finally:
        await agent.close()

asyncio.run(analyze_database_issue())
```

### Scenario 2: Cascading Failures

```python
async def analyze_cascading_failure():
    incident = """
    Multiple services experiencing failures starting at 10:15 UTC.
    
    Affected Services:
    1. AuthService - 10:15 UTC - 500 errors (40% failure rate)
    2. UserService - 10:17 UTC - Timeout exceptions
    3. OrderService - 10:18 UTC - Cannot authenticate requests
    4. PaymentService - 10:20 UTC - Authorization failures
    
    Timeline:
    - 10:15: First errors in AuthService
    - 10:17: UserService starts timing out
    - 10:18: OrderService authentication failures spike
    - 10:20: PaymentService completely down
    
    Pattern: Each service failure triggers failures in dependent services
    """
    
    agent = RCAAgent()
    
    try:
        analysis = await agent.analyze_incident(incident)
        
        # Extract root cause
        lines = analysis.split('\n')
        root_cause = [line for line in lines if line.startswith('**Root Cause:**')]
        
        if root_cause:
            print(f"\nIdentified Root Cause:\n{root_cause[0]}\n")
        
        print(analysis)
        
    finally:
        await agent.close()

asyncio.run(analyze_cascading_failure())
```

### Scenario 3: Memory Leak Investigation

```python
async def analyze_memory_leak():
    incident = """
    Application experiencing gradual performance degradation over 6 hours.
    
    Service: ImageProcessingService
    Started: Gradual since 04:00 UTC, critical at 10:00 UTC
    
    Symptoms:
    - Memory usage climbing steadily (4GB → 14GB)
    - GC pauses increasing (10ms → 500ms)
    - Request latency growing over time
    - OutOfMemory exceptions starting at 09:45 UTC
    
    Deployment History:
    - v2.4.0 deployed at 03:30 UTC (new image processing library)
    - No other changes in 48 hours
    
    Request Pattern:
    - Steady 100 req/min load
    - Image sizes: 1-5MB
    """
    
    agent = RCAAgent()
    
    try:
        # First, get high-level analysis
        analysis = await agent.analyze_incident(incident)
        
        print(analysis)
        
        # Then, get specific exception details
        await agent.connect_to_mcp_server()
        
        exceptions = await agent.execute_tool(
            "query_exceptions",
            {
                "service_name": "ImageProcessingService",
                "exception_type": "OutOfMemoryException",
                "time_range_hours": 12,
                "limit": 50
            }
        )
        
        print("\n" + "="*80)
        print("Detailed Exception Analysis:")
        print("="*80)
        print(f"Total OutOfMemory exceptions: {exceptions.get('row_count', 0)}")
        
    finally:
        await agent.close()

asyncio.run(analyze_memory_leak())
```

## Alert Integration

### Processing Azure Monitor Alerts

```python
from src.agent.alert_handler import AlertHandler
import json

async def process_alert():
    # Sample Azure Monitor alert payload
    alert_json = """
    {
      "data": {
        "essentials": {
          "alertRule": "PaymentService-HighErrorRate",
          "severity": "Sev1",
          "description": "Payment service error rate exceeded threshold",
          "firedDateTime": "2026-02-10T14:30:00Z",
          "monitorCondition": "Fired",
          "alertTargetIDs": ["/subscriptions/.../PaymentService"]
        },
        "alertContext": {
          "condition": {
            "allOf": [{
              "metricName": "requests/failed",
              "metricValue": 25.5,
              "threshold": 10.0,
              "operator": "GreaterThan",
              "timeAggregation": "Average"
            }]
          },
          "dimensions": {
            "cloud_RoleName": "PaymentService",
            "cloud_RoleInstance": "payment-prod-01"
          }
        }
      }
    }
    """
    
    alert_data = json.loads(alert_json)
    
    handler = AlertHandler()
    analysis = await handler.handle_alert(alert_data)
    
    print(f"Alert processed: {alert_data['data']['essentials']['alertRule']}")
    print(f"\n{analysis}")

asyncio.run(process_alert())
```

### Webhook Handler for Azure Monitor

```python
from flask import Flask, request, jsonify
from src.agent.alert_handler import azure_monitor_webhook_handler
import asyncio

app = Flask(__name__)

@app.route('/webhook/azure-monitor', methods=['POST'])
def handle_webhook():
    """Receive Azure Monitor alerts via webhook."""
    
    try:
        alert_data = request.get_json()
        
        # Process in background (in production, use task queue)
        result = asyncio.run(azure_monitor_webhook_handler(request.data.decode()))
        
        return jsonify(result), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000)
```

## Custom Queries

### Direct MCP Tool Usage

```python
from src.agent.rca_agent import RCAAgent

async def custom_investigation():
    agent = RCAAgent()
    
    try:
        await agent.connect_to_mcp_server()
        
        # 1. Find all exceptions in the last hour
        exceptions = await agent.execute_tool(
            "query_exceptions",
            {
                "time_range_hours": 1,
                "limit": 100
            }
        )
        
        print(f"Recent exceptions: {exceptions['row_count']}")
        
        # 2. Check for failed dependencies
        dependencies = await agent.execute_tool(
            "query_dependencies",
            {
                "time_range_hours": 1,
                "dependency_type": "SQL",
                "limit": 50
            }
        )
        
        print(f"Failed SQL dependencies: {dependencies['row_count']}")
        
        # 3. Run custom KQL query
        custom_result = await agent.execute_tool(
            "custom_kql_query",
            {
                "query": """
                    requests
                    | where timestamp > ago(1h)
                    | where success == false
                    | summarize count() by bin(timestamp, 5m), resultCode
                    | order by timestamp desc
                """,
                "time_range_hours": 1
            }
        )
        
        print(f"Custom query results: {custom_result['row_count']}")
        
        # 4. Correlate multiple signals
        correlation = await agent.execute_tool(
            "cross_signal_analysis",
            {
                "service_name": "PaymentService",
                "time_range_hours": 2
            }
        )
        
        print(f"Correlation data points: {correlation['row_count']}")
        
    finally:
        await agent.close()

asyncio.run(custom_investigation())
```

### Building Custom KQL Queries

```python
async def run_custom_kql():
    agent = RCAAgent()
    
    try:
        await agent.connect_to_mcp_server()
        
        # Find slowest operations
        slow_ops = await agent.execute_tool(
            "custom_kql_query",
            {
                "query": """
                    requests
                    | where timestamp > ago(24h)
                    | where duration > 5000
                    | summarize 
                        avg_duration = avg(duration),
                        p95_duration = percentile(duration, 95),
                        count = count()
                      by operation_Name, cloud_RoleName
                    | order by avg_duration desc
                    | limit 20
                """,
                "time_range_hours": 24
            }
        )
        
        # Find error hotspots
        error_hotspots = await agent.execute_tool(
            "custom_kql_query",
            {
                "query": """
                    exceptions
                    | where timestamp > ago(24h)
                    | summarize 
                        count = count(),
                        unique_users = dcount(user_Id)
                      by type, operation_Name
                    | where count > 10
                    | order by count desc
                """,
                "time_range_hours": 24
            }
        )
        
        # Dependency failure analysis
        dep_analysis = await agent.execute_tool(
            "custom_kql_query",
            {
                "query": """
                    dependencies
                    | where timestamp > ago(24h)
                    | where success == false
                    | summarize 
                        total_failures = count(),
                        unique_targets = dcount(target),
                        failure_rate = count() * 100.0 / count()
                      by type, name
                    | order by total_failures desc
                """,
                "time_range_hours": 24
            }
        )
        
        print("Slow operations:", slow_ops['row_count'])
        print("Error hotspots:", error_hotspots['row_count'])
        print("Dependency failures:", dep_analysis['row_count'])
        
    finally:
        await agent.close()

asyncio.run(run_custom_kql())
```

## Best Practices

### 1. Crafting Effective Incident Descriptions

**Good Example:**
```
Service: PaymentService
Issue: HTTP 500 errors during checkout
Started: 2026-02-10 14:30:00 UTC
Duration: Ongoing (30 minutes)
Impact: 15% of checkout requests failing
Error Rate: Increased from 0.1% to 15%
Recent Changes: Deployed v2.3.1 at 14:15 UTC
User Reports: "Payment failed" errors
```

**Poor Example:**
```
Something is broken in payments
```

### 2. Optimizing Investigation Time

```python
# Use appropriate max_iterations
agent = RCAAgent(
    max_iterations=5   # For simple issues
)

agent = RCAAgent(
    max_iterations=15  # For complex, multi-service issues
)
```

### 3. Handling Large Result Sets

```python
# Query in batches for large time ranges
from datetime import datetime, timedelta

async def batch_query():
    agent = RCAAgent()
    await agent.connect_to_mcp_server()
    
    # Query 1 hour at a time over 24 hours
    for hour in range(24):
        result = await agent.execute_tool(
            "query_exceptions",
            {
                "service_name": "PaymentService",
                "time_range_hours": 1,
                "limit": 100
            }
        )
        print(f"Hour {hour}: {result['row_count']} exceptions")
    
    await agent.close()
```

### 4. Saving and Sharing Results

```python
from datetime import datetime
import json

async def save_analysis():
    incident = "Service experiencing errors..."
    agent = RCAAgent()
    
    try:
        analysis = await agent.analyze_incident(incident)
        
        # Save with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"rca_analysis_{timestamp}.txt"
        
        with open(filename, 'w') as f:
            f.write(f"Incident Description:\n{incident}\n\n")
            f.write("="*80 + "\n")
            f.write("Analysis:\n")
            f.write(analysis)
        
        print(f"Saved to {filename}")
        
        # Also save as JSON for programmatic access
        json_filename = f"rca_analysis_{timestamp}.json"
        with open(json_filename, 'w') as f:
            json.dump({
                "timestamp": timestamp,
                "incident": incident,
                "analysis": analysis
            }, f, indent=2)
        
    finally:
        await agent.close()
```

### 5. Error Handling

```python
async def robust_analysis():
    agent = RCAAgent()
    
    try:
        analysis = await agent.analyze_incident("...")
        print(analysis)
        
    except ValueError as e:
        print(f"Configuration error: {e}")
        
    except Exception as e:
        print(f"Analysis failed: {e}")
        
        # Fallback: direct tool usage
        try:
            await agent.connect_to_mcp_server()
            exceptions = await agent.execute_tool(
                "query_exceptions",
                {"time_range_hours": 24, "limit": 10}
            )
            print(f"Manual check: {exceptions}")
        except Exception as e2:
            print(f"Fallback also failed: {e2}")
            
    finally:
        await agent.close()
```

## Performance Tips

### 1. Reduce Iteration Count for Simple Issues

```python
# Quick analysis
agent = RCAAgent(max_iterations=3)
```

### 2. Use Specific Time Ranges

```python
# Instead of
{"time_range_hours": 168}  # 7 days - slow

# Use
{"time_range_hours": 2}    # Recent data - fast
```

### 3. Filter Early

```python
# Good: Filter in the query
{
    "service_name": "PaymentService",
    "exception_type": "TimeoutException",
    "time_range_hours": 24
}

# Bad: Get all data then filter manually
{
    "time_range_hours": 24
}
```

## Troubleshooting Common Issues

### Issue: Analysis Takes Too Long

```python
# Solution 1: Reduce max_iterations
agent = RCAAgent(max_iterations=5)

# Solution 2: Narrow time range
# In incident description, specify exact time window
incident = "Issue started at 14:30 UTC (2 hours ago)..."
```

### Issue: Insufficient Data

```python
# Check if data exists
async def verify_data():
    agent = RCAAgent()
    await agent.connect_to_mcp_server()
    
    result = await agent.execute_tool(
        "custom_kql_query",
        {
            "query": "requests | count",
            "time_range_hours": 24
        }
    )
    
    if result['row_count'] == 0:
        print("No data found - check workspace ID and time range")
    else:
        print(f"Data available: {result['results'][0]} requests")
```

### Issue: Rate Limiting

```python
import asyncio

# Add delays between iterations
class RateLimitedAgent(RCAAgent):
    async def execute_tool(self, tool_name, arguments):
        result = await super().execute_tool(tool_name, arguments)
        await asyncio.sleep(1)  # 1 second delay between calls
        return result
```

## Next Steps

- **Extend the Agent**: See [Extending Guide](extending.md)
- **Deploy to Production**: Review [Architecture](architecture.md)
- **Integrate with Monitoring**: Set up alert automation
