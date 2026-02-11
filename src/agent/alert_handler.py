"""Alert handler for automated RCA trigger from Azure Monitor."""

import asyncio
import json
import os
from typing import Any, Dict, Optional
from datetime import datetime

from src.agent.rca_agent import RCAAgent
from src.utils.logging_config import setup_logging, get_logger

setup_logging(level=os.getenv("LOG_LEVEL", "INFO"))
logger = get_logger(__name__)


class AlertHandler:
    """Handle Azure Monitor alerts and trigger RCA automatically."""
    
    def __init__(self, rca_agent: Optional[RCAAgent] = None):
        """
        Initialize alert handler.
        
        Args:
            rca_agent: Optional RCAAgent instance (creates new one if not provided)
        """
        self.rca_agent = rca_agent
        
    async def handle_alert(self, alert_data: Dict[str, Any]) -> str:
        """
        Handle an Azure Monitor alert and perform RCA.
        
        Args:
            alert_data: Azure Monitor alert webhook payload
            
        Returns:
            RCA analysis result
        """
        logger.info("Received alert for RCA analysis")
        
        # Parse alert data
        incident_description = self._parse_alert(alert_data)
        
        logger.info(f"Parsed incident: {incident_description}")
        
        # Track if we created the agent in this method
        agent_created_here = False
        
        # Create RCA agent if not provided
        if not self.rca_agent:
            self.rca_agent = RCAAgent()
            agent_created_here = True
        
        try:
            # Perform RCA
            analysis = await self.rca_agent.analyze_incident(incident_description)
            
            logger.info("RCA analysis completed successfully")
            
            # Post results (implement integrations as needed)
            await self._post_results(alert_data, analysis)
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error during RCA analysis: {str(e)}", exc_info=True)
            raise
        finally:
            # Only close agent if we created it in this method
            if agent_created_here and self.rca_agent:
                await self.rca_agent.close()
    
    def _parse_alert(self, alert_data: Dict[str, Any]) -> str:
        """
        Parse Azure Monitor alert into incident description.
        
        Args:
            alert_data: Azure Monitor alert webhook payload
            
        Returns:
            Formatted incident description
        """
        # Extract key information from alert
        alert_name = alert_data.get("data", {}).get("essentials", {}).get("alertRule", "Unknown Alert")
        severity = alert_data.get("data", {}).get("essentials", {}).get("severity", "Unknown")
        description = alert_data.get("data", {}).get("essentials", {}).get("description", "")
        fired_time = alert_data.get("data", {}).get("essentials", {}).get("firedDateTime", "")
        
        # Extract alert context
        alert_context = alert_data.get("data", {}).get("alertContext", {})
        condition = alert_context.get("condition", {})
        
        # Build incident description
        incident_parts = [
            f"Alert: {alert_name}",
            f"Severity: {severity}",
            f"Fired at: {fired_time}",
        ]
        
        if description:
            incident_parts.append(f"Description: {description}")
        
        # Add condition details if available
        if condition:
            metric = condition.get("metricName", "")
            threshold = condition.get("threshold", "")
            actual_value = condition.get("metricValue", "")
            
            if metric:
                incident_parts.append(f"Metric: {metric}")
                if threshold:
                    incident_parts.append(f"Threshold: {threshold}")
                if actual_value:
                    incident_parts.append(f"Actual value: {actual_value}")
        
        # Add dimensions (service name, etc.)
        dimensions = alert_context.get("dimensions", {})
        if dimensions:
            incident_parts.append(f"Dimensions: {json.dumps(dimensions)}")
        
        return "\n".join(incident_parts)
    
    async def _post_results(self, alert_data: Dict[str, Any], analysis: str) -> None:
        """
        Post RCA results to configured channels.
        
        Args:
            alert_data: Original alert data
            analysis: RCA analysis result
        """
        # This is a placeholder for integrations
        # Implement posting to:
        # - Microsoft Teams
        # - Slack
        # - Azure DevOps work items
        # - Email
        # - Webhook endpoints
        
        logger.info("RCA results ready for posting")
        
        # Example: Save to file for now
        output_dir = os.getenv("RCA_OUTPUT_DIR", "/tmp")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        alert_name = alert_data.get("data", {}).get("essentials", {}).get("alertRule", "alert")
        safe_name = "".join(c if c.isalnum() else "_" for c in alert_name)
        
        output_file = os.path.join(output_dir, f"rca_{safe_name}_{timestamp}.txt")
        
        try:
            with open(output_file, "w") as f:
                f.write(f"=== ROOT CAUSE ANALYSIS ===\n\n")
                f.write(f"Alert: {alert_name}\n")
                f.write(f"Timestamp: {timestamp}\n\n")
                f.write("=== ANALYSIS ===\n\n")
                f.write(analysis)
            
            logger.info(f"RCA results saved to {output_file}")
        except Exception as e:
            logger.error(f"Error saving RCA results: {str(e)}")
    
    async def handle_webhook(self, webhook_payload: str) -> str:
        """
        Handle webhook from Azure Monitor.
        
        Args:
            webhook_payload: JSON payload from webhook
            
        Returns:
            RCA analysis result
        """
        try:
            alert_data = json.loads(webhook_payload)
            return await self.handle_alert(alert_data)
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in webhook payload: {str(e)}")
            raise ValueError("Invalid webhook payload")


# Example Azure Monitor alert webhook handler
async def azure_monitor_webhook_handler(request_body: str) -> Dict[str, Any]:
    """
    Example webhook handler for Azure Monitor alerts.
    
    Args:
        request_body: Raw webhook request body
        
    Returns:
        Response with RCA results
    """
    handler = AlertHandler()
    
    try:
        analysis = await handler.handle_webhook(request_body)
        return {
            "status": "success",
            "analysis": analysis
        }
    except Exception as e:
        logger.error(f"Webhook handler error: {str(e)}", exc_info=True)
        return {
            "status": "error",
            "error": str(e)
        }
