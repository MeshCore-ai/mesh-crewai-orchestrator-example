#!/usr/bin/env python3
"""Main entry point for Mesh CrewAI Orchestrator."""

import os
import sys
import argparse
import time
from pathlib import Path
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt, Confirm

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from orchestrator import MeshCrewOrchestrator, OrchestratorConfig
from orchestrator.utils import validate_environment, WorkflowTimer, create_workflow_summary

console = Console()


def print_banner():
    """Print application banner."""
    
    banner = """
   ___    ____   __  ___              __       ______                    ___    ____
  / _ |  /  _/  /  |/  /__  ___ __ / /    ___/ ____/______ _    _____  / _ |  /  _/
 / __ | _/ /   / /|_/ // _ \/__ (_-</ _ \ / __// /__ / __// _ \ | |/| / / __ | _/ /  
/_/ |_|/___/  /_/  /_/ \___/  /_//_//_/ \___/\___//_/   \___/  |____|_|/_/ |_|/___/  

🤖 Mesh CrewAI Orchestrator - Multi-Agent AI Workflows
"""
    
    console.print(Panel(banner, border_style="cyan", padding=(1, 2)))


def validate_setup() -> bool:
    """Validate environment setup."""
    
    console.print("🔍 Validating environment setup...")
    
    validation = validate_environment()
    
    table = Table(title="Environment Validation")
    table.add_column("Component", style="cyan")
    table.add_column("Status", style="bold")
    table.add_column("Details")
    
    all_valid = True
    
    # Mesh API Key
    if validation["mesh_api_key"]:
        table.add_row("Mesh API Key", "✅ Valid", "Found in environment")
    else:
        table.add_row("Mesh API Key", "❌ Missing", "Set MESH_API_KEY environment variable")
        all_valid = False
    
    # CrewAI
    if validation["crewai_available"]:
        table.add_row("CrewAI", "✅ Available", "Package installed")
    else:
        table.add_row("CrewAI", "❌ Missing", "Run: pip install crewai")
        all_valid = False
    
    # Mesh SDK
    if validation["mesh_sdk_available"]:
        table.add_row("Mesh SDK", "✅ Available", "Package installed")
    else:
        table.add_row("Mesh SDK", "❌ Missing", "Install ai-mesh-sdk")
        all_valid = False
    
    # Output Directory
    if validation["output_dir_writable"]:
        table.add_row("Output Directory", "✅ Writable", "Ready for results")
    else:
        table.add_row("Output Directory", "⚠️ Issue", "Check permissions")
    
    console.print(table)
    
    if not all_valid:
        console.print("\n[red]❌ Setup validation failed. Please fix the issues above.[/red]")
    else:
        console.print("\n[green]✅ All components validated successfully![/green]")
    
    return all_valid


