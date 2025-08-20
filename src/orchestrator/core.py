"""Core orchestrator logic for Mesh CrewAI workflows."""

import os
import logging
import time
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass, field
from pathlib import Path

from crewai import Crew, Agent, Task
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, TaskID
from rich.panel import Panel

from mesh_sdk import MeshClient
from mesh_sdk.integrations.crewai import (
    to_crewai_tools, 
    create_mesh_agent,
    create_research_crew,
    search_tools_filter,
    analysis_tools_filter,
    content_tools_filter
)
from .mesh_llm import create_mesh_llm, get_best_mesh_llm_for_task
from .utils import setup_logging, load_config, save_results
from .monitoring import MetricsCollector


@dataclass
class OrchestratorConfig:
    """Configuration for the Mesh CrewAI Orchestrator."""
    
    # API Keys
    mesh_api_key: str
    
    # LLM Settings (using Mesh SDK LLMs)
    preferred_llm_model: Optional[str] = None  # Will auto-select best available
    llm_temperature: float = 0.1
    llm_max_tokens: int = 2000
    
    # Orchestrator Settings
    max_concurrent_crews: int = 3
    default_timeout: int = 300  # 5 minutes
    enable_monitoring: bool = True
    enable_caching: bool = True
    
    # Output Settings
    output_dir: str = "outputs"
    log_level: str = "INFO"
    save_intermediate_results: bool = True
    
    # Performance Settings  
    max_tools_per_agent: int = 8
    enable_agent_memory: bool = True
    enable_crew_memory: bool = True
    
    @classmethod
    def from_env(cls) -> "OrchestratorConfig":
        """Create configuration from environment variables."""
        
        mesh_api_key = os.getenv("MESH_API_KEY")
        if not mesh_api_key:
            raise ValueError("MESH_API_KEY environment variable is required")
        
        return cls(
            mesh_api_key=mesh_api_key,
            preferred_llm_model=os.getenv("PREFERRED_LLM_MODEL"),
            max_concurrent_crews=int(os.getenv("MAX_CONCURRENT_CREWS", "3")),
            output_dir=os.getenv("OUTPUT_DIR", "outputs"),
            log_level=os.getenv("LOG_LEVEL", "INFO"),
            enable_caching=os.getenv("ENABLE_CACHING", "true").lower() == "true",
            enable_monitoring=os.getenv("ENABLE_METRICS", "true").lower() == "true"
        )


