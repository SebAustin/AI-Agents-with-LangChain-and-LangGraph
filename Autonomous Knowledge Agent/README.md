# UDA-Hub: Universal Decision Agent for Customer Support

A multi-agent customer support automation system built with LangGraph, featuring intelligent ticket routing, knowledge retrieval, and action execution capabilities.

## 🎯 Overview

UDA-Hub is an agentic system designed to automate customer support operations for CultPass, a cultural experiences subscription service. The system uses a supervisor pattern with specialized agents to:

- **Classify** incoming support tickets
- **Route** tickets to appropriate specialist agents  
- **Retrieve** knowledge from a searchable knowledge base
- **Execute** actions on user accounts and subscriptions
- **Escalate** complex issues to human agents when needed
- **Learn** from interactions using long-term memory

## 🏗️ Architecture

### Supervisor Pattern

```
User Ticket
    ↓
Classifier Agent → Supervisor Agent
                       ↓
        ┌──────────────┼──────────────┐
        ↓              ↓              ↓
Knowledge Agent   Action Agent   Escalation Agent
        ↓              ↓              ↓
    Supervisor     Supervisor        END
        ↓              ↓
    Response       Response
```

### Key Components

1. **Classifier Agent**: Analyzes tickets for type, urgency, and intent
2. **Supervisor Agent**: Routes tickets and orchestrates workflow  
3. **Knowledge Agent**: Searches knowledge base using RAG with FAISS
4. **Action Agent**: Executes operations via FastMCP tools
5. **Escalation Agent**: Prepares summaries for human agents

### Technologies

- **LangGraph**: Multi-agent orchestration with state management
- **LangChain**: LLM integration and tool management
- **OpenAI GPT-4o/GPT-4o-mini**: Language models for reasoning
- **FAISS**: Vector similarity search for knowledge retrieval
- **FastMCP**: Model Context Protocol for tool standardization
- **SQLite**: Databases for CultPass and UDA-Hub data
- **pytest**: Comprehensive testing framework

## 📋 Prerequisites

- Python 3.10 or higher
- OpenAI API key
- 2GB+ available disk space for vector stores

## 🚀 Installation

### 1. Clone or Extract Project

```bash
cd solution/
```

### 2. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Set Up Environment Variables

Create a `.env` file in the `solution/` directory:

```bash
OPENAI_API_KEY=your_openai_api_key_here
```

## 📊 Data Setup

### Step 1: Set Up External Database (CultPass)

Run the notebook to create the CultPass customer database:

```bash
jupyter notebook 01_external_db_setup.ipynb
```

This creates `data/external/cultpass.db` with:
- Users
- Subscriptions
- Experiences
- Reservations

### Step 2: Set Up Core Database (UDA-Hub)

Run the notebook to create the UDA-Hub platform database:

```bash
jupyter notebook 02_core_db_setup.ipynb
```

This creates `data/core/udahub.db` with:
- Accounts
- Tickets
- Knowledge articles (14 articles across billing, technical, account, and experience categories)

**Note**: The knowledge base has been expanded from 4 to 14 articles covering:
- **Technical Support (3)**: App crashes, notifications, QR codes
- **Billing/Refunds (3)**: Payment failures, refund policy, billing cycles
- **Account Management (2)**: Profile updates, account deletion
- **Experiences (2)**: Premium vs basic, cancellation policy

### Step 3: Initialize Vector Store

The vector store for RAG will be automatically initialized on first use, or you can initialize it manually:

```python
from agentic.tools.knowledge_tools_server import refresh_vector_store
refresh_vector_store()
```

## 🎮 Usage

### Option 1: Run Demo Notebook (Recommended)

```bash
jupyter notebook 03_agentic_app.ipynb
```

The notebook includes:
- 4 comprehensive demo scenarios
- State inspection examples
- Memory demonstration
- Optional interactive chat interface

### Option 2: Programmatic Usage

```python
from agentic.workflow import invoke_workflow

# Process a support ticket
result = invoke_workflow(
    user_message="How do I cancel my subscription?",
    ticket_id="ticket-001",
    external_user_id="f556c0",
    account_id="cultpass"
)

# Check results
print(f"Classification: {result['classification']}")
print(f"Confidence: {result['confidence']}")
print(f"Escalated: {result['escalated']}")
print(f"Response: {result['messages'][-1].content}")
```

### Option 3: Interactive Chat

```python
from utils import chat_interface
from agentic.workflow import orchestrator

chat_interface(orchestrator, "my-session-id")
```

## 🧪 Testing

Run the comprehensive test suite:

```bash
# Run all tests
pytest tests/

# Run specific test file
pytest tests/test_database_setup.py

# Run with verbose output
pytest tests/ -v

# Run only integration tests (requires full setup)
pytest tests/ -m integration
```

Test coverage includes:
- Database setup and schema validation
- RAG functionality and confidence scoring
- Individual agent behavior
- Workflow orchestration
- Integration scenarios

## 📁 Project Structure

