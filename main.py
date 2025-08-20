#!/usr/bin/env python3
"""CrewAI orchestrator using the professional Mesh SDK."""

import os
import sys
import logging
from pathlib import Path
from dotenv import load_dotenv

# Add new SDK path
new_sdk_path = Path(__file__).parent.parent / 'mesh_sdk_new' / 'src'
sys.path.insert(0, str(new_sdk_path))

from mesh_sdk import MeshClient, MeshSDKError
from mesh_sdk.exceptions import AuthenticationError, APIError

from crewai import Agent, Task, Crew

def setup_logging():
    """Set up logging configuration."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    return logging.getLogger(__name__)

def create_mesh_agent(role, goal, backstory, mesh_client):
    """Create a CrewAI agent with access to Mesh tools."""
    
    # Get available tools from Mesh
    try:
        tools = mesh_client.list_tools()
        tool_names = [tool.name for tool in tools[:5]]  # Limit to 5 tools for demo
        
        agent = Agent(
            role=role,
            goal=goal,
            backstory=backstory,
            verbose=True,
            allow_delegation=False,
            tools=[]  # CrewAI tools would be integrated here in a full implementation
        )
        
        # In a full implementation, you'd convert Mesh tools to CrewAI tools
        logging.info(f"Created agent '{role}' with access to {len(tools)} Mesh tools: {tool_names}")
        return agent
        
    except Exception as e:
        logging.warning(f"Failed to load Mesh tools for agent: {e}")
        # Create agent without tools
        return Agent(
            role=role,
            goal=goal,
            backstory=backstory,
            verbose=True,
            allow_delegation=False
        )

def create_research_crew(mesh_client, research_topic):
    """Create a research crew using Mesh-powered agents."""
    
    # Create research agents
    researcher = create_mesh_agent(
        role="Senior Research Analyst",
        goal=f"Conduct comprehensive research on {research_topic} using available tools",
        backstory="You are an experienced researcher with access to various information sources. "
                 "You excel at finding relevant, accurate information and can quickly identify "
                 "the most valuable sources for any topic.",
        mesh_client=mesh_client
    )
    
    analyst = create_mesh_agent(
        role="Data Analysis Expert",
        goal=f"Analyze research findings about {research_topic} to extract key insights",
        backstory="You are a skilled data analyst with expertise in processing complex information. "
                 "You can identify trends, patterns, and key insights from research data.",
        mesh_client=mesh_client
    )
    
    writer = create_mesh_agent(
        role="Content Strategy Specialist",
        goal=f"Create compelling content about {research_topic} based on research and analysis",
        backstory="You are a professional content creator who excels at synthesizing complex "
                 "information into clear, engaging content.",
        mesh_client=mesh_client
    )
    
    # Define tasks
    research_task = Task(
        description=f"""Conduct comprehensive research on: {research_topic}
        
        Your research should include:
        1. Current state and latest developments
        2. Key players and stakeholders  
        3. Trends and patterns
        4. Challenges and opportunities
        5. Future outlook and predictions
        
        Provide a detailed research report with your findings.""",
        agent=researcher,
        expected_output="A comprehensive research report with findings and key insights"
    )
    
    analysis_task = Task(
        description=f"""Analyze the research findings about {research_topic}.
        
        Your analysis should identify:
        1. Most significant trends and patterns
        2. Critical success factors
        3. Potential risks and opportunities
        4. Strategic implications
        5. Data-driven recommendations
        
        Base your analysis on the research findings.""",
        agent=analyst,
        expected_output="An analytical report with key insights and strategic recommendations"
    )
    
    writing_task = Task(
        description=f"""Create an executive summary about {research_topic}.
        
        The summary should include:
        1. Executive Overview (key findings)
        2. Analysis Insights (trends and opportunities)
        3. Strategic Recommendations
        4. Implementation Considerations
        5. Conclusion and Future Outlook
        
        Make it professional and ready for executive decision-making.""",
        agent=writer,
        expected_output="A professional executive summary ready for stakeholder review"
    )
    
    # Create crew
    crew = Crew(
        agents=[researcher, analyst, writer],
        tasks=[research_task, analysis_task, writing_task],
        verbose=True,
        process="sequential"
    )
    
    return crew

def main():
    """Main CrewAI orchestrator function using professional SDK."""
    logger = setup_logging()
    
    # Load environment variables
    load_dotenv()
    mesh_token = os.getenv("MESH_TOKEN") or os.getenv("MESH_API_KEY")
    
    if not mesh_token:
        logger.error("Please set MESH_TOKEN or MESH_API_KEY environment variable")
        return 1
    
    try:
        # Initialize the professional SDK client
        logger.info("🚀 Initializing Mesh SDK client for CrewAI orchestration...")
        with MeshClient(api_key=mesh_token) as client:
            
            # Demo CrewAI capabilities with Mesh
            logger.info("📋 Setting up CrewAI research crew with Mesh tools...")
            
            # List available resources
            agents = client.list_agents()
            tools = client.list_tools()  
            llms = client.list_llms()
            
            logger.info(f"Found {len(agents)} agents, {len(tools)} tools, {len(llms)} LLMs available for CrewAI integration")
            
            # Show available resources
            if agents:
                print("\n🤖 Available Mesh Agents for CrewAI:")
                for agent in agents[:3]:  # Show first 3
                    agent_type = agent.type.value if agent.type else "Unknown"
                    print(f"- {agent.name} ({agent_type}): {agent.description}")
                
                if len(agents) > 3:
                    print(f"  ... and {len(agents) - 3} more")
            
            if tools:
                print(f"\n🛠️ Available Mesh Tools: {len(tools)} tools available for CrewAI integration")
                for tool in tools[:5]:  # Show first 5
                    print(f"- {tool.name}: {tool.description}")
                if len(tools) > 5:
                    print(f"  ... and {len(tools) - 5} more")
            
            # Create and run a research crew
            research_topic = "AI-powered automation in healthcare"
            
            logger.info(f"\n🔧 Creating research crew for topic: '{research_topic}'")
            crew = create_research_crew(client, research_topic)
            
            print(f"\n📊 Research Crew Configuration:")
            print(f"- Agents: {len(crew.agents)}")
            print(f"- Tasks: {len(crew.tasks)}")
            print(f"- Process: {crew.process}")
            
            # Execute the crew
            logger.info("\n🚦 Starting CrewAI workflow execution...")
            print("-" * 60)
            
            result = crew.kickoff()
            
            print("\n" + "="*60)
            print("🎉 CrewAI Workflow Completed Successfully!")
            print("="*60)
            
            print(f"\n📄 Final Result:")
            print("-" * 30)
            print(result)
            
            # Test chat completions with CrewAI integration
            if llms:
                logger.info("\n💬 Testing Mesh LLM integration with CrewAI...")
                
                query = "How can CrewAI multi-agent workflows benefit from Mesh platform integration?"
                
                messages = [
                    {"role": "system", "content": "You are a helpful assistant specializing in multi-agent AI systems."},
                    {"role": "user", "content": query}
                ]
                
                print(f"\n🔍 Query: {query}")
                print("-" * 50)
                
                try:
                    response = client.chat_completions(
                        model="openai/gpt-4o",  
                        messages=messages,
                        temperature=0.3,
                        max_tokens=300
                    )
                    
                    print(f"\n💡 CrewAI Integration Insights:")
                    print(response.choices[0].message.content)
                    
                except Exception as e:
                    logger.warning(f"LLM integration test failed: {e}")
            
            print("\n" + "="*60)
            print("🎉 Mesh CrewAI Orchestrator Demo Completed!")
            print("✨ This demo showcases:")
            print("   - CrewAI multi-agent workflow creation")
            print("   - Integration with Mesh SDK resources")
            print("   - Sequential task execution with specialized agents")
            print("   - Professional logging and error handling")
            print("   - Mesh platform LLM integration")
            print("="*60)
            
            return 0
            
    except AuthenticationError as e:
        logger.error(f"🔐 Authentication failed: {e}")
        return 1
        
    except APIError as e:
        logger.error(f"🚨 API error: {e}")
        if hasattr(e, 'status_code'):
            logger.error(f"   Status code: {e.status_code}")
        return 1
        
    except MeshSDKError as e:
        logger.error(f"⚠️  SDK error: {e}")
        return 1
        
    except Exception as e:
        logger.error(f"💥 Unexpected error: {type(e).__name__}: {e}")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)