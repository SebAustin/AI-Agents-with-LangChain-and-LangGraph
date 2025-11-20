# AI Agents with LangChain and LangGraph

A collection of production-ready AI agent implementations demonstrating multi-agent orchestration, RAG pipelines, tool usage, and intelligent decision-making using LangChain and LangGraph frameworks.

> **Educational Projects**: These projects were developed as part of the Udacity Agentic AI Engineer Nanodegree program, showcasing practical applications of agentic AI systems.

## 🎯 Projects Overview

This repository contains three comprehensive AI agent projects, each solving real-world problems with different architectures and capabilities:

### 1. 🤖 Autonomous Knowledge Agent (UDA-Hub)

**Multi-agent customer support automation system with intelligent ticket routing and action execution**

A sophisticated customer support platform that uses a supervisor pattern to orchestrate specialized agents for handling support tickets. The system automatically classifies, routes, and resolves customer inquiries while maintaining conversation memory.

**Key Features:**
- 🎯 Intelligent ticket classification and routing with confidence scoring
- 📚 RAG-powered knowledge base with FAISS vector search (14+ articles)
- 🛠️ Action execution via FastMCP tools (subscription management, user operations)
- 🧠 Multi-level memory (session + long-term learning from past tickets)
- ⚡ Automatic escalation logic for complex cases
- 📊 Comprehensive logging and observability (JSONL logs for decisions, tools, routing)

**Tech Stack:**
- LangGraph (multi-agent orchestration)
- FAISS (vector similarity search)
- FastMCP (Model Context Protocol for standardized tools)
- OpenAI GPT-4o/GPT-4o-mini
- SQLite (dual databases: CultPass + UDA-Hub)
- pytest (comprehensive test suite)

**Use Cases:** Customer support automation, ticket routing, knowledge base Q&A, account management

📂 **[View Project →](./Autonomous%20Knowledge%20Agent/)**

---

### 2. ⚡ Energy Advisor (EcoHome)

**AI-powered energy optimization agent helping customers reduce electricity costs and environmental impact**

An intelligent energy management system for smart homes with solar panels, EVs, and smart thermostats. Provides personalized recommendations on when to run devices to minimize costs and carbon footprint based on weather forecasts, dynamic pricing, and historical usage patterns.

**Key Features:**
- 🌤️ Weather integration with solar generation predictions
- 💰 Dynamic time-of-use electricity pricing optimization
- 📊 Historical energy usage analysis (2,550+ records)
- 📚 RAG pipeline with 7 comprehensive energy-saving documents (~300+ embeddings)
- 🔌 Multi-device optimization (EVs, HVAC, appliances, solar)
- 💵 Cost savings calculations with ROI analysis

**Tech Stack:**
- LangChain & LangGraph (agent framework)
- ChromaDB (vector database)
- SQLAlchemy (ORM)
- OpenAI (LLM + embeddings)
- SQLite (energy usage database)

**Use Cases:** Smart home automation, energy cost optimization, renewable energy management, carbon footprint reduction

📂 **[View Project →](./Energy%20Advisor/)**

---

### 3. 📄 Document Assistant (Report-Building Agent)

**Multi-agent document processing system with Q&A, summarization, and calculation capabilities**

A sophisticated document intelligence system that uses specialized agents to handle different types of document interactions. Automatically classifies user intent and routes requests to the appropriate specialist agent for processing financial and healthcare documents.

**Key Features:**
- 🎯 Automatic intent classification (Q&A, summarization, calculation)
- 🔍 Semantic document search and retrieval
- 📝 Comprehensive document summarization with key point extraction
- 🧮 Mathematical calculations on document data
- 💾 Conversation memory with persistent state management
- 🔗 Source citation and confidence tracking

**Tech Stack:**
- LangGraph (state machine orchestration)
- LangChain (tool integration)
- Vector retrieval systems
- OpenAI (GPT models)
- Pydantic (structured output validation)

**Use Cases:** Document Q&A, report summarization, financial calculations, healthcare document processing

📂 **[View Project →](./Report-Building%20Agent/)**

---

## 🛠️ Common Technologies

All projects leverage modern AI agent technologies:

| Technology | Purpose | Projects Using It |
|------------|---------|-------------------|
| **LangChain** | Agent framework & tool integration | All projects |
| **LangGraph** | Multi-agent orchestration & state management | UDA-Hub, Document Assistant |
| **OpenAI GPT-4** | Large language models | All projects |
| **OpenAI Embeddings** | Text embeddings for semantic search | UDA-Hub, Energy Advisor |
| **FAISS** | High-performance vector similarity search | UDA-Hub |
| **ChromaDB** | Vector database for document retrieval | Energy Advisor |
| **SQLite** | Relational database storage | UDA-Hub, Energy Advisor |
| **FastMCP** | Model Context Protocol for standardized tools | UDA-Hub |
| **pytest** | Testing framework | UDA-Hub |
| **Pydantic** | Data validation & structured output | All projects |

## 🚀 Quick Start

### Prerequisites

- Python 3.10 or higher
- OpenAI API key
- 2-4GB available disk space (for vector stores and databases)

### Getting Started

1. **Clone the repository:**
```bash
git clone <repository-url>
cd AI-Agents-with-LangChain-and-LangGraph
```

