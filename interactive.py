#!/usr/bin/env python3
"""Interactive workflow builder for Mesh CrewAI Orchestrator."""

import os
import sys
import time
from pathlib import Path
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt, Confirm, IntPrompt
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.text import Text

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from orchestrator import MeshCrewOrchestrator
from orchestrator.utils import WorkflowTimer, create_workflow_summary

console = Console()


class InteractiveWorkflowBuilder:
    """Interactive builder for creating and running CrewAI workflows."""
    
    def __init__(self):
        """Initialize the interactive builder."""
        self.orchestrator = None
        self.session_results = []
    
    def welcome(self):
        """Display welcome message and instructions."""
        
        welcome_text = """
🎯 Welcome to the Mesh CrewAI Interactive Workflow Builder!

This tool helps you create and run multi-agent AI workflows using the power of 
CrewAI collaboration and Mesh platform tools.

What you can do:
• Choose from pre-built workflow templates
• Customize agent teams for your specific needs  
• Run complex research and analysis workflows
• Monitor performance and results in real-time

Let's get started! 🚀
"""
        
        console.print(Panel(welcome_text, title="Mesh CrewAI Orchestrator", border_style="cyan"))
    
    def initialize_orchestrator(self):
        """Initialize the orchestrator with user feedback."""
        
        console.print("🔧 Initializing Mesh CrewAI Orchestrator...")
        
        try:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                
                task = progress.add_task("Connecting to Mesh platform...", total=None)
                self.orchestrator = MeshCrewOrchestrator()
                progress.update(task, description="✅ Connected to Mesh platform")
                
                status = self.orchestrator.get_status()
                
                # Display initialization summary
                init_table = Table(title="Initialization Summary")
                init_table.add_column("Component", style="cyan")
                init_table.add_column("Status", style="bold green")
                
                init_table.add_row("Mesh Tools", f"{status['available_tools']} available")
                init_table.add_row("Current LLM", status['current_llm'])
                init_table.add_row("Available LLMs", str(len(status['available_llms'])))
                init_table.add_row("Monitoring", "Enabled" if status['monitoring_enabled'] else "Disabled")
                
                console.print(init_table)
            
            return True
            
        except Exception as e:
            console.print(f"[bold red]❌ Initialization failed:[/bold red] {e}")
            return False
    
    def show_workflow_menu(self) -> str:
        """Show workflow selection menu and get user choice."""
        
        workflows = {
            "1": {
                "name": "research",
                "title": "📚 Comprehensive Research",
                "description": "Deep dive research on any topic with analysis and reporting",
                "agents": "Researcher → Analyst → Writer",
                "use_cases": "Academic research, market studies, competitive analysis"
            },
            "2": {
                "name": "market_analysis", 
                "title": "📊 Market Analysis",
                "description": "Market research and competitive intelligence with strategic insights",
                "agents": "Market Researcher → Data Analyst → Strategist",
                "use_cases": "Market entry, competitive positioning, investment research"
            },
            "3": {
                "name": "content_creation",
                "title": "✍️ Content Creation",
                "description": "Multi-stage content development with research and review",
                "agents": "Researcher → Writer → Editor → Reviewer",
                "use_cases": "Blog posts, whitepapers, marketing content, documentation"
            },
            "4": {
                "name": "technical_analysis",
                "title": "🔬 Technical Analysis", 
                "description": "Deep technical investigation with documentation",
                "agents": "Technical Researcher → Systems Analyst → Documentation Specialist",
                "use_cases": "Technology evaluation, architecture reviews, technical reports"
            },
            "5": {
                "name": "custom",
                "title": "🛠️ Custom Workflow",
                "description": "Build your own workflow with selected agents and tools",
                "agents": "Your choice",
                "use_cases": "Specialized tasks, unique requirements"
            }
        }
        
        # Display workflow options
        console.print("\n🎯 Select a workflow type:")
        
        for key, workflow in workflows.items():
            console.print(f"\n[bold cyan]{key}. {workflow['title']}[/bold cyan]")
            console.print(f"   Description: {workflow['description']}")
            console.print(f"   Workflow: {workflow['agents']}")
            console.print(f"   Use cases: {workflow['use_cases']}")
        
        # Get user selection
        choice = Prompt.ask(
            "\nEnter your choice",
            choices=list(workflows.keys()),
            default="1"
        )
        
        return workflows[choice]["name"]
    
    def get_research_topic(self) -> str:
        """Get research topic from user with suggestions."""
        
        console.print("\n📝 Research Topic Selection")
        
        # Show example topics
        examples = [
            "Artificial intelligence in healthcare",
            "Renewable energy market trends", 
            "Blockchain technology applications",
            "Remote work productivity tools",
            "Sustainable business practices",
            "Digital transformation strategies"
        ]
        
        console.print("\n💡 Example topics:")
        for i, example in enumerate(examples, 1):
            console.print(f"  {i}. {example}")
        
        # Get user input
        topic = Prompt.ask(
            "\n🎯 Enter your research topic",
            default="Artificial intelligence in healthcare"
        )
        
        return topic
    
    def customize_workflow(self, workflow_type: str, topic: str) -> dict:
        """Allow user to customize workflow parameters."""
        
        console.print(f"\n⚙️ Workflow Customization for '{workflow_type}'")
        
        customization = {
            "workflow_type": workflow_type,
            "topic": topic,
            "custom_instructions": None,
            "focus_areas": [],
            "output_format": "comprehensive_report"
        }
        
        # Ask if user wants to customize
        if Confirm.ask("Would you like to customize this workflow?", default=False):
            
            # Custom instructions
            if Confirm.ask("Add custom instructions for the agents?", default=False):
                instructions = Prompt.ask("Enter custom instructions")
                customization["custom_instructions"] = instructions
            
            # Focus areas
            if Confirm.ask("Specify particular focus areas?", default=False):
                focus = Prompt.ask("Enter focus areas (comma-separated)")
                customization["focus_areas"] = [area.strip() for area in focus.split(",")]
            
            # Output format
            format_choices = ["comprehensive_report", "executive_summary", "bullet_points", "structured_analysis"]
            output_format = Prompt.ask(
                "Choose output format",
                choices=format_choices,
                default="comprehensive_report"
            )
            customization["output_format"] = output_format
        
        return customization
    
    def run_workflow(self, workflow_config: dict):
        """Run the configured workflow with progress tracking."""
        
        console.print(f"\n🚀 Launching {workflow_config['workflow_type']} workflow...")
        console.print(f"📋 Topic: {workflow_config['topic']}")
        
        if workflow_config.get("custom_instructions"):
            console.print(f"📝 Instructions: {workflow_config['custom_instructions']}")
        
        if workflow_config.get("focus_areas"):
            console.print(f"🎯 Focus Areas: {', '.join(workflow_config['focus_areas'])}")
        
        try:
            with WorkflowTimer("Workflow execution"):
                
                # Create crew
                console.print("\n🔧 Assembling agent team...")
                crew = self.orchestrator.create_workflow_crew(
                    workflow_type=workflow_config["workflow_type"],
                    topic=workflow_config["topic"]
                )
                
                # Show agent team
                agents_table = Table(title="Agent Team")
                agents_table.add_column("Agent", style="cyan")
                agents_table.add_column("Role", style="green") 
                agents_table.add_column("Goal", style="white")
                
                for agent in crew.agents:
                    agents_table.add_row(
                        agent.role,
                        agent.__class__.__name__,
                        agent.goal[:60] + "..." if len(agent.goal) > 60 else agent.goal
                    )
                
                console.print(agents_table)
                
                if not Confirm.ask("\nProceed with this team?", default=True):
                    console.print("Workflow cancelled by user")
                    return None
                
                # Execute workflow
                console.print("\n⚡ Executing workflow... (this may take several minutes)")
                console.print("💡 Tip: You can press Ctrl+C to interrupt if needed\n")
                
                workflow_id = f"interactive_{workflow_config['workflow_type']}_{int(time.time())}"
                
                result = self.orchestrator.execute_workflow(
                    crew=crew,
                    workflow_id=workflow_id,
                    save_results=True,
                    show_progress=True
                )
                
                return result
                
        except KeyboardInterrupt:
            console.print("\n🛑 Workflow interrupted by user")
            return None
        except Exception as e:
            console.print(f"\n[bold red]❌ Workflow execution failed:[/bold red] {e}")
            return None
    
    def display_results(self, result: dict):
        """Display workflow results in an attractive format."""
        
        if not result:
            return
        
        if result["success"]:
            console.print("\n" + "="*80)
            console.print("[bold green]🎉 Workflow Completed Successfully![/bold green]")
            console.print("="*80)
            
            # Results panel
            result_text = str(result["result"])
            
            # Truncate if too long for display
            if len(result_text) > 1000:
                display_text = result_text[:1000] + f"\n\n... [truncated, full result saved to file] ..."
            else:
                display_text = result_text
            
            console.print(Panel(
                display_text,
                title="📄 Workflow Results",
                border_style="green"
            ))
            
            # Execution summary
            summary = create_workflow_summary(result)
            console.print(summary)
            
            # Ask about next steps
            console.print("\n🎯 What would you like to do next?")
            next_actions = {
                "1": "View full results",
                "2": "Run another workflow",
                "3": "View session metrics",
                "4": "Exit"
            }
            
            for key, action in next_actions.items():
                console.print(f"  {key}. {action}")
            
            choice = Prompt.ask("Enter your choice", choices=list(next_actions.keys()), default="2")
            
            if choice == "1":
                console.print(f"\n📄 Full Results:\n{result_text}")
                Prompt.ask("\nPress Enter to continue...")
            elif choice == "3":
                self.show_session_metrics()
            elif choice == "4":
                return False  # Signal to exit
                
        else:
            console.print(f"\n[bold red]❌ Workflow Failed:[/bold red]")
            console.print(f"Error: {result.get('error', 'Unknown error')}")
        
        return True  # Continue running
    
    def show_session_metrics(self):
        """Display session performance metrics."""
        
        if not self.orchestrator.metrics:
            console.print("📊 Metrics collection is disabled")
            return
        
        metrics = self.orchestrator.metrics.get_summary()
        
        # Overview metrics
        overview_table = Table(title="📊 Session Metrics")
        overview_table.add_column("Metric", style="cyan")
        overview_table.add_column("Value", style="bold green")
        
        overview = metrics["overview"]
        overview_table.add_row("Total Workflows", str(overview["total_workflows"]))
        overview_table.add_row("Successful", str(overview["successful_workflows"]))
        overview_table.add_row("Success Rate", f"{overview['success_rate']:.1%}")
        overview_table.add_row("Average Duration", f"{metrics['performance']['average_response_time']:.1f}s")
        
        console.print(overview_table)
        
        # Tool usage
        if metrics["usage"]["most_used_tools"]:
            console.print("\n🛠️ Most Used Tools:")
            for tool, count in metrics["usage"]["most_used_tools"]:
                console.print(f"  • {tool}: {count} times")
        
        Prompt.ask("\nPress Enter to continue...")
    
    def run(self):
        """Main interactive loop."""
        
        # Welcome
        self.welcome()
        
        # Initialize orchestrator
        if not self.initialize_orchestrator():
            return 1
        
        try:
            while True:
                console.print("\n" + "="*60)
                
                # Workflow selection
                workflow_type = self.show_workflow_menu()
                
                if workflow_type == "custom":
                    console.print("🔧 Custom workflow builder coming soon!")
                    if not Confirm.ask("Try a different workflow?", default=True):
                        break
                    continue
                
                # Get topic
                topic = self.get_research_topic()
                
                # Customize workflow
                workflow_config = self.customize_workflow(workflow_type, topic)
                
                # Confirm before running
                console.print(f"\n🎯 Ready to run {workflow_type} workflow on '{topic}'")
                
                if not Confirm.ask("Proceed?", default=True):
                    if not Confirm.ask("Try a different workflow?", default=True):
                        break
                    continue
                
                # Run workflow
                result = self.run_workflow(workflow_config)
                
                if result:
                    self.session_results.append(result)
                
                # Display results and handle next steps
                if not self.display_results(result):
                    break  # User chose to exit
                
        except KeyboardInterrupt:
            console.print("\n\n👋 Interactive session interrupted by user")
        
        finally:
            if self.orchestrator:
                console.print("\n🔄 Cleaning up...")
                self.orchestrator.close()
            
            # Session summary
            if self.session_results:
                successful = len([r for r in self.session_results if r["success"]])
                console.print(f"\n📊 Session Summary:")
                console.print(f"  Workflows run: {len(self.session_results)}")
                console.print(f"  Successful: {successful}")
                console.print(f"  Success rate: {successful/len(self.session_results):.1%}")
            
            console.print("\n👋 Thank you for using Mesh CrewAI Orchestrator!")
        
        return 0


def main():
    """Main entry point for interactive mode."""
    
    # Load environment variables
    load_dotenv()
    
    # Check required environment
    if not os.getenv("MESH_API_KEY"):
        console.print("[bold red]❌ MESH_API_KEY environment variable is required[/bold red]")
        console.print("Please set your Mesh API key and try again.")
        return 1
    
    # Run interactive builder
    builder = InteractiveWorkflowBuilder()
    return builder.run()


if __name__ == "__main__":
    sys.exit(main())