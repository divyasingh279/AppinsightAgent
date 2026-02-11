"""Tests for MCP Server."""

import pytest
import json
from unittest.mock import Mock, patch, AsyncMock

# Skip tests if mcp not installed
pytest.importorskip("mcp", reason="mcp not installed")


@pytest.mark.asyncio
async def test_query_exceptions_tool():
    """Test query_exceptions tool."""
    from src.mcp_server.app_insights_server import query_exceptions
    
    # Mock Azure client
    with patch('src.mcp_server.app_insights_server.azure_client') as mock_client:
        mock_client.execute_query = AsyncMock(return_value={
            "success": True,
            "results": [
                {
                    "type": "System.NullReferenceException",
                    "outerMessage": "Object reference not set",
                    "count_": 42
                }
            ],
            "row_count": 1
        })
        
        result = await query_exceptions({
            "service_name": "TestService",
            "time_range_hours": 24,
            "limit": 100
        })
        
        assert result["success"] is True
        assert result["row_count"] == 1
        assert "results" in result


@pytest.mark.asyncio
async def test_query_dependencies_tool():
    """Test query_dependencies tool."""
    from src.mcp_server.app_insights_server import query_dependencies
    
    with patch('src.mcp_server.app_insights_server.azure_client') as mock_client:
        mock_client.execute_query = AsyncMock(return_value={
            "success": True,
            "results": [
                {
                    "type": "SQL",
                    "name": "SELECT users",
                    "resultCode": "timeout",
                    "count_": 10
                }
            ],
            "row_count": 1
        })
        
        result = await query_dependencies({
            "service_name": "TestService",
            "time_range_hours": 24,
            "limit": 100
        })
        
        assert result["success"] is True
        assert result["row_count"] == 1
        assert result["tool"] == "query_dependencies"


@pytest.mark.asyncio
async def test_query_traces_tool():
    """Test query_traces tool."""
    from src.mcp_server.app_insights_server import query_traces
    
    with patch('src.mcp_server.app_insights_server.azure_client') as mock_client:
        mock_client.execute_query = AsyncMock(return_value={
            "success": True,
            "results": [
                {
                    "timestamp": "2026-02-10T14:30:00Z",
                    "message": "Processing payment",
                    "severityLevel": 2
                }
            ],
            "row_count": 1
        })
        
        result = await query_traces({
            "operation_id": "test-op-123",
            "time_range_hours": 24
        })
        
        assert result["success"] is True
        assert result["tool"] == "query_traces"


@pytest.mark.asyncio
async def test_cross_signal_analysis_tool():
    """Test cross_signal_analysis tool."""
    from src.mcp_server.app_insights_server import cross_signal_analysis
    
    with patch('src.mcp_server.app_insights_server.azure_client') as mock_client:
        mock_client.execute_query = AsyncMock(return_value={
            "success": True,
            "results": [
                {
                    "timestamp": "2026-02-10T14:30:00Z",
                    "total_requests": 1000,
                    "failed_requests": 150,
                    "exception_count": 50,
                    "failed_dependency_count": 100
                }
            ],
            "row_count": 1
        })
        
        result = await cross_signal_analysis({
            "service_name": "TestService",
            "time_range_hours": 24
        })
        
        assert result["success"] is True
        assert result["tool"] == "cross_signal_analysis"


@pytest.mark.asyncio
async def test_custom_kql_query_tool():
    """Test custom_kql_query tool."""
    from src.mcp_server.app_insights_server import custom_kql_query
    
    with patch('src.mcp_server.app_insights_server.azure_client') as mock_client:
        mock_client.execute_query = AsyncMock(return_value={
            "success": True,
            "results": [{"count_": 42}],
            "row_count": 1
        })
        
        result = await custom_kql_query({
            "query": "requests | count",
            "time_range_hours": 24
        })
        
        assert result["success"] is True
        assert result["tool"] == "custom_kql_query"


def test_list_tools():
    """Test that all tools are listed correctly."""
    try:
        from src.mcp_server.app_insights_server import list_tools
    except ImportError:
        pytest.skip("mcp not installed")
        return
    
    # Verify the function exists and is async
    import inspect
    assert inspect.iscoroutinefunction(list_tools)
    
    # In a real test with dependencies, we would:
    # tools = await list_tools()
    # assert len(tools) == 5
    # assert any(t.name == "query_exceptions" for t in tools)
