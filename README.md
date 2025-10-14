# Mesh CrewAI Orchestrator

This project demonstrates how to use the AI Mesh SDK with CrewAI to create multi-agent workflows that combine the power of specialized agents with Mesh platform resources.

## 🔧 Setup

```bash
# Install poetry if you don't have it
pip install poetry

# Clone this repo or navigate to the project directory
cd mesh-crewai-orchestrator-example
poetry install
```

## 🧠 Environment Variables

Configure your environment variables:

```bash
# Edit the .env file and replace the placeholder with your actual Mesh API key
MESH_API_KEY=your_actual_mesh_api_key_here

# Note: The current .env file has a placeholder GitHub URL that needs to be replaced
# with a real API key from the Mesh platform
```

## 🚀 Run the CrewAI Orchestrator

```bash
poetry run python main.py
```

## 📂 What It Does

- Creates a multi-agent research crew using CrewAI
- Integrates Mesh SDK tools and resources with CrewAI agents
- Demonstrates sequential task execution with specialized agents
- Shows how to combine Mesh platform LLMs with CrewAI workflows
- Logs all interactions and provides comprehensive workflow results

## 💡 Example Workflow

The demo creates a research crew with three specialized agents:

1. **Senior Research Analyst**: Conducts comprehensive research on the topic
2. **Data Analysis Expert**: Analyzes research findings to extract key insights  
3. **Content Strategy Specialist**: Creates executive summary based on research and analysis

Each agent is connected to relevant Mesh tools and executes tasks sequentially to produce a complete research workflow.

## 🔄 Workflow Process

> "AI-powered automation in healthcare"

1. **Research Phase**: Agent gathers current developments, trends, and key players
2. **Analysis Phase**: Agent identifies patterns, opportunities, and strategic implications
3. **Synthesis Phase**: Agent creates professional executive summary with recommendations

The result is a comprehensive research output that demonstrates multi-agent collaboration through the Mesh platform.

## 🌐 Community

Join our Discord community to:
- Get help with integration and troubleshooting
- Share your AI agent use cases
- Request features and provide feedback
- Connect with other developers building on MeshCore

👉 **[Join the MeshCore Discord](https://discord.gg/8GksNwCAC3)**

You can also:
- 🐦 Follow us on [Twitter](https://twitter.com/meshcore_ai)
- 🌐 Visit our [website](https://meshcore.ai)
- 📖 Read the [documentation](https://meshcore.ai/docs)