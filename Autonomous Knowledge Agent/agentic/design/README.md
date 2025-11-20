# Design Documentation

This directory contains comprehensive design documentation for the UDA-Hub multi-agent system.

## Documents

### Architecture (`architecture.md`)
Complete system architecture documentation including:
- Supervisor pattern design
- Agent roles and responsibilities
- Workflow diagrams (Mermaid)
- State schema
- Decision flow and routing logic
- Error handling and logging
- Extension points

### Memory Strategy (`memory_strategy.md`)
Memory implementation details:
- Short-term memory (LangGraph MemorySaver)
- Long-term memory (FAISS vector store)
- Memory integration in workflow
- Retrieval strategies
- Performance optimization
- Privacy and security considerations

### RAG Documentation (`rag_documentation.md`)
Retrieval-Augmented Generation system:
- FAISS vector store architecture
- OpenAI embeddings configuration
- Data flow and indexing
- Confidence scoring formula
- Query enhancement techniques
- Performance optimization
- Quality assurance and testing

### Tools Documentation (`tools_documentation.md`)
FastMCP tools comprehensive guide:
- Why MCP vs regular functions
- Tool architecture and servers
- CultPass tools (7 operations)
- UDA-Hub tools (6 operations)
- Knowledge tools (4 operations)
- Error handling and formats
- Performance considerations
- Security guidelines

## Reading Order

For new developers:

1. **Start with `architecture.md`** - Understand overall system design
2. **Read `memory_strategy.md`** - Learn how state is managed
3. **Review `rag_documentation.md`** - Understand knowledge retrieval
4. **Study `tools_documentation.md`** - Learn about available operations

## Key Concepts

### Supervisor Pattern
- Central supervisor coordinates specialist agents
- Specialists have focused responsibilities
- Supervisor maintains workflow state and routing

### RAG (Retrieval-Augmented Generation)
- Knowledge base embedded as vectors
- Semantic search for relevant articles
- Confidence-based decision making

### MCP (Model Context Protocol)
- Standardized tool interface
- Type safety and validation
- Better testability and modularity

### Memory Systems
- **Short-term**: Session-based conversation context
- **Long-term**: Historical resolutions for learning

## Design Principles

1. **Separation of Concerns**: Each agent has one clear responsibility
2. **Modularity**: Components can be developed and tested independently
3. **Extensibility**: Easy to add new agents, tools, or knowledge sources
4. **Observability**: Comprehensive logging and state tracking
5. **Robustness**: Graceful error handling and fallback mechanisms

## Diagrams

### Agent Flow
```
User → Classifier → Supervisor
                       ↓
        ┌──────────────┼──────────────┐
        ↓              ↓              ↓
   Knowledge        Action       Escalation
        ↓              ↓              ↓
    Supervisor     Supervisor        END
```

### Memory Layers
```
Request → Short-term Memory (Thread)
            ↓
       Long-term Memory (Vector Store)
            ↓
       Response with Context
```

See individual markdown files for detailed diagrams and specifications.
