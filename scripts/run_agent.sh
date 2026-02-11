#!/bin/bash
# Run the RCA Agent

set -e

# Load environment variables if .env exists
if [ -f .env ]; then
    echo "Loading environment variables from .env"
    export $(cat .env | grep -v '^#' | xargs)
fi

# Check required environment variables
if [ -z "$ANTHROPIC_API_KEY" ] && [ -z "$OPENAI_API_KEY" ]; then
    echo "Error: Missing LLM API key"
    echo "Please set either ANTHROPIC_API_KEY or OPENAI_API_KEY"
    exit 1
fi

if [ -z "$AZURE_WORKSPACE_ID" ] || [ -z "$AZURE_TENANT_ID" ] || \
   [ -z "$AZURE_CLIENT_ID" ] || [ -z "$AZURE_CLIENT_SECRET" ]; then
    echo "Error: Missing required Azure environment variables"
    echo "Please set AZURE_WORKSPACE_ID, AZURE_TENANT_ID, AZURE_CLIENT_ID, and AZURE_CLIENT_SECRET"
    exit 1
fi

# Default to basic analysis example if no argument provided
EXAMPLE=${1:-basic_analysis}

echo "Running RCA Agent example: $EXAMPLE"
python examples/${EXAMPLE}.py