def run_workflow(args):
    """Run a specific workflow."""
    
    try:
        # Initialize orchestrator
        console.print(f"🚀 Initializing Mesh CrewAI Orchestrator...")
        
        with MeshCrewOrchestrator() as orchestrator:
            
            # Show status
            if args.verbose:
                status = orchestrator.get_status()
                
                status_table = Table(title="Orchestrator Status")
                status_table.add_column("Metric", style="cyan")
                status_table.add_column("Value", style="bold green")
                
                status_table.add_row("Available Tools", str(status["available_tools"]))
                status_table.add_row("Current LLM", status["current_llm"])
                status_table.add_row("Available LLMs", str(len(status["available_llms"])))
                status_table.add_row("Active Crews", str(status["active_crews"]))
                status_table.add_row("Monitoring", "Enabled" if status["monitoring_enabled"] else "Disabled")
                
                console.print(status_table)
            
            # Create workflow crew
            console.print(f"\n🔧 Creating {args.workflow} workflow for topic: '{args.topic}'")
            
            with WorkflowTimer(f"{args.workflow} workflow"):
                crew = orchestrator.create_workflow_crew(
                    workflow_type=args.workflow,
                    topic=args.topic
                )
                
                # Execute workflow
                result = orchestrator.execute_workflow(
                    crew=crew,
                    workflow_id=f"{args.workflow}_{int(time.time())}",
                    save_results=True,
                    show_progress=not args.quiet
                )
            
            # Display results
            if result["success"]:
                console.print("\n" + "="*80)
                console.print(f"[bold green]🎉 Workflow completed successfully![/bold green]")
                console.print("="*80)
                
                if not args.quiet:
                    console.print(f"\n[bold]📄 Final Result:[/bold]")
                    console.print(Panel(str(result["result"])[:500] + "..." if len(str(result["result"])) > 500 else str(result["result"])))
                
                # Show summary
                summary = create_workflow_summary(result)
                console.print(summary)
                
                if args.verbose and orchestrator.metrics:
                    metrics = orchestrator.metrics.get_summary()
                    console.print(f"\n📊 Session Metrics:")
                    console.print(f"  Total workflows: {metrics['overview']['total_workflows']}")
                    console.print(f"  Success rate: {metrics['overview']['success_rate']:.1%}")
                    console.print(f"  Average duration: {metrics['performance']['average_response_time']:.1f}s")
            
            else:
                console.print(f"\n[bold red]❌ Workflow failed:[/bold red] {result.get('error', 'Unknown error')}")
                return 1
            
            return 0
            
    except KeyboardInterrupt:
        console.print("\n🛑 Workflow interrupted by user")
        return 130
    except Exception as e:
        console.print(f"\n[bold red]💥 Unexpected error:[/bold red] {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


def list_capabilities(args):
    """List available workflows and tools."""
    
    try:
        with MeshCrewOrchestrator() as orchestrator:
            
            # Available workflows
            workflows_table = Table(title="Available Workflows")
            workflows_table.add_column("Workflow", style="cyan")
            workflows_table.add_column("Description", style="white")
            workflows_table.add_column("Agents", style="green")
            
            workflows = [
                ("research", "Comprehensive topic research and analysis", "Researcher, Analyst, Writer"),
                ("market_analysis", "Market research and competitive analysis", "Market Researcher, Data Analyst, Strategist"),
                ("competitive_intel", "Competitive intelligence gathering", "Intelligence Analyst, Research Specialist, Reporter"),
                ("content_creation", "Multi-stage content development", "Researcher, Writer, Editor, Reviewer"),
                ("technical_analysis", "Technical deep-dive analysis", "Technical Researcher, Systems Analyst, Documentation Specialist")
            ]
            
            for workflow, desc, agents in workflows:
                workflows_table.add_row(workflow, desc, agents)
            
            console.print(workflows_table)
            
            # Show available tools
            if args.verbose:
                console.print(f"\n🛠️ Available Mesh Tools:")
                
                tools_by_type = {
                    "search": orchestrator.get_available_tools("search"),
                    "analysis": orchestrator.get_available_tools("analysis"), 
                    "content": orchestrator.get_available_tools("content"),
                    "all": orchestrator.get_available_tools()
                }
                
                for tool_type, tools in tools_by_type.items():
                    if tool_type != "all":
                        console.print(f"\n  {tool_type.title()} Tools ({len(tools)}):")
                        for tool in tools[:5]:  # Show first 5
                            console.print(f"    • {tool}")
                        if len(tools) > 5:
                            console.print(f"    ... and {len(tools) - 5} more")
                
                console.print(f"\n  Total Available Tools: {len(tools_by_type['all'])}")
            
            # Show LLM status
            status = orchestrator.get_status()
            console.print(f"\n🧠 LLM Status:")
            console.print(f"  Current Model: {status['current_llm']}")
            console.print(f"  Available Models: {len(status['available_llms'])}")
            
            if args.verbose and status['available_llms']:
                console.print("  Models:")
                for llm in status['available_llms']:
                    console.print(f"    • {llm['name']} ({llm['id']})")
            
            return 0
            
    except Exception as e:
        console.print(f"[bold red]Error listing capabilities:[/bold red] {e}")
        return 1


def monitor_performance(args):
    """Monitor orchestrator performance."""
    
    try:
        with MeshCrewOrchestrator() as orchestrator:
            
            if not orchestrator.metrics:
                console.print("[red]❌ Monitoring is disabled[/red]")
                return 1
            
            console.print("📊 Performance Monitoring Dashboard")
            console.print("Press Ctrl+C to exit\n")
            
            while True:
                # Clear screen
                os.system('clear' if os.name == 'posix' else 'cls')
                
                # Get metrics
                metrics = orchestrator.metrics.get_summary()
                
                # Overview table
                overview_table = Table(title="Workflow Overview")
                overview_table.add_column("Metric", style="cyan")
                overview_table.add_column("Value", style="bold green")
                
                overview = metrics["overview"]
                overview_table.add_row("Total Workflows", str(overview["total_workflows"]))
                overview_table.add_row("Successful", str(overview["successful_workflows"]))
                overview_table.add_row("Failed", str(overview["failed_workflows"]))
                overview_table.add_row("Success Rate", f"{overview['success_rate']:.1%}")
                overview_table.add_row("Active", str(overview["active_workflows"]))
                overview_table.add_row("Peak Concurrent", str(overview["peak_concurrent"]))
                
                console.print(overview_table)
                
                # Performance table
                perf_table = Table(title="Performance Metrics")
                perf_table.add_column("Metric", style="cyan")
                perf_table.add_column("Value", style="bold yellow")
                
                performance = metrics["performance"]
                perf_table.add_row("Avg Response Time", f"{performance['average_response_time']:.2f}s")
                perf_table.add_row("P95 Response Time", f"{performance['p95_response_time']:.2f}s")
                perf_table.add_row("P99 Response Time", f"{performance['p99_response_time']:.2f}s")
                perf_table.add_row("Throughput", f"{performance['throughput']:.2f}/min")
                
                console.print(perf_table)
                
                # Usage stats
                if metrics["usage"]["most_used_agents"]:
                    console.print("\n🤖 Most Used Agents:")
                    for agent, count in metrics["usage"]["most_used_agents"]:
                        console.print(f"  • {agent}: {count} times")
                
                if metrics["usage"]["most_used_tools"]:
                    console.print("\n🛠️ Most Used Tools:")
                    for tool, count in metrics["usage"]["most_used_tools"]:
                        console.print(f"  • {tool}: {count} times")
                
                console.print(f"\n🕒 Last updated: {time.strftime('%H:%M:%S')}")
                console.print("Press Ctrl+C to exit")
                
                time.sleep(args.interval)
                
    except KeyboardInterrupt:
        console.print("\n👋 Monitoring stopped")
        return 0
    except Exception as e:
        console.print(f"[bold red]Monitoring error:[/bold red] {e}")
        return 1


def main():
    """Main entry point."""
    
    # Load environment variables
    load_dotenv()
    
    # Print banner
    print_banner()
    
    # Argument parsing
    parser = argparse.ArgumentParser(
        description="Mesh CrewAI Orchestrator - Multi-Agent AI Workflows",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Run workflow command
    run_parser = subparsers.add_parser("run", help="Run a workflow")
    run_parser.add_argument("workflow", choices=["research", "market_analysis", "competitive_intel", "content_creation", "technical_analysis"], help="Workflow type")
    run_parser.add_argument("topic", help="Research topic or subject")
    run_parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    run_parser.add_argument("--quiet", "-q", action="store_true", help="Minimal output")
    
    # List capabilities command
    list_parser = subparsers.add_parser("list", help="List available workflows and tools")
    list_parser.add_argument("--verbose", "-v", action="store_true", help="Show detailed information")
    
    # Monitor performance command
    monitor_parser = subparsers.add_parser("monitor", help="Monitor performance metrics")
    monitor_parser.add_argument("--interval", "-i", type=int, default=5, help="Update interval in seconds")
    
    # Validate command
    validate_parser = subparsers.add_parser("validate", help="Validate environment setup")
    
    # Parse arguments
    args = parser.parse_args()
    
    # Handle no command
    if not args.command:
        parser.print_help()
        return 0
    
    # Validate setup (except for validate command)
    if args.command != "validate":
        if not validate_setup():
            return 1
    
    # Route to appropriate handler
    try:
        if args.command == "run":
            return run_workflow(args)
        elif args.command == "list":
            return list_capabilities(args)
        elif args.command == "monitor":
            return monitor_performance(args)
        elif args.command == "validate":
            return 0 if validate_setup() else 1
        else:
            parser.print_help()
            return 0
            
    except Exception as e:
        console.print(f"[bold red]💥 Fatal error:[/bold red] {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())