class MeshCrewOrchestrator:
    """Advanced orchestrator for CrewAI workflows using Mesh SDK."""
    
    def __init__(self, config: Optional[OrchestratorConfig] = None):
        """Initialize the orchestrator."""
        
        self.config = config or OrchestratorConfig.from_env()
        self.console = Console()
        
        # Setup logging
        self.logger = setup_logging(self.config.log_level)
        
        # Initialize Mesh client
        self.mesh_client = MeshClient(api_key=self.config.mesh_api_key)
        
        # Setup LLM
        self.llm = self._setup_llm()
        
        # Initialize tools
        self.tools = to_crewai_tools(self.mesh_client)
        
        # Setup monitoring
        self.metrics = MetricsCollector() if self.config.enable_monitoring else None
        
        # Create output directory
        Path(self.config.output_dir).mkdir(parents=True, exist_ok=True)
        
        # Active crews tracking
        self.active_crews: Dict[str, Crew] = {}
        
        self.logger.info(f"✅ Mesh CrewAI Orchestrator initialized with {len(self.tools)} tools")
    
    def _setup_llm(self):
        """Setup the LLM using Mesh SDK."""
        
        try:
            # Create Mesh LLM wrapper
            llm = create_mesh_llm(
                mesh_client=self.mesh_client,
                model_preference=self.config.preferred_llm_model,
                temperature=self.config.llm_temperature,
                max_tokens=self.config.llm_max_tokens
            )
            
            return llm
            
        except Exception as e:
            self.logger.error(f"Failed to setup Mesh LLM: {e}")
            raise ValueError(f"No LLMs available in Mesh platform: {e}")
    
    def get_available_tools(self, tool_type: Optional[str] = None) -> List[str]:
        """Get list of available tools, optionally filtered by type."""
        
        if not tool_type:
            return [tool.name for tool in self.tools]
        
        # Filter tools by type
        filtered_tools = []
        for tool in self.tools:
            tool_name_lower = tool.name.lower()
            
            if tool_type == "search" and any(kw in tool_name_lower for kw in ["search", "find", "web"]):
                filtered_tools.append(tool.name)
            elif tool_type == "analysis" and any(kw in tool_name_lower for kw in ["analyze", "data", "process"]):
                filtered_tools.append(tool.name)
            elif tool_type == "content" and any(kw in tool_name_lower for kw in ["write", "generate", "create"]):
                filtered_tools.append(tool.name)
        
        return filtered_tools
    
    def create_specialized_agent(
        self,
        agent_type: str,
        role: Optional[str] = None,
        goal: Optional[str] = None,
        backstory: Optional[str] = None,
        max_tools: Optional[int] = None
    ) -> Agent:
        """Create a specialized agent with appropriate tools."""
        
        # Default configurations for different agent types
        agent_configs = {
            "researcher": {
                "role": role or "Senior Research Analyst",
                "goal": goal or "Conduct comprehensive research on assigned topics using available tools",
                "backstory": backstory or """You are an experienced researcher with access to various 
                            information sources. You excel at finding relevant, accurate information 
                            and can quickly identify the most valuable sources for any topic.""",
                "tool_filter": search_tools_filter,
                "max_tools": max_tools or 5
            },
            "analyst": {
                "role": role or "Data Analysis Expert", 
                "goal": goal or "Analyze data and extract meaningful insights and patterns",
                "backstory": backstory or """You are a skilled data analyst with expertise in 
                            processing complex information. You can identify trends, patterns, 
                            and key insights from research data.""",
                "tool_filter": analysis_tools_filter,
                "max_tools": max_tools or 4
            },
            "writer": {
                "role": role or "Content Strategy Specialist",
                "goal": goal or "Create compelling, well-structured content based on research and analysis",
                "backstory": backstory or """You are a professional content creator who excels at 
                            synthesizing complex information into clear, engaging content. You understand 
                            how to structure information for maximum impact.""",
                "tool_filter": content_tools_filter,
                "max_tools": max_tools or 3
            },
            "qa_specialist": {
                "role": role or "Quality Assurance Specialist",
                "goal": goal or "Review and validate content for accuracy, completeness, and quality",
                "backstory": backstory or """You are a meticulous quality assurance specialist with 
                            an eye for detail. You ensure all content meets high standards for 
                            accuracy, clarity, and completeness.""",
                "tool_filter": lambda tool: True,  # QA can use any tools for verification
                "max_tools": max_tools or 6
            }
        }
        
        config = agent_configs.get(agent_type)
        if not config:
            raise ValueError(f"Unknown agent type: {agent_type}. Available: {list(agent_configs.keys())}")
        
        return create_mesh_agent(
            role=config["role"],
            goal=config["goal"], 
            backstory=config["backstory"],
            mesh_client=self.mesh_client,
            agent_filter=config["tool_filter"],
            max_tools=config["max_tools"],
            llm=self.llm
        )
    
    def create_workflow_crew(
        self,
        workflow_type: str,
        topic: str,
        custom_agents: Optional[List[Agent]] = None,
        custom_tasks: Optional[List[Task]] = None
    ) -> Crew:
        """Create a crew for a specific workflow type."""
        
        if workflow_type == "research":
            return self._create_research_workflow(topic, custom_agents, custom_tasks)
        elif workflow_type == "market_analysis":
            return self._create_market_analysis_workflow(topic, custom_agents, custom_tasks)
        elif workflow_type == "competitive_intel":
            return self._create_competitive_intel_workflow(topic, custom_agents, custom_tasks)
        elif workflow_type == "content_creation":
            return self._create_content_creation_workflow(topic, custom_agents, custom_tasks)
        elif workflow_type == "technical_analysis":
            return self._create_technical_analysis_workflow(topic, custom_agents, custom_tasks)
        else:
            raise ValueError(f"Unknown workflow type: {workflow_type}")
    
    def _create_research_workflow(self, topic: str, custom_agents: Optional[List[Agent]], custom_tasks: Optional[List[Task]]) -> Crew:
        """Create a comprehensive research workflow."""
        
        if custom_agents:
            agents = custom_agents
        else:
            # Create default research team
            researcher = self.create_specialized_agent("researcher")
            analyst = self.create_specialized_agent("analyst")  
            writer = self.create_specialized_agent("writer")
            agents = [researcher, analyst, writer]
        
        if custom_tasks:
            tasks = custom_tasks
        else:
            # Create default research tasks
            research_task = Task(
                description=f"""Conduct comprehensive research on the topic: '{topic}'.
                              
                              Your research should include:
                              1. Current state and latest developments
                              2. Key players and stakeholders
                              3. Trends and patterns
                              4. Challenges and opportunities
                              5. Future outlook and predictions
                              
                              Use all available research tools to gather high-quality information 
                              from diverse sources. Focus on accuracy and relevance.""",
                agent=agents[0],
                expected_output="A comprehensive research report with findings, sources, and key insights"
            )
            
            analysis_task = Task(
                description=f"""Analyze the research findings about '{topic}' to extract key insights.
                              
                              Your analysis should identify:
                              1. Most significant trends and patterns
                              2. Critical success factors
                              3. Potential risks and opportunities
                              4. Strategic implications
                              5. Data-driven recommendations
                              
                              Provide quantitative analysis where possible and support conclusions 
                              with evidence from the research.""",
                agent=agents[1],
                expected_output="An analytical report with key insights, trends, and strategic recommendations"
            )
            
            synthesis_task = Task(
                description=f"""Create a comprehensive executive report on '{topic}' that synthesizes 
                              the research and analysis into actionable insights.
                              
                              The report should include:
                              1. Executive Summary (key findings and recommendations)
                              2. Detailed Analysis (trends, opportunities, challenges)
                              3. Strategic Recommendations (actionable next steps)
                              4. Implementation Considerations (timeline, resources, risks)
                              5. Conclusion and Future Outlook
                              
                              The report should be professional, well-structured, and ready for 
                              executive decision-making.""",
                agent=agents[2],
                expected_output="A professional executive report ready for stakeholder review and decision-making"
            )
            
            tasks = [research_task, analysis_task, synthesis_task]
        
        return Crew(
            agents=agents,
            tasks=tasks,
            process="sequential",
            verbose=True,
            memory=self.config.enable_crew_memory,
            cache=self.config.enable_caching,
            full_output=True
        )
    
    def _create_market_analysis_workflow(self, topic: str, custom_agents: Optional[List[Agent]], custom_tasks: Optional[List[Task]]) -> Crew:
        """Create a market analysis workflow."""
        
        if custom_agents:
            agents = custom_agents
        else:
            market_researcher = create_mesh_agent(
                role="Market Research Specialist",
                goal="Conduct detailed market research and competitor analysis",
                backstory="Expert in market research with deep understanding of industry dynamics",
                mesh_client=self.mesh_client,
                agent_filter=search_tools_filter,
                max_tools=4,
                llm=self.llm
            )
            
            data_analyst = create_mesh_agent(
                role="Market Data Analyst",
                goal="Analyze market data to identify trends, patterns, and opportunities",
                backstory="Skilled in quantitative analysis with expertise in market metrics",
                mesh_client=self.mesh_client,
                agent_filter=analysis_tools_filter,
                max_tools=3,
                llm=self.llm
            )
            
            strategist = create_mesh_agent(
                role="Strategic Business Analyst",
                goal="Develop strategic recommendations based on market analysis",
                backstory="Strategic thinker with experience in business planning and market positioning",
                mesh_client=self.mesh_client,
                agent_filter=content_tools_filter,
                max_tools=2,
                llm=self.llm
            )
            
            agents = [market_researcher, data_analyst, strategist]
        
        if custom_tasks:
            tasks = custom_tasks
        else:
            market_research_task = Task(
                description=f"""Conduct comprehensive market research for: '{topic}'.
                              
                              Research should cover:
                              1. Market size, growth, and segmentation
                              2. Key competitors and market leaders
                              3. Customer demographics and behavior
                              4. Pricing strategies and models
                              5. Distribution channels and partnerships
                              6. Regulatory environment and barriers to entry""",
                agent=agents[0],
                expected_output="Detailed market research report with competitive landscape analysis"
            )
            
            data_analysis_task = Task(
                description=f"""Analyze the market research data for '{topic}' to identify:
                              
                              1. Market growth trends and projections
                              2. Competitive positioning and market share
                              3. Customer segment opportunities
                              4. Pricing optimization opportunities
                              5. Market entry strategies and timing
                              6. Risk factors and mitigation strategies""",
                agent=agents[1],
                expected_output="Quantitative market analysis with trend identification and forecasting"
            )
            
            strategy_task = Task(
                description=f"""Develop strategic recommendations for '{topic}' based on market analysis:
                              
                              1. Market entry or expansion strategy
                              2. Competitive positioning recommendations
                              3. Target customer segment prioritization
                              4. Go-to-market strategy and timeline
                              5. Investment requirements and ROI projections
                              6. Success metrics and KPIs""",
                agent=agents[2],
                expected_output="Strategic business plan with actionable recommendations and implementation roadmap"
            )
            
            tasks = [market_research_task, data_analysis_task, strategy_task]
        
        return Crew(
            agents=agents,
            tasks=tasks,
            process="sequential",
            verbose=True,
            memory=self.config.enable_crew_memory
        )
    
    def _create_competitive_intel_workflow(self, topic: str, custom_agents: Optional[List[Agent]], custom_tasks: Optional[List[Task]]) -> Crew:
        """Create a competitive intelligence workflow."""
        
        if custom_agents:
            agents = custom_agents
        else:
            intelligence_analyst = create_mesh_agent(
                role="Competitive Intelligence Analyst",
                goal="Gather comprehensive competitive intelligence and analyze competitor strategies",
                backstory="Expert in competitive analysis with deep understanding of market dynamics and competitor behavior",
                mesh_client=self.mesh_client,
                agent_filter=search_tools_filter,
                max_tools=5,
                llm=self.llm
            )
            
            research_specialist = create_mesh_agent(
                role="Strategic Research Specialist",
                goal="Conduct in-depth research on competitors and industry trends",
                backstory="Skilled researcher specializing in competitive landscapes and strategic positioning",
                mesh_client=self.mesh_client,
                agent_filter=search_tools_filter,
                max_tools=4,
                llm=self.llm
            )
            
            intelligence_reporter = create_mesh_agent(
                role="Intelligence Report Specialist",
                goal="Create comprehensive competitive intelligence reports with actionable insights",
                backstory="Expert in synthesizing competitive data into strategic recommendations",
                mesh_client=self.mesh_client,
                agent_filter=content_tools_filter,
                max_tools=3,
                llm=self.llm
            )
            
            agents = [intelligence_analyst, research_specialist, intelligence_reporter]
        
        if custom_tasks:
            tasks = custom_tasks
        else:
            competitor_analysis_task = Task(
                description=f"""Conduct comprehensive competitive intelligence analysis for: '{topic}'.
                              
                              Focus on:
                              1. Identify key competitors and their market positions
                              2. Analyze competitor strategies, strengths, and weaknesses
                              3. Evaluate competitor products, services, and pricing
                              4. Assess competitor marketing and customer acquisition strategies
                              5. Identify potential threats and competitive advantages
                              6. Monitor recent competitor activities and announcements""",
                agent=agents[0],
                expected_output="Detailed competitive intelligence analysis with competitor profiles and strategic insights"
            )
            
            market_research_task = Task(
                description=f"""Research market dynamics and industry trends related to '{topic}':
                              
                              1. Industry growth trends and market opportunities
                              2. Emerging technologies and innovations
                              3. Regulatory changes and industry standards
                              4. Customer preferences and behavior shifts
                              5. Partnership and acquisition activities
                              6. Funding and investment patterns in the space""",
                agent=agents[1],
                expected_output="Strategic market research report with trend analysis and opportunity identification"
            )
            
            intelligence_report_task = Task(
                description=f"""Create a comprehensive competitive intelligence report for '{topic}':
                              
                              The report should include:
                              1. Executive Summary (key competitive threats and opportunities)
                              2. Competitive Landscape Overview (market map and positioning)
                              3. Detailed Competitor Profiles (strategies, capabilities, performance)
                              4. Market Trends and Dynamics (industry shifts and emerging patterns)
                              5. Strategic Recommendations (defensive and offensive strategies)
                              6. Action Plan (immediate steps and long-term positioning)
                              
                              Ensure the report is actionable and focused on strategic decision-making.""",
                agent=agents[2],
                expected_output="Professional competitive intelligence report with strategic recommendations and action plan"
            )
            
            tasks = [competitor_analysis_task, market_research_task, intelligence_report_task]
        
        return Crew(
            agents=agents,
            tasks=tasks,
            process="sequential",
            verbose=True,
            memory=self.config.enable_crew_memory,
            cache=self.config.enable_caching,
            full_output=True
        )
    
    def _create_content_creation_workflow(self, topic: str, custom_agents: Optional[List[Agent]], custom_tasks: Optional[List[Task]]) -> Crew:
        """Create a content creation workflow."""
        
        if custom_agents:
            agents = custom_agents
        else:
            content_researcher = create_mesh_agent(
                role="Content Research Specialist",
                goal="Research and gather comprehensive information for content creation",
                backstory="Expert researcher who specializes in gathering relevant, accurate information for content development",
                mesh_client=self.mesh_client,
                agent_filter=search_tools_filter,
                max_tools=5,
                llm=self.llm
            )
            
            content_writer = create_mesh_agent(
                role="Senior Content Writer",
                goal="Create engaging, well-structured content based on research findings",
                backstory="Professional writer with expertise in creating compelling content across various formats and audiences",
                mesh_client=self.mesh_client,
                agent_filter=content_tools_filter,
                max_tools=4,
                llm=self.llm
            )
            
            content_editor = create_mesh_agent(
                role="Content Editor",
                goal="Review, edit, and enhance content for quality, clarity, and engagement",
                backstory="Experienced editor who ensures content meets high standards for accuracy, readability, and impact",
                mesh_client=self.mesh_client,
                agent_filter=content_tools_filter,
                max_tools=3,
                llm=self.llm
            )
            
            content_reviewer = create_mesh_agent(
                role="Content Quality Reviewer",
                goal="Perform final quality assurance and ensure content meets objectives",
                backstory="Quality specialist who validates content against requirements and brand standards",
                mesh_client=self.mesh_client,
                agent_filter=lambda tool: True,  # Can use any tools for comprehensive review
                max_tools=6,
                llm=self.llm
            )
            
            agents = [content_researcher, content_writer, content_editor, content_reviewer]
        
        if custom_tasks:
            tasks = custom_tasks
        else:
            research_task = Task(
                description=f"""Conduct comprehensive research for content creation on: '{topic}'.
                              
                              Research should include:
                              1. Current trends and latest developments in the topic area
                              2. Target audience interests and pain points
                              3. Competitor content analysis and gap identification
                              4. Key facts, statistics, and supporting evidence
                              5. Expert opinions and authoritative sources
                              6. Relevant case studies and examples
                              7. Content format recommendations and best practices
                              
                              Ensure all information is accurate, current, and from credible sources.""",
                agent=agents[0],
                expected_output="Comprehensive research brief with verified information, sources, and content recommendations"
            )
            
            writing_task = Task(
                description=f"""Create high-quality content on '{topic}' using the research findings.
                              
                              Content requirements:
                              1. Engaging introduction that hooks the reader
                              2. Well-structured body with clear sections and flow
                              3. Use of compelling headlines and subheadings
                              4. Integration of research data, statistics, and examples
                              5. Clear value proposition and actionable insights
                              6. Strong conclusion with key takeaways
                              7. SEO optimization with relevant keywords
                              8. Call-to-action where appropriate
                              
                              Write in a professional yet engaging tone suitable for the target audience.""",
                agent=agents[1],
                expected_output="Professional, engaging content piece that effectively communicates the topic with clear structure and value"
            )
            
            editing_task = Task(
                description=f"""Edit and enhance the content on '{topic}' for maximum impact.
                              
                              Editing focus areas:
                              1. Clarity and readability improvements
                              2. Grammar, spelling, and style corrections
                              3. Flow and logical structure optimization
                              4. Fact-checking and accuracy verification
                              5. Tone and voice consistency
                              6. Engagement and persuasiveness enhancement
                              7. Length optimization for format
                              8. Visual content recommendations (headers, bullets, etc.)
                              
                              Ensure the content is polished and professional.""",
                agent=agents[2],
                expected_output="Professionally edited content with improved clarity, engagement, and structural flow"
            )
            
            review_task = Task(
                description=f"""Perform final quality review of the content on '{topic}'.
                              
                              Review checklist:
                              1. Content accuracy and factual verification
                              2. Alignment with objectives and target audience
                              3. Brand voice and messaging consistency
                              4. Completeness and coverage of key points
                              5. Quality of sources and citations
                              6. Readability and user experience
                              7. SEO optimization and keyword usage
                              8. Final recommendations for improvement
                              
                              Provide a quality score and final approval or revision recommendations.""",
                agent=agents[3],
                expected_output="Final quality assessment with approval status and any recommended improvements"
            )
            
            tasks = [research_task, writing_task, editing_task, review_task]
        
        return Crew(
            agents=agents,
            tasks=tasks,
            process="sequential",
            verbose=True,
            memory=self.config.enable_crew_memory,
            cache=self.config.enable_caching,
            full_output=True
        )
    
    def _create_technical_analysis_workflow(self, topic: str, custom_agents: Optional[List[Agent]], custom_tasks: Optional[List[Task]]) -> Crew:
        """Create a technical analysis workflow."""
        
        if custom_agents:
            agents = custom_agents
        else:
            technical_researcher = create_mesh_agent(
                role="Technical Research Specialist",
                goal="Conduct deep technical research and analysis on complex technical topics",
                backstory="Expert technical researcher with strong background in technology evaluation and analysis",
                mesh_client=self.mesh_client,
                agent_filter=search_tools_filter,
                max_tools=5,
                llm=self.llm
            )
            
            systems_analyst = create_mesh_agent(
                role="Systems Architecture Analyst",
                goal="Analyze technical systems, architectures, and implementation approaches",
                backstory="Senior systems analyst with expertise in evaluating technical architectures and solutions",
                mesh_client=self.mesh_client,
                agent_filter=analysis_tools_filter,
                max_tools=4,
                llm=self.llm
            )
            
            documentation_specialist = create_mesh_agent(
                role="Technical Documentation Specialist",
                goal="Create comprehensive technical documentation and reports",
                backstory="Technical writing expert who specializes in making complex technical information accessible",
                mesh_client=self.mesh_client,
                agent_filter=content_tools_filter,
                max_tools=3,
                llm=self.llm
            )
            
            agents = [technical_researcher, systems_analyst, documentation_specialist]
        
        if custom_tasks:
            tasks = custom_tasks
        else:
            technical_research_task = Task(
                description=f"""Conduct comprehensive technical research on: '{topic}'.
                              
                              Research focus areas:
                              1. Technical specifications and capabilities
                              2. Architecture patterns and design principles
                              3. Performance characteristics and benchmarks
                              4. Security considerations and best practices
                              5. Scalability and reliability factors
                              6. Integration capabilities and compatibility
                              7. Implementation requirements and dependencies
                              8. Cost and resource implications
                              9. Industry standards and compliance requirements
                              10. Future roadmap and evolution trends
                              
                              Ensure technical accuracy and include relevant documentation.""",
                agent=agents[0],
                expected_output="Detailed technical research report with specifications, capabilities, and implementation considerations"
            )
            
            systems_analysis_task = Task(
                description=f"""Perform systems analysis of '{topic}' based on the technical research:
                              
                              Analysis should cover:
                              1. Architecture evaluation and design assessment
                              2. Performance analysis and optimization opportunities
                              3. Scalability patterns and limitations
                              4. Security architecture and vulnerability assessment
                              5. Integration points and API analysis
                              6. Data flow and processing patterns
                              7. Infrastructure requirements and sizing
                              8. Monitoring and observability considerations
                              9. Risk assessment and mitigation strategies
                              10. Comparative analysis with alternatives
                              
                              Provide technical insights and recommendations.""",
                agent=agents[1],
                expected_output="Systems analysis report with architecture evaluation, performance insights, and technical recommendations"
            )
            
            documentation_task = Task(
                description=f"""Create comprehensive technical documentation for '{topic}':
                              
                              Documentation should include:
                              1. Executive Summary (non-technical overview)
                              2. Technical Overview (architecture and components)
                              3. Detailed Technical Analysis (deep-dive into capabilities)
                              4. Implementation Guide (setup and configuration)
                              5. Best Practices and Recommendations
                              6. Performance and Scaling Considerations
                              7. Security and Compliance Guidelines
                              8. Troubleshooting and Maintenance
                              9. Future Considerations and Roadmap
                              10. Appendices (references, tools, resources)
                              
                              Make technical content accessible to both technical and business stakeholders.""",
                agent=agents[2],
                expected_output="Professional technical documentation with implementation guidance and strategic recommendations"
            )
            
            tasks = [technical_research_task, systems_analysis_task, documentation_task]
        
        return Crew(
            agents=agents,
            tasks=tasks,
            process="sequential",
            verbose=True,
            memory=self.config.enable_crew_memory,
            cache=self.config.enable_caching,
            full_output=True
        )
    
    def execute_workflow(
        self,
        crew: Crew,
        workflow_id: Optional[str] = None,
        save_results: bool = True,
        show_progress: bool = True
    ) -> Dict[str, Any]:
        """Execute a CrewAI workflow with monitoring and error handling."""
        
        workflow_id = workflow_id or f"workflow_{int(time.time())}"
        self.active_crews[workflow_id] = crew
        
        start_time = time.time()
        
        if self.metrics:
            self.metrics.start_workflow(workflow_id)
        
        try:
            if show_progress:
                with Progress() as progress:
                    task_id = progress.add_task(f"[cyan]Executing workflow: {workflow_id}", total=100)
                    
                    # Start workflow execution
                    progress.update(task_id, advance=10)
                    result = crew.kickoff()
                    progress.update(task_id, completed=100)
            else:
                result = crew.kickoff()
            
            execution_time = time.time() - start_time
            
            workflow_result = {
                "workflow_id": workflow_id,
                "success": True,
                "result": result,
                "execution_time": execution_time,
                "timestamp": time.time(),
                "agents_used": [agent.role for agent in crew.agents],
                "tasks_completed": len(crew.tasks)
            }
            
            if self.metrics:
                self.metrics.complete_workflow(workflow_id, success=True, duration=execution_time)
            
            if save_results:
                self._save_workflow_results(workflow_result)
            
            self.console.print(
                Panel(
                    f"[green]✅ Workflow '{workflow_id}' completed successfully![/green]\n"
                    f"[blue]Execution time:[/blue] {execution_time:.2f}s\n"
                    f"[blue]Agents used:[/blue] {len(crew.agents)}\n"
                    f"[blue]Tasks completed:[/blue] {len(crew.tasks)}",
                    title="Workflow Complete",
                    border_style="green"
                )
            )
            
            return workflow_result
            
        except Exception as e:
            execution_time = time.time() - start_time
            
            error_result = {
                "workflow_id": workflow_id,
                "success": False,
                "error": str(e),
                "execution_time": execution_time,
                "timestamp": time.time(),
                "agents_used": [agent.role for agent in crew.agents],
                "tasks_attempted": len(crew.tasks)
            }
            
            if self.metrics:
                self.metrics.complete_workflow(workflow_id, success=False, duration=execution_time)
            
            self.console.print(
                Panel(
                    f"[red]❌ Workflow '{workflow_id}' failed![/red]\n"
                    f"[red]Error:[/red] {str(e)}\n"
                    f"[blue]Execution time:[/blue] {execution_time:.2f}s",
                    title="Workflow Failed",
                    border_style="red"
                )
            )
            
            self.logger.error(f"Workflow {workflow_id} failed: {e}")
            
            return error_result
            
        finally:
            if workflow_id in self.active_crews:
                del self.active_crews[workflow_id]
    
    def _save_workflow_results(self, result: Dict[str, Any]) -> None:
        """Save workflow results to file."""
        
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        filename = f"{result['workflow_id']}_{timestamp}.json"
        filepath = Path(self.config.output_dir) / filename
        
        save_results(result, str(filepath))
        self.logger.info(f"Results saved to: {filepath}")
    
    def get_status(self) -> Dict[str, Any]:
        """Get current orchestrator status."""
        
        # Get available Mesh LLMs
        available_llms = []
        try:
            mesh_llms = self.mesh_client.list_llms()
            available_llms = [{"id": llm.id, "name": llm.name} for llm in mesh_llms]
        except Exception as e:
            self.logger.warning(f"Could not fetch available LLMs: {e}")
        
        return {
            "active_crews": len(self.active_crews),
            "available_tools": len(self.tools),
            "current_llm": getattr(self.llm, "model_name", "Unknown"),
            "current_llm_id": getattr(self.llm, "model_id", "Unknown"),
            "available_llms": available_llms,
            "monitoring_enabled": self.config.enable_monitoring,
            "metrics": self.metrics.get_summary() if self.metrics else None
        }
    
    def close(self) -> None:
        """Cleanup resources."""
        
        # Stop any active crews (in a real implementation)
        self.active_crews.clear()
        
        # Close Mesh client
        self.mesh_client.close()
        
        self.logger.info("🔄 Mesh CrewAI Orchestrator closed")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()