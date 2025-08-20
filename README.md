# Mesh CrewAI Orchestrator

This project demonstrates how to use the AI Mesh SDK with CrewAI to create multi-agent workflows that combine the power of specialized agents with Mesh platform resources.

## 🔧 Setup

```bash
# Install poetry if you don't have it
pip install poetry

# Clone this repo or create the structure
cd mesh_crewai_orchestrator_example
poetry install
```

## 🧠 Environment Variables

Copy the example environment file and update with your tokens:

```bash
cp .env.example .env
# Edit .env with your actual MESH_TOKEN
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