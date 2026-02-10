"""MCP Server for Azure Application Insights.

This module implements an MCP server that exposes Application Insights querying
capabilities as tools that can be used by AI agents for root cause analysis.
"""

import asyncio
import os
import sys
from datetime import timedelta
from typing import Any, Dict, List, Optional

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from src.utils.azure_client import AzureClientWrapper
from src.utils.logging_config import setup_logging, get_logger

setup_logging(level=os.getenv("LOG_LEVEL", "INFO"))
logger = get_logger(__name__)

# Initialize Azure client
azure_client = AzureClientWrapper()

# Create MCP server instance
app = Server("application-insights")


@app.list_tools()
async def list_tools() -> List[Tool]:
    """List all available tools."""
    return [
        Tool(
            name="query_exceptions",
            description=(
                "Query Application Insights exceptions by service name, time range, and filters. "
                "Returns exception details including type, message, stack trace, and occurrence count."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "service_name": {
                        "type": "string",
                        "description": "Name of the service to query (optional)"
                    },
                    "time_range_hours": {
                        "type": "number",
                        "description": "Time range in hours to look back (default: 24)",
                        "default": 24
                    },
                    "exception_type": {
                        "type": "string",
                        "description": "Filter by specific exception type (optional)"
                    },
                    "limit": {
                        "type": "number",
                        "description": "Maximum number of results to return (default: 100)",
                        "default": 100
                    }
                },
                "required": []
            }
        ),
        Tool(
            name="query_dependencies",
            description=(
                "Query failed dependency calls including database, Redis, HTTP, and external services. "
                "Helps identify infrastructure or external service issues."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "service_name": {
                        "type": "string",
                        "description": "Name of the service to query (optional)"
                    },
                    "time_range_hours": {
                        "type": "number",
                        "description": "Time range in hours to look back (default: 24)",
                        "default": 24
                    },
                    "dependency_type": {
                        "type": "string",
                        "description": "Filter by dependency type (SQL, HTTP, Redis, etc.) (optional)"
                    },
                    "limit": {
                        "type": "number",
                        "description": "Maximum number of results to return (default: 100)",
                        "default": 100
                    }
                },
                "required": []
            }
        ),
        Tool(
            name="query_traces",
            description=(
                "Fetch detailed trace logs for a specific operation_Id. "
                "Use this to get the complete execution flow for an operation."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "operation_id": {
                        "type": "string",
                        "description": "Operation ID to fetch traces for"
                    },
                    "time_range_hours": {
                        "type": "number",
                        "description": "Time range in hours to look back (default: 24)",
                        "default": 24
                    }
                },
                "required": ["operation_id"]
            }
        ),
        Tool(
            name="cross_signal_analysis",
            description=(
                "Perform automated correlation across exceptions, dependencies, and requests. "
                "Identifies patterns and relationships between different signals to help pinpoint root causes."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "service_name": {
                        "type": "string",
                        "description": "Name of the service to analyze"
                    },
                    "time_range_hours": {
                        "type": "number",
                        "description": "Time range in hours to analyze (default: 24)",
                        "default": 24
                    }
                },
                "required": ["service_name"]
            }
        ),
        Tool(
            name="custom_kql_query",
            description=(
                "Execute custom KQL (Kusto Query Language) queries for advanced analysis. "
                "Use this for complex queries not covered by other tools."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "KQL query to execute"
                    },
                    "time_range_hours": {
                        "type": "number",
                        "description": "Time range in hours for the query (default: 24)",
                        "default": 24
                    }
                },
                "required": ["query"]
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: Any) -> List[TextContent]:
    """Handle tool calls."""
    try:
        logger.info(f"Tool called: {name} with arguments: {arguments}")
        
        if name == "query_exceptions":
            result = await query_exceptions(arguments)
        elif name == "query_dependencies":
            result = await query_dependencies(arguments)
        elif name == "query_traces":
            result = await query_traces(arguments)
        elif name == "cross_signal_analysis":
            result = await cross_signal_analysis(arguments)
        elif name == "custom_kql_query":
            result = await custom_kql_query(arguments)
        else:
            result = {"error": f"Unknown tool: {name}"}
        
        import json
        return [TextContent(type="text", text=json.dumps(result, indent=2))]
        
    except Exception as e:
        logger.error(f"Error executing tool {name}: {str(e)}", exc_info=True)
        import json
        return [TextContent(
            type="text",
            text=json.dumps({"error": str(e), "success": False}, indent=2)
        )]