```
solution/
├── 01_external_db_setup.ipynb    # CultPass database setup
├── 02_core_db_setup.ipynb        # UDA-Hub database setup
├── 03_agentic_app.ipynb          # Main demo application
├── agentic/
│   ├── agents/                   # Specialized agents
│   │   ├── classifier.py
│   │   ├── supervisor.py
│   │   ├── knowledge_agent.py
│   │   ├── action_agent.py
│   │   └── escalation_agent.py
│   ├── design/                   # Architecture documentation
│   │   ├── architecture.md
│   │   ├── memory_strategy.md
│   │   ├── rag_documentation.md
│   │   └── tools_documentation.md
│   ├── memory/                   # Memory systems
│   │   └── long_term_memory.py
│   ├── rag/                      # Retrieval-Augmented Generation
│   │   └── vector_store.py
│   ├── tools/                    # FastMCP tools
│   │   ├── cultpass_tools_server.py
│   │   ├── udahub_tools_server.py
│   │   ├── knowledge_tools_server.py
│   │   └── mcp_adapter.py
│   └── workflow.py               # LangGraph workflow orchestration
├── data/
│   ├── core/                     # UDA-Hub database
│   ├── external/                 # CultPass database and data files
│   ├── models/                   # SQLAlchemy models
│   └── vector_stores/            # FAISS indices
├── tests/                        # Test suite
│   ├── conftest.py
│   ├── test_database_setup.py
│   ├── test_rag.py
│   ├── test_agents.py
│   ├── test_workflow.py
│   └── test_integration.py
├── utils.py                      # Utility functions
├── requirements.txt              # Python dependencies
└── README.md                     # This file
```

## 🔧 Configuration

### Agent Configuration

Agents use different OpenAI models based on complexity:

- **Supervisor**: GPT-4o (complex routing decisions)
- **Classifier**: GPT-4o-mini (structured classification)
- **Knowledge Agent**: GPT-4o-mini (KB retrieval and synthesis)
- **Action Agent**: GPT-4o-mini (tool execution)
- **Escalation Agent**: GPT-4o-mini (summary generation)

### Confidence Thresholds

- **Auto-resolve**: Confidence ≥ 0.7
- **Escalate**: Confidence < 0.7

### Memory Configuration

- **Short-term**: LangGraph MemorySaver (thread-based)
- **Long-term**: FAISS vector store with OpenAI embeddings
- **Embedding Model**: text-embedding-3-small (1536 dimensions)

## 🎓 Key Features

### 1. Intelligent Routing

The supervisor agent analyzes ticket context and routes to appropriate specialists:
- Informational queries → Knowledge Agent
- Action requests → Action Agent
- Complex/unclear → Escalation Agent

### 2. RAG-Powered Knowledge Retrieval

Knowledge agent uses semantic search to find relevant articles:
- Vector similarity with FAISS
- Confidence scoring
- Article citation in responses

### 3. Action Execution via MCP Tools

Action agent can perform operations through standardized tools:
- User lookup
- Subscription management (cancel, upgrade)
- Reservation management
- Ticket status updates

### 4. Multi-Level Memory

- **Session Memory**: Maintains context within conversation (thread_id)
- **Long-term Memory**: Stores resolved tickets for learning from past interactions

### 5. Escalation Logic

Automatically escalates when:
- Knowledge confidence < 0.6
- Action execution fails
- User explicitly requests human agent
- Complex multi-faceted issues

### 6. Structured Logging & Observability

**Comprehensive logging to persistent JSONL files:**
- **Agent Decisions** (`logs/agent_decisions.jsonl`): All agent invocations, completions, failures with timing
- **Tool Usage** (`logs/tool_usage.jsonl`): Every tool call with parameters, results, and success status
- **Routing Decisions** (`logs/routing_decisions.jsonl`): Supervisor routing logic with reasoning
- **Escalations** (`logs/escalations.jsonl`): Escalation events with full context

**Benefits:**
- ✅ Full observability into agent decision-making
- ✅ Searchable logs for debugging and analysis
- ✅ Performance metrics (duration, success rates)
- ✅ Audit trail for compliance
- ✅ Programmatic access via Python API

**See `LOGGING_GUIDE.md` for detailed usage and analysis examples.**

## 📈 Performance Considerations

- **RAG Search**: < 100ms for knowledge retrieval
- **Workflow Execution**: 2-5 seconds per ticket (depends on LLM API latency)
- **Memory Storage**: ~1KB per stored resolution
- **Vector Store**: ~10MB for 100 articles

## 🐛 Troubleshooting

### Issue: OpenAI API Key Error

**Solution**: Ensure `.env` file contains valid `OPENAI_API_KEY`

### Issue: Database Not Found

**Solution**: Run setup notebooks `01_external_db_setup.ipynb` and `02_core_db_setup.ipynb`

### Issue: Vector Store Not Initialized

**Solution**: Call `refresh_vector_store()` or run a demo that initializes it automatically

### Issue: Import Errors

**Solution**: Ensure you're in the virtual environment and all dependencies are installed:
```bash
pip install -r requirements.txt
```

## 📚 Documentation

Comprehensive documentation is available in `agentic/design/`:

- **Architecture**: System design and agent roles
- **Memory Strategy**: Short-term and long-term memory
- **RAG Documentation**: Vector store and retrieval details
- **Tools Documentation**: MCP server tools and usage

## 🤝 Contributing

This is a project submission. For improvements or extensions:

1. Create feature branches
2. Write tests for new functionality
3. Update documentation
4. Ensure all tests pass

## 📝 License

This project is submitted as part of the Udacity Agentic AI Engineer program.

## 🎉 Acknowledgments

- **Udacity**: Project specifications and starter code
- **LangChain/LangGraph**: Multi-agent framework
- **OpenAI**: Language models
- **CultPass**: Fictional customer for realistic scenarios

## 📞 Support

For issues related to this implementation:
1. Check troubleshooting section above
2. Review documentation in `agentic/design/`
3. Run tests to identify specific failures
4. Check agent logs in notebook output

---

**Version**: 1.0.0  
**Python**: 3.10+  
**Last Updated**: 2024

