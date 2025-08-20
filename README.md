# AI Mesh CrewAI Orchestrator

## 🎯 Overview

This project demonstrates advanced multi-agent workflows using **CrewAI** with the **AI Mesh SDK**. Unlike single-agent orchestration, this showcases collaborative AI teams where specialized agents work together to solve complex problems.

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    CrewAI Orchestration Layer                   │
├─────────────────────────────────────────────────────────────────┤
│  Research Agent  │  Analysis Agent  │  Content Agent  │ QA Agent │
├─────────────────────────────────────────────────────────────────┤
│                      Mesh SDK Integration                       │
├─────────────────────────────────────────────────────────────────┤
│    Search Tools   │  Analysis Tools  │ Content Tools │ Misc Tools│
├─────────────────────────────────────────────────────────────────┤
│                        Mesh Platform                            │
└─────────────────────────────────────────────────────────────────┘
```

## 🚀 Features

- **Multi-Agent Collaboration**: Specialized agents working as a team
- **Dynamic Tool Assignment**: Agents automatically get relevant Mesh tools
- **Workflow Templates**: Pre-built workflows for common use cases
- **Production Ready**: Error handling, monitoring, and logging
- **Extensible**: Easy to add new agent types and workflows

## 📦 Installation

```bash
# Navigate to project directory
cd mesh_crewai_orchestrator

# Install with Poetry (recommended)
poetry install

# Or with pip
pip install -r requirements.txt
```

## 🔧 Environment Setup

Create a `.env` file:

```bash
# Required: Mesh API Key
MESH_API_KEY=your-mesh-api-key-here

# Required: LLM Provider (choose one)
OPENAI_API_KEY=your-openai-api-key
# OR
ANTHROPIC_API_KEY=your-anthropic-api-key

# Optional: Enhanced monitoring
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your-langsmith-key
LANGCHAIN_PROJECT=mesh-crewai-orchestrator

# Optional: Logging level
LOG_LEVEL=INFO
```

## 🎮 Quick Start

### Basic Research Workflow

```bash
# Run the basic research workflow
poetry run python main.py --workflow research --topic "quantum computing applications"

# Run market analysis workflow  
poetry run python main.py --workflow market_analysis --topic "electric vehicle market"

# Run custom workflow
poetry run python main.py --workflow custom --config workflows/custom_config.yaml
```

### Interactive Mode

```bash
# Start interactive mode
poetry run python interactive.py

# Follow the prompts to:
# 1. Select agent team composition
# 2. Define your research topic
# 3. Watch agents collaborate in real-time
```

## 📋 Available Workflows

| Workflow | Description | Agents Used |
|----------|-------------|-------------|
| `research` | Comprehensive topic research | Researcher, Analyst, Writer |
| `market_analysis` | Market research and analysis | Market Researcher, Data Analyst, Strategist |
| `competitive_intel` | Competitive intelligence gathering | Intelligence Analyst, Research Specialist, Reporter |
| `content_creation` | Multi-stage content development | Researcher, Writer, Editor, Reviewer |
| `technical_analysis` | Technical deep-dive analysis | Technical Researcher, Systems Analyst, Documentation Specialist |

## 🛠️ Project Structure

```
mesh_crewai_orchestrator/
├── README.md                   # This file
├── pyproject.toml             # Poetry dependencies
├── requirements.txt           # Pip dependencies
├── .env.example              # Environment template
├── main.py                   # Main orchestrator entry point
├── interactive.py            # Interactive workflow builder
├── src/
│   ├── __init__.py
│   ├── orchestrator/
│   │   ├── __init__.py
│   │   ├── core.py           # Core orchestration logic
│   │   ├── agents.py         # Agent definitions and factories
│   │   ├── workflows.py      # Predefined workflow templates
│   │   ├── monitoring.py     # Performance monitoring and metrics
│   │   └── utils.py          # Utility functions
│   ├── crews/
│   │   ├── __init__.py
│   │   ├── research.py       # Research crew implementations
│   │   ├── market_analysis.py # Market analysis crew
│   │   ├── competitive_intel.py # Competitive intelligence
│   │   └── content_creation.py # Content creation workflows
│   └── config/
│       ├── __init__.py
│       ├── agents.yaml       # Agent configurations
│       └── workflows.yaml    # Workflow definitions
├── workflows/                # Custom workflow configurations
├── outputs/                  # Generated reports and results  
├── logs/                     # Execution logs and metrics
└── examples/                 # Example scripts and notebooks
    ├── basic_usage.py
    ├── advanced_workflows.py
    └── custom_agents.py
