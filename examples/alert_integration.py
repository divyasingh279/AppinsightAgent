"""Alert integration example."""

import asyncio
import json
import os
import sys
from dotenv import load_dotenv

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.agent.alert_handler import AlertHandler
from src.utils.logging_config import setup_logging

# Load environment variables
load_dotenv()

# Setup logging
setup_logging(level="INFO")


async def main():
    """Demonstrate alert-triggered RCA."""
    
    # Example Azure Monitor alert payload
    alert_payload = {
        "data": {
            "essentials": {
                "alertRule": "PaymentService-HighErrorRate",
                "severity": "Sev2",
                "description": "Payment service error rate exceeded 10%",
                "firedDateTime": "2026-02-10T14:30:00Z",
                "monitorCondition": "Fired"
            },
            "alertContext": {
                "condition": {
                    "metricName": "requests/failed",
                    "metricValue": 15.2,
                    "threshold": 10.0,
                    "operator": "GreaterThan"
                },
                "dimensions": {
                    "cloud_RoleName": "PaymentService",
                    "cloud_RoleInstance": "payment-service-01"
                }
            }
        }
    }
    
    print("=" * 80)
    print("ROOT CAUSE ANALYSIS - Alert Integration Example")
    print("=" * 80)
    print(f"\nAlert Payload:\n{json.dumps(alert_payload, indent=2)}")
    print("\nProcessing alert and starting RCA...\n")
    
    handler = AlertHandler()
    
    try:
        analysis = await handler.handle_alert(alert_payload)
        
        print("=" * 80)
        print("ANALYSIS RESULTS")
        print("=" * 80)
        print(analysis)
        print("=" * 80)
        
    except Exception as e:
        print(f"\nError during alert handling: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
