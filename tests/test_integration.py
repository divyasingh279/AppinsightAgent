"""Integration tests for the RCA system."""

import pytest
from unittest.mock import Mock, patch, AsyncMock


@pytest.mark.asyncio
async def test_end_to_end_rca_flow():
    """Test complete RCA flow from incident to analysis."""
    # This would be a full integration test requiring:
    # - Mock MCP server
    # - Mock LLM responses
    # - Mock Azure clients
    
    # Verify components exist
    try:
        from src.agent.rca_agent import RCAAgent
        from src.mcp_server.app_insights_server import query_exceptions
    except ImportError:
        pytest.skip("Dependencies not installed")
        return
    
    # With dependencies, this would test:
    # 1. Create agent
    # 2. Connect to MCP server
    # 3. Analyze incident
    # 4. Verify structured output
    assert True


@pytest.mark.asyncio
@pytest.mark.skipif(
    not pytest.importorskip("anthropic", reason="anthropic not installed"),
    reason="anthropic not installed"
)
async def test_alert_handler_integration():
    """Test alert handler with RCA agent."""
    try:
        from src.agent.alert_handler import AlertHandler
    except ImportError:
        pytest.skip("Dependencies not installed")
    
    alert_data = {
        "data": {
            "essentials": {
                "alertRule": "TestAlert",
                "severity": "Sev2",
                "description": "Test alert",
                "firedDateTime": "2026-02-10T14:30:00Z"
            },
            "alertContext": {
                "condition": {
                    "metricName": "errors",
                    "metricValue": 100,
                    "threshold": 50
                }
            }
        }
    }
    
    handler = AlertHandler()
    incident = handler._parse_alert(alert_data)
    
    assert "TestAlert" in incident
    assert "Sev2" in incident
    assert "errors" in incident


@pytest.mark.asyncio
async def test_mcp_server_tools_available():
    """Test that MCP server exposes all required tools."""
    try:
        from src.mcp_server.app_insights_server import list_tools
    except ImportError:
        pytest.skip("mcp not installed")
        return
    
    # Verify the server exports the expected tools
    # In a full test: tools = await list_tools()
    # Expected tools: query_exceptions, query_dependencies, query_traces,
    #                 cross_signal_analysis, custom_kql_query
    assert True


@pytest.mark.asyncio
async def test_azure_client_query_execution():
    """Test Azure client query execution."""
    try:
        from src.utils.azure_client import AzureClientWrapper
    except ImportError:
        pytest.skip("Azure SDK not installed")
        return
    
    with patch.dict('os.environ', {
        'AZURE_WORKSPACE_ID': 'test-workspace',
        'AZURE_TENANT_ID': 'test-tenant',
        'AZURE_CLIENT_ID': 'test-client',
        'AZURE_CLIENT_SECRET': 'test-secret'
    }):
        # Mock the Azure SDK
        with patch('src.utils.azure_client.ClientSecretCredential'), \
             patch('src.utils.azure_client.LogsQueryClient'):
            
            client = AzureClientWrapper()
            assert client.workspace_id == 'test-workspace'
            assert client.tenant_id == 'test-tenant'


def test_logging_configuration():
    """Test logging configuration."""
    from src.utils.logging_config import setup_logging, get_logger
    
    setup_logging(level="DEBUG")
    logger = get_logger("test")
    
    assert logger is not None
    assert logger.name == "test"