```

## 🎯 Example Usage

```python
from src.orchestrator import MeshCrewOrchestrator
from src.crews.research import create_research_crew

# Initialize orchestrator
orchestrator = MeshCrewOrchestrator(
    mesh_api_key="your-key",
    openai_api_key="your-key"
)

# Create and run research crew
crew = create_research_crew(
    orchestrator=orchestrator,
    research_topic="Impact of AI on healthcare"
)

result = crew.execute()
print(result.final_report)
```

## 📊 Monitoring & Analytics

The orchestrator includes comprehensive monitoring:

- **Execution Metrics**: Time, success rates, token usage
- **Agent Performance**: Individual agent effectiveness  
- **Tool Usage Analytics**: Most/least used Mesh tools
- **Cost Tracking**: LLM API costs and optimization suggestions
- **Error Analysis**: Failure patterns and resolution strategies

Access monitoring dashboard:
```bash
poetry run python -m src.orchestrator.monitoring --dashboard
```

## 🔌 Integration Examples

### Custom Agent Types

```python
from src.orchestrator.agents import create_custom_agent

# Create domain-specific agent
legal_analyst = create_custom_agent(
    role="Legal Research Specialist",
    goal="Analyze legal implications and compliance requirements",
    backstory="Expert in legal research with 15+ years experience",
    tool_filters=["legal", "compliance", "regulation"],
    max_tools=4
)
```

### Custom Workflows

```python
from src.orchestrator.workflows import WorkflowTemplate

# Define custom workflow
legal_review_workflow = WorkflowTemplate(
    name="Legal Document Review",
    agents=[legal_analyst, researcher, writer],
    tasks=[
        "Research legal precedents and regulations",
        "Analyze compliance requirements", 
        "Create legal brief and recommendations"
    ],
    process="sequential",
    collaboration_rules={
        "allow_delegation": True,
        "require_consensus": ["legal_conclusion"]
    }
)
```

## 🚦 Development

### Running Tests

```bash
# Run all tests
poetry run pytest

# Run specific test categories
poetry run pytest tests/unit/
poetry run pytest tests/integration/ 
poetry run pytest tests/workflows/

# Run with coverage
poetry run pytest --cov=src --cov-report=html
```

### Code Quality

```bash
# Format code
poetry run black src/
poetry run isort src/

# Type checking
poetry run mypy src/

# Linting
poetry run flake8 src/
```

## 📈 Performance Optimization

- **Agent Pool Management**: Reuse agents across workflows
- **Tool Caching**: Cache Mesh tool responses for repeated queries
- **Async Execution**: Parallel task execution where possible
- **Smart Delegation**: AI-driven task routing between agents
- **Resource Monitoring**: Automatic scaling based on workload

## 🔒 Security & Privacy

- **API Key Management**: Secure credential handling
- **Data Isolation**: Workflow data separation
- **Audit Logging**: Complete execution trail
- **Access Control**: Role-based agent permissions
- **Data Sanitization**: Automatic PII detection and removal

## 🆘 Troubleshooting

### Common Issues

| Issue | Solution |
|-------|----------|
| `CrewAI import error` | `pip install crewai` |
| `No Mesh tools available` | Check `MESH_API_KEY` |
| `LLM authentication failed` | Verify `OPENAI_API_KEY` |
| `Workflow timeouts` | Increase timeout in config |
| `Memory issues` | Reduce agent count or tool limits |

### Debug Mode

```bash
# Enable debug logging
export LOG_LEVEL=DEBUG

# Run with verbose output
poetry run python main.py --workflow research --topic "test" --verbose --debug
```

## 📞 Support & Contributing

- 📖 [CrewAI Documentation](https://docs.crewai.com/)
- 🔧 [Mesh SDK Documentation](../COMPREHENSIVE_API_WRAPPER_DOCUMENTATION.md)
- 🐛 [Report Issues](https://github.com/your-org/mesh-sdk/issues)
- 💬 [Discord Community](https://discord.gg/mesh-ai)

## 📄 License

MIT License - see LICENSE file for details.

---

🚀 **Ready to orchestrate intelligent agent teams!** This project demonstrates the power of combining CrewAI's collaboration framework with the Mesh platform's specialized AI agents.