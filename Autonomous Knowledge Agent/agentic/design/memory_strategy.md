# Memory Strategy

## Overview

UDA-Hub implements a dual-memory system to provide both contextual awareness within conversations and learning from historical interactions across sessions.

## Memory Types

### 1. Short-Term Memory (Session Memory)

**Purpose**: Maintain conversation context within a single ticket/session

**Implementation**: LangGraph's `MemorySaver` checkpointer

**Scope**: Single thread/ticket

**Lifecycle**: Exists for the duration of the ticket conversation

#### How It Works

```python
from langgraph.checkpoint.memory import MemorySaver

# Initialize workflow with checkpointer
checkpointer = MemorySaver()
workflow = create_workflow(checkpointer=checkpointer)

# Execute with thread_id bound to ticket_id
config = {
    "configurable": {
        "thread_id": ticket_id  # Each ticket gets its own memory
    }
}
result = workflow.invoke(input_data, config=config)
```

#### What's Stored

- **Message History**: All user and agent messages in the conversation
- **Agent State**: Current values of all state variables
  - `classification`: Ticket type and urgency
  - `knowledge_results`: Retrieved articles
  - `actions_taken`: Log of executed actions
  - `confidence`: Current confidence score
  - `next_agent`: Next routing decision
- **Intermediate Outputs**: Results from each agent invocation

#### Benefits

1. **Multi-Turn Conversations**: Users can ask follow-up questions
2. **Context Retention**: Agents have full conversation history
3. **State Persistence**: Workflow can be paused and resumed
4. **Debugging**: Full trace of agent decisions

#### Example Use Case

```
User: "I can't log in"
Agent: [Uses Knowledge Agent] "Try the forgot password feature..."

User: "I tried that, didn't work"
Agent: [Has context from previous message, escalates] "Let me connect you to support..."
```

### 2. Long-Term Memory (Historical Memory)

**Purpose**: Learn from past interactions and provide personalized support

**Implementation**: Vector database (FAISS) with semantic search

**Scope**: Cross-session, per-user and global

**Lifecycle**: Persistent across all sessions

#### How It Works

```python
# When ticket is resolved
store_resolution(
    ticket_id=ticket_id,
    user_id=user_id,
    query=original_query,
    resolution=resolution_text,
    successful=True
)

# When handling new ticket
similar_tickets = retrieve_similar_tickets(
    query=current_query,
    user_id=user_id,  # Optional: user-specific
    top_k=3
)
```

#### What's Stored

**Ticket Resolutions**:
```python
{
    "ticket_id": "uuid",
    "user_id": "uuid",
    "account_id": "cultpass",
    "ticket_type": "billing",
    "query": "How do I cancel my subscription?",
    "resolution": "Full resolution text...",
    "successful": True,
    "resolved_at": "2024-01-15T10:30:00Z",
    "embedding": [0.123, 0.456, ...]  # Vector representation
}
```

**User Preferences** (stored as structured data):
```python
{
    "user_id": "uuid",
    "preferences": {
        "communication_style": "concise",
        "preferred_language": "en",
        "timezone": "America/New_York"
    },
    "interaction_history": {
        "total_tickets": 5,
        "common_issues": ["login", "reservation"],
        "satisfaction_scores": [4, 5, 5, 4, 5]
    }
}
```

#### Vector Store Structure

**Index 1: Ticket Resolutions**
- Embeddings of ticket queries and resolutions
- Metadata: user_id, ticket_type, success status
- Used for: Finding similar past issues

**Index 2: Knowledge Articles** (shared with RAG)
- Embeddings of KB article content
- Metadata: article_id, tags, category
- Used for: Semantic knowledge retrieval

#### Benefits

1. **Faster Resolution**: Similar issues resolved more quickly
2. **Personalization**: Tailor responses based on user history
3. **Pattern Recognition**: Identify common user pain points
4. **Continuous Learning**: System improves over time

#### Example Use Cases

**Use Case 1: Returning User**
```
User: "I'm having that login problem again"
System: [Retrieves past ticket] "Last time this was resolved by resetting your password. Would you like to try that?"
```

**Use Case 2: Similar Issues**
```
User: "Can't access premium experiences"
System: [Finds similar tickets] "Other users with this issue had subscription tier problems. Let me check your subscription..."
```

**Use Case 3: User Preferences**
```
User: [Has preference for concise answers]
System: [Generates shorter, bullet-point responses instead of detailed paragraphs]
```

## Memory Integration in Workflow

### Initialization Phase

