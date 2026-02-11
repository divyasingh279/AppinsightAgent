"""Basic RCA analysis example."""

import asyncio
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
    """Run a basic RCA analysis."""
    
    # Example incident description
    incident = """
    We're experiencing HTTP 500 errors in PaymentService starting at 14:30 UTC.
    Users unable to complete checkout. Error rate spiked from 0.1% to 15%.
    The issue appears to be affecting all checkout operations.
    """
    
    print("=" * 80)
    print("ROOT CAUSE ANALYSIS - Basic Example")
    print("=" * 80)
    print(f"\nIncident Description:\n{incident}")
    print("\nStarting analysis...\n")
    
    agent = RCAAgent()
    try:
        analysis = await agent.analyze_incident(incident)
        
        print("=" * 80)
        print("ANALYSIS RESULTS")
        print("=" * 80)
        print(analysis)
        print("=" * 80)
        
    except Exception as e:
        print(f"\nError during analysis: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        await agent.close()


if __name__ == "__main__":
    asyncio.run(main())
