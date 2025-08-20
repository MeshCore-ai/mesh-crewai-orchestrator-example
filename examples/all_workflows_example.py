#!/usr/bin/env python3
"""
Example: All Workflow Types

This example demonstrates all available workflow types in the
Mesh CrewAI Orchestrator and allows interactive selection.
"""

import os
import sys
import time
from pathlib import Path
from dotenv import load_dotenv

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from orchestrator import MeshCrewOrchestrator
from orchestrator.utils import WorkflowTimer

def display_menu():
    """Display the workflow selection menu."""
    
    workflows = {
        "1": {
            "type": "research",
            "name": "📚 Comprehensive Research",
            "description": "Deep dive research on any topic with analysis and reporting",
            "example_topics": [
                "Artificial intelligence in healthcare",
                "Renewable energy market trends",
                "Remote work productivity tools"
            ]
        },
        "2": {
            "type": "market_analysis",
            "name": "📊 Market Analysis", 
            "description": "Market research and competitive intelligence with strategic insights",
            "example_topics": [
                "Electric vehicle charging infrastructure",
                "SaaS CRM platforms market",
                "Cloud cybersecurity solutions"
            ]
        },
        "3": {
            "type": "competitive_intel",
            "name": "🕵️ Competitive Intelligence",
            "description": "Competitive intelligence gathering and strategic analysis",
            "example_topics": [
                "Cloud storage provider comparison",
                "E-commerce platform competitive analysis",
                "AI tool marketplace intelligence"
            ]
        },
        "4": {
            "type": "content_creation",
            "name": "✍️ Content Creation",
            "description": "Multi-stage content development with research and review",
            "example_topics": [
                "Technical blog post on API security",
                "Whitepaper on digital transformation",
                "Product documentation guide"
            ]
        },
        "5": {
            "type": "technical_analysis",
            "name": "🔬 Technical Analysis",
            "description": "Deep technical investigation with comprehensive documentation",
            "example_topics": [
                "Kubernetes architecture evaluation",
                "Database performance optimization",
                "API gateway technology assessment"
            ]
        }
    }
    
    print("\n🎯 Select a Workflow Type:")
    print("=" * 50)
    
    for key, workflow in workflows.items():
        print(f"\n{key}. {workflow['name']}")
        print(f"   {workflow['description']}")
        print(f"   Examples: {', '.join(workflow['example_topics'][:2])}...")
    
    return workflows

def get_custom_topic():
    """Get a custom topic from the user."""
    
    print("\n📝 Topic Selection:")
    print("1. Use suggested topic for workflow type")
    print("2. Enter custom topic")
    
    choice = input("\nEnter choice (1-2): ").strip()
    
    if choice == "2":
        custom_topic = input("Enter your custom topic: ").strip()
        if custom_topic:
            return custom_topic
    
    return None

def run_workflow_example(orchestrator, workflow_type, topic):
    """Run a specific workflow example."""
    
    print(f"\n🚀 Starting {workflow_type} workflow for: '{topic}'")
    
    with WorkflowTimer(f"{workflow_type.title()} workflow"):
        
        # Create crew
        crew = orchestrator.create_workflow_crew(
            workflow_type=workflow_type,
            topic=topic
        )
        
        print(f"👥 Team assembled with {len(crew.agents)} agents:")
        for agent in crew.agents:
            print(f"  • {agent.role}")
        
        # Execute workflow
        result = orchestrator.execute_workflow(
            crew=crew,
            workflow_id=f"{workflow_type}_example_{int(time.time())}",
            save_results=True,
            show_progress=True
        )
        
        return result

def main():
    """Main function to run the all workflows example."""
    
    # Load environment variables
    load_dotenv()
    
    # Check for required API key
    if not os.getenv("MESH_API_KEY"):
        print("❌ Error: MESH_API_KEY environment variable is required")
        print("Please set your Mesh API key and try again.")
        return 1
    
    print("🤖 Mesh CrewAI Orchestrator - All Workflows Example")
    print("=" * 60)
    print("This example demonstrates all available workflow types.")
    
    try:
        # Display workflow menu
        workflows = display_menu()
        
        # Get user selection
        choice = input(f"\nEnter your choice (1-5): ").strip()
        
        if choice not in workflows:
            print("Invalid choice. Using research workflow as default.")
            choice = "1"
        
        selected_workflow = workflows[choice]
        workflow_type = selected_workflow["type"]
        
        print(f"\n✅ Selected: {selected_workflow['name']}")
        print(f"📄 Description: {selected_workflow['description']}")
        
        # Get topic
        custom_topic = get_custom_topic()
        
        if custom_topic:
            topic = custom_topic
        else:
            # Use first suggested topic
            topic = selected_workflow["example_topics"][0]
        
        print(f"\n🎯 Topic: {topic}")
        
        # Confirm before running
        confirm = input("\nProceed with this workflow? (y/N): ").strip().lower()
        if confirm not in ['y', 'yes']:
            print("Cancelled by user.")
            return 0
        
        # Initialize orchestrator and run workflow
        print("\n🔧 Initializing Mesh CrewAI Orchestrator...")
        
        with MeshCrewOrchestrator() as orchestrator:
            
            # Show status
            status = orchestrator.get_status()
            print(f"✅ Orchestrator ready with {status['available_tools']} tools")
            print(f"🧠 Using LLM: {status['current_llm']}")
            
            # Run the selected workflow
            result = run_workflow_example(orchestrator, workflow_type, topic)
            
            # Display results
            if result["success"]:
                print("\n" + "=" * 80)
                print("🎉 Workflow Completed Successfully!")
                print("=" * 80)
                
                print(f"\n📊 Execution Summary:")
                print(f"  Workflow type: {workflow_type}")
                print(f"  Duration: {result['execution_time']:.2f} seconds")
                print(f"  Agents used: {len(result['agents_used'])}")
                print(f"  Tasks completed: {result['tasks_completed']}")
                
                print(f"\n📄 Results Preview:")
                result_preview = str(result["result"])
                if len(result_preview) > 800:
                    print(result_preview[:800] + "...")
                    print(f"\n💾 Full results saved to outputs directory")
                else:
                    print(result_preview)
                
                # Show metrics if available
                if orchestrator.metrics:
                    metrics = orchestrator.metrics.get_summary()
                    print(f"\n📈 Session Metrics:")
                    print(f"  Total workflows: {metrics['overview']['total_workflows']}")
                    print(f"  Success rate: {metrics['overview']['success_rate']:.1%}")
                    print(f"  Average duration: {metrics['performance']['average_response_time']:.1f}s")
                
                print(f"\n✨ All workflows example completed successfully!")
                return 0
                
            else:
                print(f"\n❌ Workflow failed: {result.get('error', 'Unknown error')}")
                return 1
                
    except KeyboardInterrupt:
        print("\n🛑 Example interrupted by user")
        return 130
    except Exception as e:
        print(f"\n💥 Example failed: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())