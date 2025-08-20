#!/usr/bin/env python3
"""
Example: Research Workflow

This example demonstrates how to run a comprehensive research workflow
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

def run_research_example():
    """Run a research workflow example."""
    
    # Load environment variables
    load_dotenv()
    
    # Check for required API key
    if not os.getenv("MESH_API_KEY"):
        print("❌ Error: MESH_API_KEY environment variable is required")
        print("Please set your Mesh API key and try again.")
        return 1
    
    print("🎯 Mesh CrewAI Research Workflow Example")
    print("=" * 50)
    
    # Example research topics
    research_topics = [
        "Artificial intelligence in healthcare",
        "Renewable energy market trends 2024",
        "Remote work productivity tools",
        "Blockchain technology applications",
        "Sustainable business practices"
    ]
    
    print("\n📚 Available Research Topics:")
    for i, topic in enumerate(research_topics, 1):
        print(f"  {i}. {topic}")
    
    # Let user choose or use default
    try:
        choice = input(f"\nEnter choice (1-{len(research_topics)}) or press Enter for default: ").strip()
        if choice:
            topic_index = int(choice) - 1
            if 0 <= topic_index < len(research_topics):
                selected_topic = research_topics[topic_index]
            else:
                print("Invalid choice, using default topic.")
                selected_topic = research_topics[0]
        else:
            selected_topic = research_topics[0]
    except (ValueError, KeyboardInterrupt):
        print("Using default topic.")
        selected_topic = research_topics[0]
    
    print(f"\n🔍 Selected topic: {selected_topic}")
    
    try:
        # Initialize orchestrator
        print("\n🔧 Initializing Mesh CrewAI Orchestrator...")
        
        with MeshCrewOrchestrator() as orchestrator:
            
            # Show status
            status = orchestrator.get_status()
            print(f"✅ Orchestrator ready with {status['available_tools']} tools")
            print(f"🧠 Using LLM: {status['current_llm']}")
            
            # Create and execute research workflow
            print(f"\n🚀 Starting research workflow for: '{selected_topic}'")
            
            with WorkflowTimer("Research workflow"):
                
                # Create crew
                crew = orchestrator.create_workflow_crew(
                    workflow_type="research",
                    topic=selected_topic
                )
                
                print(f"👥 Research team assembled with {len(crew.agents)} agents:")
                for agent in crew.agents:
                    print(f"  • {agent.role}")
                
                # Execute workflow
                result = orchestrator.execute_workflow(
                    crew=crew,
                    workflow_id=f"research_example_{int(__import__('time').time())}",
                    save_results=True,
                    show_progress=True
                )
            
            # Display results
            if result["success"]:
                print("\n" + "=" * 80)
                print("🎉 Research Workflow Completed Successfully!")
                print("=" * 80)
                
                print(f"\n📊 Execution Summary:")
                print(f"  Duration: {result['execution_time']:.2f} seconds")
                print(f"  Agents used: {len(result['agents_used'])}")
                print(f"  Tasks completed: {result['tasks_completed']}")
                
                print(f"\n📄 Research Results:")
                result_preview = str(result["result"])
                if len(result_preview) > 500:
                    print(result_preview[:500] + "...")
                    print(f"\n💾 Full results saved to outputs directory")
                else:
                    print(result_preview)
                
                # Show metrics if available
                if orchestrator.metrics:
                    metrics = orchestrator.metrics.get_summary()
                    print(f"\n📈 Session Metrics:")
                    print(f"  Total workflows: {metrics['overview']['total_workflows']}")
                    print(f"  Success rate: {metrics['overview']['success_rate']:.1%}")
                
                print(f"\n✨ Example completed successfully!")
                return 0
                
            else:
                print(f"\n❌ Research workflow failed: {result.get('error', 'Unknown error')}")
                return 1
                
    except KeyboardInterrupt:
        print("\n🛑 Example interrupted by user")
        return 130
    except Exception as e:
        print(f"\n💥 Example failed: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(run_research_example())