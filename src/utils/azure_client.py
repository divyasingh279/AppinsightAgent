"""Azure client utilities with retry logic."""

import os
from typing import Optional, Any, Dict
from azure.identity import ClientSecretCredential
from azure.monitor.query import LogsQueryClient
from azure.core.exceptions import AzureError
import logging

logger = logging.getLogger(__name__)


class AzureClientWrapper:
    """Wrapper for Azure clients with enhanced error handling and retry logic."""
    
    def __init__(
        self,
        workspace_id: Optional[str] = None,
        tenant_id: Optional[str] = None,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None
    ):
        """
        Initialize Azure client wrapper.
        
        Args:
            workspace_id: Log Analytics workspace ID
            tenant_id: Azure tenant ID
            client_id: Azure client ID
            client_secret: Azure client secret
        """
        self.workspace_id = workspace_id or os.getenv("AZURE_WORKSPACE_ID")
        self.tenant_id = tenant_id or os.getenv("AZURE_TENANT_ID")
        self.client_id = client_id or os.getenv("AZURE_CLIENT_ID")
        self.client_secret = client_secret or os.getenv("AZURE_CLIENT_SECRET")
        
        if not all([self.workspace_id, self.tenant_id, self.client_id, self.client_secret]):
            raise ValueError(
                "Missing required Azure credentials. Please set AZURE_WORKSPACE_ID, "
                "AZURE_TENANT_ID, AZURE_CLIENT_ID, and AZURE_CLIENT_SECRET environment variables."
            )
        
        self._credential = None
        self._logs_client = None
    
    @property
    def credential(self) -> ClientSecretCredential:
        """Get or create Azure credential."""
        if self._credential is None:
            self._credential = ClientSecretCredential(
                tenant_id=self.tenant_id,
                client_id=self.client_id,
                client_secret=self.client_secret
            )
        return self._credential
    
    @property
    def logs_client(self) -> LogsQueryClient:
        """Get or create Logs Query client."""
        if self._logs_client is None:
            self._logs_client = LogsQueryClient(self.credential)
        return self._logs_client
    
    async def execute_query(
        self,
        query: str,
        timespan: Optional[str] = None,
        max_retries: int = 3
    ) -> Dict[str, Any]:
        """
        Execute a KQL query with retry logic.
        
        Args:
            query: KQL query string
            timespan: Time range for the query (e.g., "PT1H" for last hour)
            max_retries: Maximum number of retry attempts
            
        Returns:
            Dictionary with query results and metadata
        """
        from datetime import timedelta
        
        for attempt in range(max_retries):
            try:
                logger.info(f"Executing query (attempt {attempt + 1}/{max_retries})")
                logger.debug(f"Query: {query}")
                
                # Default to last 24 hours if no timespan provided
                if timespan is None:
                    timespan = timedelta(hours=24)
                
                response = self.logs_client.query_workspace(
                    workspace_id=self.workspace_id,
                    query=query,
                    timespan=timespan
                )
                
                # Convert response to dictionary
                results = []
                if response.tables:
                    table = response.tables[0]
                    for row in table.rows:
                        row_dict = {}
                        for i, col in enumerate(table.columns):
                            row_dict[col.name] = row[i]
                        results.append(row_dict)
                
                return {
                    "success": True,
                    "results": results,
                    "row_count": len(results),
                    "query": query
                }
                
            except AzureError as e:
                logger.error(f"Azure error on attempt {attempt + 1}: {str(e)}")
                if attempt == max_retries - 1:
                    return {
                        "success": False,
                        "error": str(e),
                        "query": query,
                        "row_count": 0,
                        "results": []
                    }
            except Exception as e:
                logger.error(f"Unexpected error on attempt {attempt + 1}: {str(e)}")
                if attempt == max_retries - 1:
                    return {
                        "success": False,
                        "error": str(e),
                        "query": query,
                        "row_count": 0,
                        "results": []
                    }
        
        return {
            "success": False,
            "error": "Max retries exceeded",
            "query": query,
            "row_count": 0,
            "results": []
        }
    
    def close(self) -> None:
        """Close Azure clients and clean up resources."""
        if self._logs_client:
            self._logs_client.close()
        if self._credential:
            self._credential.close()
