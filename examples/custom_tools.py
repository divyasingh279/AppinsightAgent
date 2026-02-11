"""Custom tools example - demonstrating direct MCP tool usage."""

import asyncio
import json
import os
import sys
from dotenv import load_dotenv

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.agent.rca_agent import RCAAgent
from src.utils.logging_config import setup_logging

# Load environment variables
load_dotenv()

# Setup logging
setup_logging(level="INFO")


async def main():
    """Demonstrate direct usage of MCP tools."""
    
    print("=" * 80)
    print("ROOT CAUSE ANALYSIS - Custom Tools Example")
    print("=" * 80)
    
    agent = RCAAgent()
    
    try:
        # Connect to MCP server
        await agent.connect_to_mcp_server()
        
        # List available tools
        print("\nAvailable Tools:")
        print("-" * 80)
        tools = await agent.list_available_tools()
        for tool in tools:
            print(f"\n{tool['name']}:")
            print(f"  {tool['description']}")
        
        # Example 1: Query exceptions
        print("\n" + "=" * 80)
        print("Example 1: Querying Exceptions")
        print("=" * 80)
        
        exceptions_result = await agent.execute_tool(
            "query_exceptions",
            {
                "service_name": "PaymentService",
                "time_range_hours": 24,
                "limit": 5
            }
        )
        print(f"\nExceptions found: {exceptions_result.get('row_count', 0)}")
        print(json.dumps(exceptions_result, indent=2))
        
        # Example 2: Query dependencies
        print("\n" + "=" * 80)
        print("Example 2: Querying Failed Dependencies")
        print("=" * 80)
        
        dependencies_result = await agent.execute_tool(
            "query_dependencies",
            {
                "service_name": "PaymentService",
                "time_range_hours": 24,
                "limit": 5
            }
        )
        print(f"\nFailed dependencies found: {dependencies_result.get('row_count', 0)}")
        print(json.dumps(dependencies_result, indent=2))
        
        # Example 3: Cross-signal analysis
        print("\n" + "=" * 80)
        print("Example 3: Cross-Signal Analysis")
        print("=" * 80)
        
        correlation_result = await agent.execute_tool(
            "cross_signal_analysis",
            {
                "service_name": "PaymentService",
                "time_range_hours": 24
            }
        )
        print(f"\nCorrelation data points: {correlation_result.get('row_count', 0)}")
        print(json.dumps(correlation_result, indent=2))
        
        # Example 4: Custom KQL query
        print("\n" + "=" * 80)
        print("Example 4: Custom KQL Query")
        print("=" * 80)
        
        custom_query = """
        requests
        | where cloud_RoleName == 'PaymentService'
        | where success == false
        | summarize count() by resultCode, operation_Name
        | order by count_ desc
        | limit 10
        """
        
        custom_result = await agent.execute_tool(
            "custom_kql_query",
            {
                "query": custom_query,
                "time_range_hours": 24
            }
        )
        print(f"\nCustom query results: {custom_result.get('row_count', 0)}")
        print(json.dumps(custom_result, indent=2))
        
        print("\n" + "=" * 80)
        print("All examples completed successfully!")
        print("=" * 80)
        
    except Exception as e:
        print(f"\nError during tool execution: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        await agent.close()


if __name__ == "__main__":
    asyncio.run(main())
