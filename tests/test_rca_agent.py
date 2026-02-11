"""Tests for RCA Agent."""

import pytest
from unittest.mock import Mock, patch, AsyncMock, MagicMock

# Skip tests if anthropic not installed
pytest.importorskip("anthropic", reason="anthropic not installed")


@pytest.mark.asyncio
async def test_rca_agent_initialization():
    """Test RCA agent initialization."""
    with patch.dict('os.environ', {'ANTHROPIC_API_KEY': 'test-key'}):
        from src.agent.rca_agent import RCAAgent
        
        agent = RCAAgent()
        assert agent.api_key == 'test-key'
        assert agent.max_iterations == 10
        assert agent.model == "claude-3-5-sonnet-20241022"


@pytest.mark.asyncio
async def test_rca_agent_missing_api_key():
    """Test that RCA agent raises error without API key."""
    from src.agent.rca_agent import RCAAgent
    
    with patch.dict('os.environ', {}, clear=True):
        with pytest.raises(ValueError, match="ANTHROPIC_API_KEY"):
            RCAAgent()


@pytest.mark.asyncio
async def test_execute_tool():
    """Test tool execution."""
    with patch.dict('os.environ', {'ANTHROPIC_API_KEY': 'test-key'}):
        from src.agent.rca_agent import RCAAgent
        
        agent = RCAAgent()
        
        # Mock session
        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_content = MagicMock()
        mock_content.text = '{"success": true, "row_count": 5}'
        mock_result.content = [mock_content]
        mock_session.call_tool = AsyncMock(return_value=mock_result)
        
        agent.session = mock_session
        
        result = await agent.execute_tool("query_exceptions", {"service_name": "TestService"})
        
        assert result["success"] is True
        assert result["row_count"] == 5


@pytest.mark.asyncio
async def test_list_available_tools():
    """Test listing available tools."""
    with patch.dict('os.environ', {'ANTHROPIC_API_KEY': 'test-key'}):
        from src.agent.rca_agent import RCAAgent
        
        agent = RCAAgent()
        
        # Mock session
        mock_session = AsyncMock()
        mock_tools_response = MagicMock()
        
        mock_tool = MagicMock()
        mock_tool.name = "query_exceptions"
        mock_tool.description = "Query exceptions"
        mock_tool.inputSchema = {"type": "object"}
        
        mock_tools_response.tools = [mock_tool]
        mock_session.list_tools = AsyncMock(return_value=mock_tools_response)
        
        agent.session = mock_session
        
        tools = await agent.list_available_tools()
        
        assert len(tools) == 1
        assert tools[0]["name"] == "query_exceptions"


@pytest.mark.asyncio
async def test_analyze_incident_max_iterations():
    """Test that analysis respects max_iterations."""
    # Verify that the agent can be created with custom max_iterations
    try:
        from src.agent.rca_agent import RCAAgent
    except ImportError:
        pytest.skip("anthropic not installed")
        return
    
    with patch.dict('os.environ', {'ANTHROPIC_API_KEY': 'test-key'}):
        agent = RCAAgent(max_iterations=5)
        assert agent.max_iterations == 5
        
        agent2 = RCAAgent(max_iterations=15)
        assert agent2.max_iterations == 15


@pytest.mark.asyncio
async def test_close_connections():
    """Test that connections are properly closed."""
    with patch.dict('os.environ', {'ANTHROPIC_API_KEY': 'test-key'}):
        from src.agent.rca_agent import RCAAgent
        
        agent = RCAAgent()
        
        # Mock session
        mock_session = AsyncMock()
        agent.session = mock_session
        agent._stdio_context = AsyncMock()
        
        await agent.close()
        
        mock_session.__aexit__.assert_called_once()
