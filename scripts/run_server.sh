#!/bin/bash
# Start the Application Insights MCP Server

set -e

# Load environment variables if .env exists
if [ -f .env ]; then
    echo "Loading environment variables from .env"
    export $(cat .env | grep -v '^#' | xargs)
fi

# Check required environment variables
if [ -z "$AZURE_WORKSPACE_ID" ] || [ -z "$AZURE_TENANT_ID" ] || \
   [ -z "$AZURE_CLIENT_ID" ] || [ -z "$AZURE_CLIENT_SECRET" ]; then
    echo "Error: Missing required Azure environment variables"
    echo "Please set AZURE_WORKSPACE_ID, AZURE_TENANT_ID, AZURE_CLIENT_ID, and AZURE_CLIENT_SECRET"
    exit 1
fi

echo "Starting Application Insights MCP Server..."
python -m src.mcp_server.app_insights_server
