#!/usr/bin/env python3
"""
Example: Market Analysis Workflow

This example demonstrates how to run a market analysis workflow
using the Mesh CrewAI Orchestrator.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from orchestrator import MeshCrewOrchestrator
from orchestrator.utils import WorkflowTimer

def run_market_analysis_example():
    """Run a market analysis workflow example."""
    
    # Load environment variables
    load_dotenv()
    
    # Check for required API key
    if not os.getenv("MESH_API_KEY"):
        print("❌ Error: MESH_API_KEY environment variable is required")
        print("Please set your Mesh API key and try again.")
        return 1
    
    print("📊 Mesh CrewAI Market Analysis Workflow Example")
    print("=" * 55)
    
    # Example market analysis topics
    market_topics = [
        "Electric vehicle charging infrastructure market",
        "SaaS customer relationship management platforms",
        "Cloud-based cybersecurity solutions",
        "AI-powered healthcare diagnostics market",
        "Sustainable packaging industry trends"
    ]
    
    print("\n📈 Available Market Analysis Topics:")
    for i, topic in enumerate(market_topics, 1):
        print(f"  {i}. {topic}")
    
    # Let user choose or use default
    try:
        choice = input(f"\nEnter choice (1-{len(market_topics)}) or press Enter for default: ").strip()
        if choice:
            topic_index = int(choice) - 1
            if 0 <= topic_index < len(market_topics):
                selected_topic = market_topics[topic_index]
            else:
                print("Invalid choice, using default topic.")
                selected_topic = market_topics[0]
        else:
            selected_topic = market_topics[0]
    except (ValueError, KeyboardInterrupt):
        print("Using default topic.")
        selected_topic = market_topics[0]
    
    print(f"\n🎯 Selected market: {selected_topic}")
    
    try:
        # Initialize orchestrator
        print("\n🔧 Initializing Mesh CrewAI Orchestrator...")
        
        with MeshCrewOrchestrator() as orchestrator:
            
            # Show status
            status = orchestrator.get_status()
            print(f"✅ Orchestrator ready with {status['available_tools']} tools")
            print(f"🧠 Using LLM: {status['current_llm']}")
            
            # Create and execute market analysis workflow
            print(f"\n🚀 Starting market analysis for: '{selected_topic}'")
            
            with WorkflowTimer("Market analysis workflow"):
                
                # Create crew
                crew = orchestrator.create_workflow_crew(
                    workflow_type="market_analysis",
                    topic=selected_topic
                )
                
                print(f"👥 Market analysis team assembled with {len(crew.agents)} agents:")
                for agent in crew.agents:
                    print(f"  • {agent.role}")
                
                print(f"\n📋 Analysis process:")
                print("  1. Market Research Specialist - Gather market data and competitive intelligence")
                print("  2. Market Data Analyst - Analyze trends and identify opportunities") 
                print("  3. Strategic Business Analyst - Develop strategic recommendations")
                
                # Execute workflow
                result = orchestrator.execute_workflow(
                    crew=crew,
                    workflow_id=f"market_analysis_{int(__import__('time').time())}",
                    save_results=True,
                    show_progress=True
                )
            
            # Display results
            if result["success"]:
                print("\n" + "=" * 80)
                print("🎉 Market Analysis Completed Successfully!")
                print("=" * 80)
                
                print(f"\n📊 Execution Summary:")
                print(f"  Duration: {result['execution_time']:.2f} seconds")
                print(f"  Agents used: {len(result['agents_used'])}")
                print(f"  Tasks completed: {result['tasks_completed']}")
                
                print(f"\n📈 Market Analysis Results:")
                result_preview = str(result["result"])
                if len(result_preview) > 600:
                    print(result_preview[:600] + "...")
                    print(f"\n💾 Full analysis saved to outputs directory")
                else:
                    print(result_preview)
                
                # Show key insights
                print(f"\n🔍 Key Analysis Areas Covered:")
                print("  • Market size, growth, and segmentation")
                print("  • Competitive landscape and positioning")
                print("  • Customer demographics and behavior")
                print("  • Strategic recommendations and opportunities")
                
                # Show metrics if available
                if orchestrator.metrics:
                    metrics = orchestrator.metrics.get_summary()
                    print(f"\n📈 Session Metrics:")
                    print(f"  Total workflows: {metrics['overview']['total_workflows']}")
                    print(f"  Success rate: {metrics['overview']['success_rate']:.1%}")
                
                print(f"\n✨ Market analysis example completed successfully!")
                return 0
                
            else:
                print(f"\n❌ Market analysis failed: {result.get('error', 'Unknown error')}")
                return 1
                
    except KeyboardInterrupt:
        print("\n🛑 Example interrupted by user")
        return 130
    except Exception as e:
        print(f"\n💥 Example failed: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(run_market_analysis_example())