# Architecture Documentation

## System Architecture

### Overview

The AppInsight RCA Agent uses a layered architecture that separates concerns between data access, reasoning, and presentation. This design follows the Model Context Protocol (MCP) specification to enable AI agents to interact with external data sources in a standardized way.

### Architecture Layers

```
┌─────────────────────────────────────────────────────────────┐
│                     User Interface Layer                     │
│  - CLI Examples                                              │
│  - Alert Webhooks                                            │
│  - API Endpoints (future)                                    │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│                    RCA Agent Layer                           │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  Plan-Act-Reason Loop (rca_agent.py)                │   │
│  │  - Planning: Determine what data is needed          │   │
│  │  - Acting: Execute MCP tool calls                   │   │
│  │  - Reasoning: Analyze results with LLM              │   │
│  └─────────────────────────────────────────────────────┘   │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  Alert Handler (alert_handler.py)                   │   │
│  │  - Parse Azure Monitor alerts                       │   │
│  │  - Trigger RCA automatically                        │   │
│  │  - Post results to channels                         │   │
│  └─────────────────────────────────────────────────────┘   │
└────────────────────────┬────────────────────────────────────┘
                         │ MCP Protocol
┌────────────────────────▼────────────────────────────────────┐
│                   MCP Server Layer                           │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  Tool Implementations (app_insights_server.py)      │   │
│  │  - query_exceptions                                 │   │
│  │  - query_dependencies                               │   │
│  │  - query_traces                                     │   │
│  │  - cross_signal_analysis                            │   │
│  │  - custom_kql_query                                 │   │
│  └─────────────────────────────────────────────────────┘   │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│                   Azure Client Layer                         │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  Azure Client Wrapper (azure_client.py)             │   │
│  │  - Authentication management                        │   │
│  │  - Query execution with retries                     │   │
│  │  - Error handling                                   │   │
│  └─────────────────────────────────────────────────────┘   │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│                    Data Source Layer                         │
│  - Azure Application Insights                                │
│  - Log Analytics Workspace                                   │
│  - KQL Query Engine                                          │
└─────────────────────────────────────────────────────────────┘
```

## Component Details

### 1. RCA Agent (src/agent/rca_agent.py)

**Purpose**: Orchestrates the root cause analysis process using AI reasoning

**Key Components**:
- **MCP Client**: Connects to MCP server via stdio
- **LLM Integration**: Uses Claude 3.5 Sonnet for reasoning
- **Plan-Act-Reason Loop**: Iterative investigation process
- **Conversation History**: Maintains context across iterations

**Process Flow**:
```
1. Initialize with incident description
2. PLAN: LLM determines what data to query
3. ACT: Execute MCP tool calls
4. REASON: LLM analyzes results
5. Repeat until root cause identified (max 10 iterations)
6. Generate final analysis with timeline and recommendations
```

### 2. MCP Server (src/mcp_server/app_insights_server.py)

**Purpose**: Exposes Application Insights data as AI-usable tools

**Tool Implementations**:

#### query_exceptions
- Queries exception logs from Application Insights
- Filters by service, time range, exception type
- Returns aggregated exception counts with details

#### query_dependencies
- Queries failed dependency calls
- Identifies database, HTTP, Redis failures
- Returns dependency failure patterns

#### query_traces
- Fetches detailed execution traces
- Reconstructs operation flow
- Returns chronological trace events

#### cross_signal_analysis
- Correlates exceptions, dependencies, and requests
- Performs temporal alignment of signals
- Returns unified view of system state over time

#### custom_kql_query
- Executes arbitrary KQL queries
- Provides flexibility for advanced scenarios
- Returns raw query results

### 3. Azure Client Wrapper (src/utils/azure_client.py)

**Purpose**: Handles Azure authentication and query execution

**Features**:
- Service principal authentication
- Automatic retry with exponential backoff
- Structured error handling
- Query result normalization

**Authentication Flow**:
```python
ClientSecretCredential
  ├─> tenant_id: Azure AD tenant
  ├─> client_id: Service principal ID
  └─> client_secret: Service principal secret
      │
      ▼
LogsQueryClient
  ├─> workspace_id: Log Analytics workspace
  └─> Executes KQL queries
```

### 4. Alert Handler (src/agent/alert_handler.py)

**Purpose**: Integrates with Azure Monitor alerts for automatic RCA

**Process**:
```
Azure Monitor Alert
  │
  ▼
Webhook/Event Grid
  │
  ▼
Alert Handler
  ├─> Parse alert data
  ├─> Extract incident details
  └─> Trigger RCA Agent
      │
      ▼
  RCA Analysis
      │
      ▼
  Post Results
      ├─> Teams/Slack
      ├─> Azure DevOps
      └─> File/Database
```

## Data Flow

### Incident Analysis Flow

```
User Input (Incident Description)
  │
  ▼
RCA Agent initializes
  │
  ├─> Load system prompt
  ├─> Connect to MCP server
  └─> Start conversation with LLM
      │
      ▼
Iteration Loop (max 10)
  │
  ├─> LLM plans investigation
  │   │
  │   ▼
  │   Generates tool calls
  │   │
  │   ▼
  ├─> Execute MCP tools
  │   │
  │   ├─> Tool: query_exceptions
  │   │     │
  │   │     ▼
  │   │   Azure Client
  │   │     │
  │   │     ▼
  │   │   KQL Query
  │   │     │
  │   │     ▼
  │   │   Application Insights
  │   │     │
  │   │     ▼
  │   │   Results (JSON)
  │   │
  │   ├─> Tool: query_dependencies
  │   ├─> Tool: cross_signal_analysis
  │   └─> [... more tools as needed]
  │       │
  │       ▼
  │   Aggregate tool results
  │   │
  │   ▼
  ├─> LLM analyzes results
  │   │
  │   ├─> Identifies patterns
  │   ├─> Forms hypotheses
  │   ├─> Determines if more data needed
  │   └─> Continues or concludes
  │       │
  │       ▼
  └─> If concluded: Generate final analysis
          │
          ▼
Final Analysis Output
  ├─> Root Cause
  ├─> Timeline
  ├─> Evidence
  ├─> Correlation Analysis
  └─> Recommendations
```

