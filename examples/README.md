# Mesh CrewAI Orchestrator Examples

This directory contains comprehensive examples demonstrating how to use the Mesh CrewAI Orchestrator for various types of multi-agent AI workflows.

## 📋 Prerequisites

Before running any examples, ensure you have:

1. **Mesh API Key**: Set your `MESH_API_KEY` environment variable
2. **Dependencies**: Install required packages (see main project README)
3. **Environment Setup**: Copy `.env.example` to `.env` and configure

```bash
# Set your API key
export MESH_API_KEY="your_mesh_api_key_here"

# Or create a .env file in the project root
echo "MESH_API_KEY=your_mesh_api_key_here" > ../.env
```

## 🚀 Quick Start

### 1. Interactive All-Workflows Example
**Best for first-time users**

```bash
python examples/all_workflows_example.py
```

This interactive example lets you:
- Choose from all 5 workflow types
- Select from suggested topics or enter custom ones
- See the complete workflow execution process
- View detailed results and metrics

### 2. Specific Workflow Examples

#### Research Workflow
```bash
python examples/research_example.py
```
Demonstrates comprehensive research and analysis on topics like:
- AI in healthcare
- Renewable energy trends
- Remote work tools

#### Market Analysis Workflow
```bash
python examples/market_analysis_example.py
```
Shows market research and competitive analysis for:
- Electric vehicle infrastructure
- SaaS platforms
- Cybersecurity solutions

## 📁 Files Overview

### Configuration Files

- **`example_config.yaml`** - Complete configuration template
  - LLM settings and preferences
  - Workflow configurations
  - Performance tuning options
  - Environment variable examples

### Workflow Examples

- **`all_workflows_example.py`** - Interactive demo of all workflow types
- **`research_example.py`** - Focused research workflow demonstration
- **`market_analysis_example.py`** - Market analysis workflow example

## 🔧 Available Workflow Types

### 1. 📚 Research Workflow
**Purpose**: Comprehensive research and analysis
**Agents**: Researcher → Analyst → Writer
**Use Cases**: 
- Academic research
- Industry analysis
- Technology evaluation

**Example Topics**:
- "Artificial intelligence in healthcare"
- "Renewable energy market trends 2024" 
- "Remote work productivity tools"

### 2. 📊 Market Analysis Workflow
**Purpose**: Market research and competitive intelligence
**Agents**: Market Researcher → Data Analyst → Strategist
**Use Cases**:
- Market entry strategies
- Competitive positioning
- Investment research

**Example Topics**:
- "Electric vehicle charging infrastructure market"
- "SaaS customer relationship management platforms"
- "Cloud-based cybersecurity solutions"

### 3. 🕵️ Competitive Intelligence Workflow
**Purpose**: Deep competitive analysis and strategic insights
**Agents**: Intelligence Analyst → Research Specialist → Intelligence Reporter
**Use Cases**:
- Competitor monitoring
- Strategic planning
- Market positioning

**Example Topics**:
- "Cloud storage provider comparison"
- "E-commerce platform competitive analysis"
- "AI tool marketplace intelligence"

### 4. ✍️ Content Creation Workflow
**Purpose**: Multi-stage content development with quality review
**Agents**: Researcher → Writer → Editor → Reviewer
**Use Cases**:
- Blog posts and articles
- Whitepapers and reports
- Technical documentation

**Example Topics**:
- "Technical blog post on API security"
- "Whitepaper on digital transformation"
- "Product documentation and user guides"

### 5. 🔬 Technical Analysis Workflow
**Purpose**: Deep technical investigation and documentation
**Agents**: Technical Researcher → Systems Analyst → Documentation Specialist
**Use Cases**:
- Technology evaluation
- Architecture reviews
- Technical reports

**Example Topics**:
- "Kubernetes architecture evaluation"
- "Database performance optimization strategies"
- "API gateway technology assessment"

## 🎯 Running Examples

