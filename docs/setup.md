# Setup Guide

This guide will walk you through setting up the AppInsight RCA Agent from scratch.

## Prerequisites

### System Requirements

- Python 3.9 or higher
- pip (Python package manager)
- Git
- (Optional) Docker and Docker Compose for containerized deployment

### Azure Requirements

1. **Azure Subscription** with:
   - Application Insights resource
   - Log Analytics workspace
   - Active telemetry data

2. **Service Principal** with:
   - Log Analytics Reader role
   - Access to the Log Analytics workspace

3. **Azure CLI** (optional, for deployment):
   ```bash
   curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash
   ```

### LLM API Access

You need an API key from one of:
- [Anthropic Claude](https://www.anthropic.com/) (recommended)
- [OpenAI GPT-4](https://platform.openai.com/)

## Step 1: Create Azure Service Principal

### Using Azure Portal

1. Navigate to Azure Active Directory → App registrations
2. Click "New registration"
3. Name: "AppInsight-RCA-Agent"
4. Click "Register"
5. Note the **Application (client) ID** and **Directory (tenant) ID**
6. Go to "Certificates & secrets"
7. Create new client secret
8. Note the **Secret value** (save immediately, it won't show again)

### Using Azure CLI

```bash
# Create service principal
az ad sp create-for-rbac \
  --name "AppInsight-RCA-Agent" \
  --role "Log Analytics Reader" \
  --scopes /subscriptions/{subscription-id}/resourceGroups/{resource-group}

# Output will contain:
# - appId (CLIENT_ID)
# - password (CLIENT_SECRET)
# - tenant (TENANT_ID)
```

## Step 2: Get Log Analytics Workspace ID

### Using Azure Portal

1. Navigate to your Log Analytics workspace
2. Go to "Properties"
3. Copy the **Workspace ID**

### Using Azure CLI

```bash
az monitor log-analytics workspace show \
  --resource-group {resource-group} \
  --workspace-name {workspace-name} \
  --query customerId -o tsv
```

## Step 3: Install AppInsight RCA Agent

### Clone Repository

```bash
git clone https://github.com/divyasingh279/AppinsightAgent.git
cd AppinsightAgent
```

### Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate it
# On Linux/Mac:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

### Install Dependencies

```bash
# Install required packages
pip install -r requirements.txt

# Or install in development mode
pip install -e .

# For development with testing tools
pip install -e ".[dev]"
```

## Step 4: Configure Environment Variables

### Create .env File

```bash
cp .env.example .env
```

### Edit .env File

Open `.env` in your editor and fill in the values:

```bash
# Azure Configuration
AZURE_WORKSPACE_ID=<your-log-analytics-workspace-id>
AZURE_TENANT_ID=<your-azure-tenant-id>
AZURE_CLIENT_ID=<your-service-principal-client-id>
AZURE_CLIENT_SECRET=<your-service-principal-secret>

# LLM Configuration (choose one)
ANTHROPIC_API_KEY=<your-anthropic-api-key>
# OPENAI_API_KEY=<your-openai-api-key>

# Optional: Logging
LOG_LEVEL=INFO  # DEBUG, INFO, WARNING, ERROR

# Optional: RCA Output
RCA_OUTPUT_DIR=/tmp  # Where to save RCA results
```

### Verify Configuration

```bash
# Test Azure credentials
python -c "
from src.utils.azure_client import AzureClientWrapper
import asyncio

async def test():
    client = AzureClientWrapper()
    result = await client.execute_query('requests | count')
    print(f'✓ Azure connection successful! Row count: {result.get(\"row_count\", 0)}')

asyncio.run(test())
"
```

## Step 5: Verify Installation

### Test MCP Server

```bash
# Start the MCP server (will run in foreground)
python -m src.mcp_server.app_insights_server
```

In another terminal:
```bash
# Test MCP tools
python examples/custom_tools.py
```

Expected output: List of available tools and sample query results

### Test RCA Agent

```bash
python examples/basic_analysis.py
```

Expected output: Complete RCA analysis with timeline and recommendations

## Step 6: Optional - Docker Setup

### Build Docker Image

```bash
docker build -t appinsight-agent .
```

### Run with Docker Compose

Create `.env` file with credentials, then:

```bash
docker-compose up
```

### Verify Docker Deployment

```bash
# Check running containers
docker ps

# View logs
docker-compose logs -f rca-agent
```

## Step 7: Optional - Azure Deployment

### Deploy to Azure Container Apps

```bash
# Make deployment script executable
chmod +x scripts/deploy.sh

# Run deployment
./scripts/deploy.sh

# Select option 2 (Azure Container Apps)
# Follow the prompts
```

### Configure Secrets in Azure

```bash
# Add secrets to Container App
az containerapp secret set \
  --name appinsight-rca-agent \
  --resource-group {resource-group} \
  --secrets \
    azure-workspace-id={workspace-id} \
    azure-tenant-id={tenant-id} \
    azure-client-id={client-id} \
    azure-client-secret={client-secret} \
    anthropic-api-key={api-key}
```

## Troubleshooting

### Issue: "Missing required Azure credentials"

**Solution**: Verify all Azure environment variables are set:
```bash
echo $AZURE_WORKSPACE_ID
echo $AZURE_TENANT_ID
echo $AZURE_CLIENT_ID
echo $AZURE_CLIENT_SECRET
```

### Issue: "ANTHROPIC_API_KEY must be set"

**Solution**: Add API key to `.env` file:
```bash
ANTHROPIC_API_KEY=sk-ant-...
```

### Issue: "Azure authentication failed"

**Solutions**:
1. Verify service principal credentials are correct
2. Check service principal has Log Analytics Reader role:
   ```bash
   az role assignment list \
     --assignee {client-id} \
     --all
   ```
3. Ensure workspace ID is correct

### Issue: "No data returned from queries"

**Solutions**:
1. Verify Application Insights has data for the time range
2. Check service name matches actual cloud_RoleName in Application Insights:
   ```bash
   # Test query
   requests | distinct cloud_RoleName | limit 10
   ```
3. Adjust time_range_hours parameter

### Issue: "ModuleNotFoundError"

**Solution**: Ensure virtual environment is activated and dependencies installed:
```bash
source venv/bin/activate
pip install -r requirements.txt
```

### Issue: "Rate limit exceeded"

**Solutions**:
1. For Anthropic: Check your API rate limits
2. For Azure: Review Log Analytics query quotas
3. Increase delay between iterations
4. Reduce max_iterations

## Validation Checklist

After setup, verify:

- [ ] Python 3.9+ installed (`python --version`)
- [ ] Virtual environment created and activated
- [ ] All dependencies installed (`pip list`)
- [ ] `.env` file created with all required variables
- [ ] Azure credentials valid (test query succeeds)
- [ ] Anthropic/OpenAI API key valid
- [ ] MCP server starts without errors
- [ ] Example scripts run successfully
- [ ] (Optional) Docker image builds successfully
- [ ] (Optional) Azure deployment completes

## Next Steps

After successful setup:

1. **Read Usage Guide**: Learn how to use the agent effectively
   ```bash
   cat docs/usage.md
   ```

2. **Explore Examples**: Try different scenarios
   ```bash
   ls examples/
   ```

3. **Configure Alerts**: Set up Azure Monitor alert integration
   - Create alert rules in Azure Monitor
   - Configure webhooks to trigger RCA

4. **Customize**: Extend the agent for your needs
   ```bash
   cat docs/extending.md
   ```

## Support

If you encounter issues not covered here:

1. Check the [GitHub Issues](https://github.com/divyasingh279/AppinsightAgent/issues)
2. Review Application Insights data in Azure Portal
3. Enable DEBUG logging: `LOG_LEVEL=DEBUG`
4. Review logs in `/tmp` or configured log directory

## Security Best Practices

1. **Never commit .env file** - Already in .gitignore
2. **Rotate credentials regularly** - Change service principal secrets
3. **Use Key Vault** - For production deployments
4. **Limit permissions** - Service principal should have read-only access
5. **Monitor usage** - Track API calls and Azure query usage

## Performance Tuning

For large-scale deployments:

1. **Adjust query timeouts**:
   ```python
   client = AzureClientWrapper()
   # Modify in azure_client.py
   ```

2. **Optimize KQL queries**:
   - Use time filters
   - Limit result sets
   - Add appropriate indexes in Log Analytics

3. **Tune max_iterations**:
   ```python
   agent = RCAAgent(max_iterations=5)  # Reduce for faster analysis
   ```

4. **Cache frequently accessed data**:
   - Implement caching layer for common queries
   - Use Redis for distributed caching

## Monitoring Setup

Enable monitoring for production use:

1. **Application Insights** for the agent itself:
   ```python
   # Add to your code
   from opencensus.ext.azure.log_exporter import AzureLogHandler
   ```

2. **Log aggregation**:
   ```bash
   LOG_FILE=/var/log/rca-agent/app.log
   ```

3. **Health checks**:
   ```python
   # Add health check endpoint
   # Monitor agent availability
   ```

Ready to use the agent? Proceed to [Usage Guide](usage.md)!