```python
def initialize_memory(ticket_id: str, user_id: str):
    # 1. Create new short-term memory thread
    thread_id = ticket_id
    
    # 2. Retrieve long-term memory for user
    user_history = retrieve_user_history(user_id)
    similar_tickets = retrieve_similar_tickets(
        query="initial_query",
        user_id=user_id,
        top_k=3
    )
    
    # 3. Inject context into initial state
    initial_state = {
        "messages": [],
        "ticket_id": ticket_id,
        "user_id": user_id,
        "user_history": user_history,
        "similar_past_tickets": similar_tickets
    }
    
    return initial_state, thread_id
```

### During Resolution

**Short-term memory** is automatically managed by LangGraph:
- Each agent invocation appends to state
- Messages accumulate in conversation history
- State persists between agent calls

**Long-term memory** is queried explicitly:
```python
# In Knowledge Agent
def retrieve_knowledge(query: str, user_id: str):
    # 1. Check long-term memory for similar past resolutions
    past_resolutions = search_long_term_memory(user_id, query)
    
    # 2. Search knowledge base
    articles = search_knowledge_base(query)
    
    # 3. Combine both sources
    return {
        "articles": articles,
        "past_resolutions": past_resolutions,
        "confidence": calculate_confidence(articles, past_resolutions)
    }
```

### After Resolution

```python
def finalize_ticket(state: AgentState):
    # Store resolution in long-term memory
    if state["resolved"]:
        store_resolution(
            ticket_id=state["ticket_id"],
            user_id=state["user_id"],
            query=state["messages"][0].content,
            resolution=state["messages"][-1].content,
            successful=True,
            ticket_type=state["classification"]["ticket_type"]
        )
    
    # Update user preferences based on interaction
    update_user_preferences(
        user_id=state["user_id"],
        interaction_data=extract_preferences(state)
    )
```

## Memory Retrieval Strategies

### 1. Exact Match (Database Lookup)
Used for: User information, subscription status, reservations

```python
# Direct database query
user = db.query(User).filter_by(user_id=user_id).first()
```

### 2. Semantic Search (Vector Similarity)
Used for: Knowledge articles, past resolutions

```python
# Vector similarity search
results = vector_store.similarity_search_with_score(
    query=query,
    k=5,
    filter={"user_id": user_id}  # Optional user filter
)
```

### 3. Hybrid Search
Used for: Complex queries requiring both exact and semantic matching

```python
# Combine exact and semantic
exact_matches = db.query(Ticket).filter(
    Ticket.user_id == user_id,
    Ticket.ticket_type == ticket_type
).all()

semantic_matches = vector_store.similarity_search(query, k=5)

# Merge and rank results
combined_results = merge_results(exact_matches, semantic_matches)
```

## Performance Optimization

### Caching Strategy

**Level 1: In-Memory Cache** (per session)
```python
# Cache knowledge retrieval results
if query in session_cache:
    return session_cache[query]
```

**Level 2: Vector Store Cache**
- Pre-computed embeddings for all KB articles
- Cached user embeddings for frequent users

### Lazy Loading

- Long-term memory only queried when needed
- User history loaded on-demand
- Similar tickets retrieved only if confidence < threshold

### Memory Cleanup

- Short-term memory cleared after ticket resolution (configurable)
- Long-term memory pruned based on:
  - Age (tickets > 1 year archived)
  - Relevance (low-quality resolutions removed)
  - Storage limits (keep most recent 10,000 tickets)

## Privacy and Security

### Data Protection

1. **User Data**: Encrypted at rest in vector store
2. **PII Handling**: Personal information stripped from embeddings
3. **Access Control**: Memory retrieval filtered by account_id
4. **Retention Policy**: User data deleted per GDPR requirements

### Memory Isolation

- Each account's memory is isolated
- Cross-account information leakage prevented
- User-specific memory requires authentication

## Monitoring and Metrics

### Memory Health Metrics

1. **Hit Rate**: % of queries finding relevant past resolutions
2. **Retrieval Latency**: Time to fetch from long-term memory
3. **Storage Growth**: Rate of memory accumulation
4. **Cache Efficiency**: In-memory cache hit rate

### Quality Metrics

1. **Resolution Reuse**: How often past resolutions are helpful
2. **Personalization Impact**: Effect of user history on satisfaction
3. **Memory Accuracy**: Relevance of retrieved memories

## Future Enhancements

### Planned Features

1. **Episodic Memory**: Store specific user interactions as episodes
2. **Semantic Memory**: Extract general knowledge from interactions
3. **Forgetting Mechanism**: Gradually decay old, irrelevant memories
4. **Memory Consolidation**: Merge similar memories to reduce redundancy
5. **Cross-Account Learning**: Learn patterns across all accounts (privacy-safe)

### Advanced Techniques

1. **Memory Networks**: Neural memory with attention mechanisms
2. **Hierarchical Memory**: Multi-level memory structure
3. **Active Forgetting**: Remove outdated or incorrect information
4. **Memory Compression**: Reduce storage while preserving information