### Basic Usage
```bash
# Run any example script
python examples/<example_name>.py

# Example with environment variable
MESH_API_KEY=your_key python examples/research_example.py
```

### Command Line Interface
```bash
# Use the main CLI for production workflows
python main.py run research "AI in healthcare" --verbose

# List all available capabilities
python main.py list --verbose

# Monitor performance
python main.py monitor

# Validate setup
python main.py validate
```

### Interactive Mode
```bash
# Launch interactive workflow builder
python interactive.py
```

## 🔍 What to Expect

### Workflow Execution Process
1. **Initialization**: Orchestrator connects to Mesh platform
2. **Team Assembly**: Agents are created with specialized tools
3. **Task Execution**: Sequential task execution with progress tracking
4. **Results Generation**: Comprehensive output with metrics
5. **File Saving**: Results saved to `outputs/` directory

### Sample Output Structure
```
🎯 Workflow Summary: research_example_1703123456
==================================================
Status: ✅ SUCCESS
Duration: 2m 34s
Agents: 3 (Senior Research Analyst, Data Analysis Expert, Content Strategy Specialist)
Result: 2,847 characters generated

📄 Final Result:
[Comprehensive research report with findings, analysis, and recommendations...]

📊 Session Metrics:
  Total workflows: 1
  Success rate: 100.0%
  Average duration: 154.2s
```

## ⚙️ Customization

### Custom Configuration
1. Copy `example_config.yaml` to your own config file
2. Modify settings as needed
3. Load with: `orchestrator = MeshCrewOrchestrator(config=your_config)`

### Custom Agents
```python
# Create custom agents
custom_researcher = orchestrator.create_specialized_agent(
    agent_type="researcher",
    role="AI Research Specialist",
    goal="Focus specifically on AI and machine learning research",
    max_tools=6
)

# Use in workflow
crew = orchestrator.create_workflow_crew(
    workflow_type="research",
    topic="Machine learning in finance",
    custom_agents=[custom_researcher, analyst, writer]
)
```

### Custom Tasks
```python
from crewai import Task

custom_task = Task(
    description="Analyze the technical feasibility of implementing AI solutions",
    agent=technical_agent,
    expected_output="Technical feasibility report with implementation recommendations"
)

crew = orchestrator.create_workflow_crew(
    workflow_type="technical_analysis",
    topic="AI implementation",
    custom_tasks=[custom_task]
)
```

## 🐛 Troubleshooting

### Common Issues

1. **Missing API Key**
   ```bash
   ❌ Error: MESH_API_KEY environment variable is required
   ```
   **Solution**: Set your Mesh API key in environment variables

2. **Import Errors**
   ```bash
   ModuleNotFoundError: No module named 'orchestrator'
   ```
   **Solution**: Run from project root or ensure Python path is correct

3. **Workflow Failures**
   ```bash
   ❌ Workflow failed: No LLMs available
   ```
   **Solution**: Check Mesh platform connectivity and LLM availability

### Debug Mode
```bash
# Run with debug logging
LOG_LEVEL=DEBUG python examples/research_example.py

# Enable verbose output
python main.py run research "Topic" --verbose
```

### Validation
```bash
# Check environment setup
python main.py validate

# Test connection
python -c "from orchestrator import MeshCrewOrchestrator; print('✅ Connection OK')"
```

## 📚 Next Steps

1. **Try the Examples**: Start with `all_workflows_example.py`
2. **Customize Workflows**: Modify agents and tasks for your use cases
3. **Production Deployment**: Use the CLI for automated workflows
4. **Monitor Performance**: Use the monitoring dashboard for insights
5. **Scale Up**: Run multiple concurrent workflows with different topics

## 🤝 Support

- **Documentation**: See main project README for detailed setup
- **Issues**: Report problems via GitHub issues
- **Examples**: Additional examples in the main documentation

Happy orchestrating! 🚀