2. **Choose a project:**
```bash
# For Autonomous Knowledge Agent
cd "Autonomous Knowledge Agent"

# For Energy Advisor
cd "Energy Advisor"

# For Document Assistant
cd "Report-Building Agent"
```

3. **Follow the project-specific setup:**

Each project has its own detailed README with:
- Installation instructions
- Database setup procedures
- Configuration requirements
- Usage examples
- Testing guidelines

4. **Set up environment variables:**

All projects require an OpenAI API key. Create a `.env` file in the project directory:
```bash
OPENAI_API_KEY=your_openai_api_key_here
```

Some projects may require additional API keys (see individual READMEs).

## 📁 Repository Structure

```
AI-Agents-with-LangChain-and-LangGraph/
│
├── Autonomous Knowledge Agent/
│   ├── agentic/                    # Multi-agent system components
│   │   ├── agents/                 # Specialized agents (classifier, supervisor, etc.)
│   │   ├── tools/                  # FastMCP tool servers
│   │   ├── rag/                    # Vector store implementation
│   │   ├── memory/                 # Long-term memory system
│   │   └── design/                 # Architecture documentation
│   ├── data/                       # Databases and vector stores
│   ├── tests/                      # Comprehensive test suite
│   ├── 01_external_db_setup.ipynb  # CultPass database setup
│   ├── 02_core_db_setup.ipynb      # UDA-Hub database setup
│   ├── 03_agentic_app.ipynb        # Demo application
│   └── README.md
│
├── Energy Advisor/
│   ├── models/                     # Database models
│   ├── data/                       # Energy data & documents
│   ├── 01_db_setup.ipynb          # Database initialization
│   ├── 02_rag_setup.ipynb         # RAG pipeline setup
│   ├── 03_run_and_evaluate.ipynb  # Agent testing
│   ├── agent.py                    # Main agent implementation
│   ├── tools.py                    # Agent tools
│   └── README.md
│
└── Report-Building Agent/
    ├── src/                        # Source code
    │   ├── agent.py               # LangGraph workflow
    │   ├── assistant.py           # Main agent
    │   ├── retrieval.py           # Document retrieval
    │   ├── tools.py               # Agent tools
    │   ├── schemas.py             # Pydantic models
    │   └── prompts.py             # Prompt templates
    ├── docs/                       # Documentation & diagrams
    ├── main.py                     # Entry point
    └── README.md
```

## 🎓 Learning Outcomes

These projects demonstrate key concepts in agentic AI development:

### Multi-Agent Orchestration
- **Supervisor Pattern**: Coordinating specialized agents (UDA-Hub)
- **Intent-Based Routing**: Classifying and routing requests (Document Assistant)
- **State Management**: Maintaining conversation context across turns

### RAG (Retrieval-Augmented Generation)
- **Vector Databases**: FAISS and ChromaDB implementations
- **Semantic Search**: Finding relevant information using embeddings
- **Confidence Scoring**: Evaluating retrieval quality
- **Knowledge Base Management**: Indexing and updating documents

### Tool Usage & Function Calling
- **FastMCP Integration**: Standardized tool protocol (UDA-Hub)
- **Custom Tools**: Weather APIs, calculators, database queries
- **Tool Selection**: Intelligent tool choice based on context
- **Error Handling**: Graceful failures and fallbacks

### Memory Systems
- **Short-Term Memory**: Session-based context (LangGraph MemorySaver)
- **Long-Term Memory**: Learning from past interactions (FAISS)
- **Conversation Summarization**: Maintaining context efficiently
- **State Persistence**: Checkpoint-based state management

### Evaluation & Testing
- **Comprehensive Test Suites**: Unit, integration, and end-to-end tests
- **Quality Metrics**: Accuracy, relevance, completeness, usefulness
- **Tool Usage Metrics**: Appropriateness, completeness, efficiency
- **Observability**: Structured logging for debugging and analysis

### Production Considerations
- **Error Handling**: Robust error management and recovery
- **Logging**: Comprehensive audit trails (JSONL logs)
- **Performance**: Optimization strategies for latency and throughput
- **Security**: Input validation and safe execution

## 🧪 Testing

Each project includes testing capabilities:

- **UDA-Hub**: Comprehensive pytest suite covering database setup, RAG, agents, and workflows
- **Energy Advisor**: 13 test cases with 7-metric evaluation framework
- **Document Assistant**: Unit and integration testing for all components

Run tests by navigating to the project directory and following the testing instructions in the project README.

## 📚 Documentation

Each project includes extensive documentation:

- **README files**: Setup instructions and usage guides
- **Architecture documents**: System design and decision rationale
- **Implementation guides**: Step-by-step development instructions
- **API documentation**: Tool and function references

## 🤝 Contributing

These projects are educational implementations. If you'd like to extend or improve them:

1. Fork the repository
2. Create a feature branch
3. Make your changes with tests
4. Update documentation
5. Submit a pull request

## 📝 License

These projects are for educational purposes as part of the Udacity Agentic AI Engineer Nanodegree program.

## 🙏 Acknowledgments

- **Udacity**: Project specifications, starter code, and educational framework
- **LangChain/LangGraph**: Powerful frameworks for building AI agents
- **OpenAI**: State-of-the-art language models and embeddings
- **Open Source Community**: Libraries and tools that make these projects possible

---

**Built with ❤️ as part of the Udacity Agentic AI Engineer Nanodegree**

*Last Updated: November 2024*