## MCP Protocol

### Communication Pattern

The agent and server communicate using JSON-RPC 2.0 over stdio:

```
Agent (Client)                    Server
    │                                │
    ├─── initialize ───────────────>│
    │<────── capabilities ───────────┤
    │                                │
    ├─── list_tools ────────────────>│
    │<────── tools list ─────────────┤
    │                                │
    ├─── call_tool ─────────────────>│
    │     (name, arguments)           │
    │                                │
    │<────── tool_result ────────────┤
    │     (content)                   │
    │                                │
```

### Tool Call Schema

```json
{
  "name": "query_exceptions",
  "arguments": {
    "service_name": "PaymentService",
    "time_range_hours": 24,
    "exception_type": "System.NullReferenceException",
    "limit": 100
  }
}
```

### Tool Response Schema

```json
{
  "success": true,
  "tool": "query_exceptions",
  "row_count": 42,
  "query": "exceptions | where ...",
  "results": [
    {
      "type": "System.NullReferenceException",
      "outerMessage": "Object reference not set",
      "operation_Name": "ProcessPayment",
      "timestamp": "2026-02-10T14:30:00Z",
      "count_": 15
    }
  ]
}
```

## Reasoning System

### System Prompt Design

The system prompt guides the LLM to:

1. **Understand the Task**: Identify what constitutes root cause vs. symptom
2. **Plan Systematically**: Determine which signals to investigate
3. **Execute Precisely**: Use tools with appropriate parameters
4. **Reason Causally**: Connect events in cause-effect chains
5. **Conclude Clearly**: Provide actionable insights

### Prompt Engineering Techniques

- **Few-shot examples**: Implicit in system prompt structure
- **Chain-of-thought**: Encouraged through Plan-Act-Reason loop
- **Tool descriptions**: Clear, specific tool purposes
- **Output formatting**: Structured analysis template

## Scalability Considerations

### Performance

- **Async Operations**: All I/O operations are async
- **Connection Pooling**: Azure clients are reused
- **Query Optimization**: KQL queries use efficient patterns
- **Pagination**: Large result sets can be paginated

### Reliability

- **Retry Logic**: Automatic retries with exponential backoff
- **Error Handling**: Graceful degradation on failures
- **Timeout Management**: Configurable timeouts for operations
- **Circuit Breakers**: (Future) Prevent cascade failures

### Security

- **Credential Management**: Environment-based secrets
- **Principle of Least Privilege**: Service principal with read-only access
- **API Key Protection**: Never logged or exposed
- **Input Validation**: Sanitized KQL queries

## Extensibility

### Adding New Tools

1. Define tool in MCP server
2. Implement query logic
3. Update tool list
4. Document in README

### Custom LLM Integration

Replace Anthropic client with:
- OpenAI (GPT-4)
- Azure OpenAI
- Local models (Ollama, etc.)

### Alternative Data Sources

Extend MCP server to support:
- Prometheus/Grafana
- Datadog
- New Relic
- Custom metrics stores

## Deployment Architecture

### Containerized Deployment

```
┌─────────────────────────────────────────┐
│         Container / Pod                  │
│  ┌────────────────────────────────────┐ │
│  │  RCA Agent Process                 │ │
│  │  - Runs analysis on demand         │ │
│  │  - Or processes alert queue        │ │
│  └────────────────────────────────────┘ │
│  ┌────────────────────────────────────┐ │
│  │  MCP Server Process (subprocess)   │ │
│  │  - Spawned by agent                │ │
│  │  - Communicates via stdio          │ │
│  └────────────────────────────────────┘ │
│                                          │
│  Environment Variables:                  │
│  - AZURE_* credentials                   │
│  - ANTHROPIC_API_KEY                     │
└─────────────────────────────────────────┘
```

### Event-Driven Architecture (Future)

```
Azure Monitor Alert
    │
    ▼
Event Grid
    │
    ▼
Azure Function / Logic App
    │
    ▼
RCA Agent (Container)
    │
    ▼
Results Published
    ├─> Teams Webhook
    ├─> Azure DevOps API
    └─> Storage (historical data)
```

## Monitoring and Observability

### Logging

- Structured logging with levels
- Request/response logging
- Performance metrics
- Error tracking with stack traces

### Metrics (Future)

- Analysis duration
- Tool call counts
- Success/failure rates
- LLM token usage
- Alert processing time

### Tracing (Future)

- OpenTelemetry integration
- Distributed tracing across components
- Performance profiling

## Best Practices

### For Users

1. Provide clear, specific incident descriptions
2. Include timestamps and affected services
3. Monitor agent iterations and guide if needed
4. Review and validate findings

### For Developers

1. Add comprehensive docstrings
2. Use type hints throughout
3. Write tests for new tools
4. Update documentation
5. Follow security best practices

### For Operations

1. Monitor Azure quota limits
2. Rotate credentials regularly
3. Review generated analyses
4. Tune max_iterations based on complexity
5. Set up alerting on agent failures