async def query_exceptions(args: Dict[str, Any]) -> Dict[str, Any]:
    """Query Application Insights exceptions."""
    service_name = args.get("service_name")
    time_range_hours = args.get("time_range_hours", 24)
    exception_type = args.get("exception_type")
    limit = args.get("limit", 100)
    
    # Build KQL query
    query_parts = ["exceptions"]
    
    where_clauses = []
    if service_name:
        where_clauses.append(f"cloud_RoleName == '{service_name}'")
    if exception_type:
        where_clauses.append(f"type == '{exception_type}'")
    
    if where_clauses:
        query_parts.append("| where " + " and ".join(where_clauses))
    
    query_parts.extend([
        "| summarize count() by type, outerMessage, operation_Name, timestamp",
        "| order by count_ desc",
        f"| limit {limit}"
    ])
    
    query = "\n".join(query_parts)
    
    result = await azure_client.execute_query(query, timespan=timedelta(hours=time_range_hours))
    result["tool"] = "query_exceptions"
    result["parameters"] = args
    
    return result


async def query_dependencies(args: Dict[str, Any]) -> Dict[str, Any]:
    """Query failed dependency calls."""
    service_name = args.get("service_name")
    time_range_hours = args.get("time_range_hours", 24)
    dependency_type = args.get("dependency_type")
    limit = args.get("limit", 100)
    
    # Build KQL query
    query_parts = ["dependencies"]
    
    where_clauses = ["success == false"]
    if service_name:
        where_clauses.append(f"cloud_RoleName == '{service_name}'")
    if dependency_type:
        where_clauses.append(f"type == '{dependency_type}'")
    
    query_parts.append("| where " + " and ".join(where_clauses))
    
    query_parts.extend([
        "| summarize count() by type, name, target, resultCode, timestamp",
        "| order by count_ desc",
        f"| limit {limit}"
    ])
    
    query = "\n".join(query_parts)
    
    result = await azure_client.execute_query(query, timespan=timedelta(hours=time_range_hours))
    result["tool"] = "query_dependencies"
    result["parameters"] = args
    
    return result


async def query_traces(args: Dict[str, Any]) -> Dict[str, Any]:
    """Fetch detailed trace logs for a specific operation_Id."""
    operation_id = args["operation_id"]
    time_range_hours = args.get("time_range_hours", 24)
    
    # Build KQL query
    query = f"""
    traces
    | where operation_Id == '{operation_id}'
    | union (
        requests
        | where operation_Id == '{operation_id}'
    )
    | union (
        dependencies
        | where operation_Id == '{operation_id}'
    )
    | union (
        exceptions
        | where operation_Id == '{operation_id}'
    )
    | order by timestamp asc
    | project timestamp, itemType, severityLevel, message, name, operation_Name
    """
    
    result = await azure_client.execute_query(query, timespan=timedelta(hours=time_range_hours))
    result["tool"] = "query_traces"
    result["parameters"] = args
    
    return result


async def cross_signal_analysis(args: Dict[str, Any]) -> Dict[str, Any]:
    """Perform automated correlation across exceptions, dependencies, and requests."""
    service_name = args["service_name"]
    time_range_hours = args.get("time_range_hours", 24)
    
    # Build comprehensive correlation query
    query = f"""
    let timeRange = {time_range_hours}h;
    let exceptions_data = exceptions
        | where cloud_RoleName == '{service_name}'
        | where timestamp > ago(timeRange)
        | summarize exception_count = count() by bin(timestamp, 5m), operation_Name, type;
    let dependencies_data = dependencies
        | where cloud_RoleName == '{service_name}'
        | where timestamp > ago(timeRange)
        | where success == false
        | summarize failed_dependency_count = count() by bin(timestamp, 5m), operation_Name, type;
    let requests_data = requests
        | where cloud_RoleName == '{service_name}'
        | where timestamp > ago(timeRange)
        | summarize 
            total_requests = count(),
            failed_requests = countif(success == false),
            avg_duration = avg(duration)
        by bin(timestamp, 5m), operation_Name;
    requests_data
    | join kind=leftouter (exceptions_data) on timestamp, operation_Name
    | join kind=leftouter (dependencies_data) on timestamp, operation_Name
    | project timestamp, operation_Name, total_requests, failed_requests, 
              exception_count, failed_dependency_count, avg_duration
    | order by timestamp desc
    """
    
    result = await azure_client.execute_query(query, timespan=timedelta(hours=time_range_hours))
    result["tool"] = "cross_signal_analysis"
    result["parameters"] = args
    
    return result


async def custom_kql_query(args: Dict[str, Any]) -> Dict[str, Any]:
    """Execute custom KQL query."""
    query = args["query"]
    time_range_hours = args.get("time_range_hours", 24)
    
    result = await azure_client.execute_query(query, timespan=timedelta(hours=time_range_hours))
    result["tool"] = "custom_kql_query"
    result["parameters"] = args
    
    return result


async def main() -> None:
    """Run the MCP server."""
    logger.info("Starting Application Insights MCP Server")
    
    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )


if __name__ == "__main__":
    asyncio.run(main())
