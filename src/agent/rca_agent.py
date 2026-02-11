"""Root Cause Analysis Agent using MCP and LLM."""

import asyncio
import json
import os
from typing import Any, Dict, List, Optional

from anthropic import Anthropic
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from src.agent.prompts import SYSTEM_PROMPT, ITERATION_PROMPT, FINAL_ANALYSIS_PROMPT
from src.utils.logging_config import setup_logging, get_logger

setup_logging(level=os.getenv("LOG_LEVEL", "INFO"))
logger = get_logger(__name__)


class RCAAgent:
    """Root Cause Analysis Agent that uses MCP tools and LLM for incident analysis."""
    
    def __init__(
        self,
        anthropic_api_key: Optional[str] = None,
        model: str = "claude-3-5-sonnet-20241022",
        max_iterations: int = 10
    ):
        """
        Initialize the RCA Agent.
        
        Args:
            anthropic_api_key: Anthropic API key (defaults to ANTHROPIC_API_KEY env var)
            model: Claude model to use
            max_iterations: Maximum number of Plan-Act-Reason iterations
        """
        self.api_key = anthropic_api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY must be set")
        
        self.client = Anthropic(api_key=self.api_key)
        self.model = model
        self.max_iterations = max_iterations
        
        self.session: Optional[ClientSession] = None
        self.conversation_history: List[Dict[str, Any]] = []
        
    async def connect_to_mcp_server(self) -> None:
        """Connect to the MCP server."""
        logger.info("Connecting to Application Insights MCP server...")
        
        # Server parameters for the Application Insights MCP server
        server_params = StdioServerParameters(
            command="python",
            args=["-m", "src.mcp_server.app_insights_server"],
            env={
                **os.environ,
                "AZURE_WORKSPACE_ID": os.getenv("AZURE_WORKSPACE_ID", ""),
                "AZURE_TENANT_ID": os.getenv("AZURE_TENANT_ID", ""),
                "AZURE_CLIENT_ID": os.getenv("AZURE_CLIENT_ID", ""),
                "AZURE_CLIENT_SECRET": os.getenv("AZURE_CLIENT_SECRET", ""),
            }
        )
        
        # Create stdio client context
        self._stdio_context = stdio_client(server_params)
        read_stream, write_stream = await self._stdio_context.__aenter__()
        
        # Create and initialize session
        self.session = ClientSession(read_stream, write_stream)
        await self.session.__aenter__()
        
        # Initialize the session
        await self.session.initialize()
        
        logger.info("Successfully connected to MCP server")
        
    async def close(self) -> None:
        """Close connections and clean up resources."""
        if self.session:
            await self.session.__aexit__(None, None, None)
        if hasattr(self, '_stdio_context'):
            await self._stdio_context.__aexit__(None, None, None)
        logger.info("Closed MCP connections")
    
    async def list_available_tools(self) -> List[Dict[str, Any]]:
        """List all available tools from the MCP server."""
        if not self.session:
            await self.connect_to_mcp_server()
        
        tools_response = await self.session.list_tools()
        return [
            {
                "name": tool.name,
                "description": tool.description,
                "input_schema": tool.inputSchema
            }
            for tool in tools_response.tools
        ]
    
    async def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Execute an MCP tool and return the result."""
        if not self.session:
            await self.connect_to_mcp_server()
        
        logger.info(f"Executing tool: {tool_name} with args: {arguments}")
        
        try:
            result = await self.session.call_tool(tool_name, arguments)
            
            # Parse the result
            if result.content and len(result.content) > 0:
                content = result.content[0]
                if hasattr(content, 'text'):
                    return json.loads(content.text)
            
            return {"error": "No content in response"}
            
        except Exception as e:
            logger.error(f"Error executing tool {tool_name}: {str(e)}", exc_info=True)
            return {"error": str(e), "success": False}
    
    async def analyze_incident(self, incident_description: str) -> str:
        """
        Analyze an incident using the Plan-Act-Reason loop.
        
        Args:
            incident_description: Description of the incident to analyze
            
        Returns:
            Final root cause analysis
        """
        if not self.session:
            await self.connect_to_mcp_server()
        
        # Get available tools
        tools = await self.list_available_tools()
        
        # Initialize conversation with system prompt and incident
        self.conversation_history = []
        
        # First message with the incident
        initial_message = f"""Incident to analyze:

{incident_description}

Begin your investigation by planning what data you need to collect. Use the available tools to query Application Insights.
"""
        
        logger.info("Starting RCA investigation...")
        logger.info(f"Incident: {incident_description}")
        
        # Plan-Act-Reason loop
        for iteration in range(self.max_iterations):
            logger.info(f"Iteration {iteration + 1}/{self.max_iterations}")
            
            # Prepare messages for Claude
            messages = self.conversation_history.copy()
            
            if iteration == 0:
                messages.append({
                    "role": "user",
                    "content": initial_message
                })
            else:
                messages.append({
                    "role": "user",
                    "content": ITERATION_PROMPT
                })
            
            # Convert tools to Claude format
            claude_tools = []
            for tool in tools:
                claude_tools.append({
                    "name": tool["name"],
                    "description": tool["description"],
                    "input_schema": tool["input_schema"]
                })
            
            # Call Claude
            response = self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                system=SYSTEM_PROMPT,
                messages=messages,
                tools=claude_tools
            )
            
            # Process response
            assistant_message = {
                "role": "assistant",
                "content": response.content
            }
            self.conversation_history.append(assistant_message)
            
            # Check if we need to execute tools
            tool_calls = [block for block in response.content if block.type == "tool_use"]
            
            if not tool_calls:
                # No more tool calls - agent has finished analysis
                logger.info("Agent completed analysis without additional tool calls")
                
                # Extract text response
                text_blocks = [block.text for block in response.content if hasattr(block, 'text')]
                if text_blocks:
                    return "\n".join(text_blocks)
                else:
                    # Ask for final analysis
                    messages.append({
                        "role": "user",
                        "content": FINAL_ANALYSIS_PROMPT
                    })
                    final_response = self.client.messages.create(
                        model=self.model,
                        max_tokens=4096,
                        system=SYSTEM_PROMPT,
                        messages=messages
                    )
                    text_blocks = [block.text for block in final_response.content if hasattr(block, 'text')]
                    return "\n".join(text_blocks)
            
            # Execute tool calls
            tool_results = []
            for tool_call in tool_calls:
                logger.info(f"Executing tool: {tool_call.name}")
                result = await self.execute_tool(tool_call.name, tool_call.input)
                
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tool_call.id,
                    "content": json.dumps(result, indent=2)
                })
            
            # Add tool results to conversation
            self.conversation_history.append({
                "role": "user",
                "content": tool_results
            })
        
        # Max iterations reached - ask for final analysis
        logger.info(f"Reached max iterations ({self.max_iterations}), requesting final analysis")
        
        messages = self.conversation_history.copy()
        messages.append({
            "role": "user",
            "content": FINAL_ANALYSIS_PROMPT
        })
        
        final_response = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            messages=messages
        )
        
        text_blocks = [block.text for block in final_response.content if hasattr(block, 'text')]
        return "\n".join(text_blocks)
