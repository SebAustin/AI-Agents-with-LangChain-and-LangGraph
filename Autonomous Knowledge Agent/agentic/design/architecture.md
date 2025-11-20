# UDA-Hub Architecture

## Overview

UDA-Hub is a multi-agent customer support automation system built using LangGraph. It implements a **Supervisor Pattern** where a central supervisor agent orchestrates specialized agents to handle incoming support tickets intelligently.

## Architecture Pattern: Supervisor

The Supervisor Pattern provides a centralized orchestration model where:
- A **Supervisor Agent** acts as the decision-maker and router
- **Specialist Agents** handle specific tasks (classification, knowledge retrieval, actions, escalation)
- The supervisor maintains the overall workflow state and decides the next steps
- Specialist agents return results to the supervisor for further routing decisions

### Benefits of Supervisor Pattern

1. **Clear separation of concerns**: Each agent has a well-defined responsibility
2. **Centralized decision-making**: The supervisor maintains workflow logic
3. **Scalability**: Easy to add new specialist agents without changing existing ones
4. **Flexibility**: The supervisor can dynamically route based on ticket characteristics

## Agent Roles

### 1. Supervisor Agent
**Role**: Orchestrates the entire workflow and makes routing decisions

**Responsibilities**:
- Receives initial ticket information
- Analyzes specialist agent outputs
- Decides which specialist to invoke next
- Determines when to respond to the user or escalate
- Maintains overall workflow state

**LLM**: GPT-4o (requires complex reasoning)

### 2. Classifier Agent
**Role**: Analyzes and categorizes incoming tickets

**Responsibilities**:
- Classifies ticket type: technical, billing, account, experience, general
- Determines urgency level: low, medium, high
- Extracts key metadata (user intent, specific issues)
- Provides structured output for supervisor routing

**LLM**: GPT-4o-mini

**Output Schema**:
```json
{
  "ticket_type": "technical|billing|account|experience|general",
  "urgency": "low|medium|high",
  "user_intent": "string",
  "key_issues": ["issue1", "issue2"]
}
```

### 3. Knowledge Agent
**Role**: Retrieves relevant knowledge base articles using RAG

**Responsibilities**:
- Converts user query to embeddings
- Performs semantic search in vector database
- Returns relevant articles with confidence scores
- Determines if available knowledge is sufficient to answer

**LLM**: GPT-4o-mini

**Tools**: Vector store (FAISS) with OpenAI embeddings

**Output Schema**:
```json
{
  "articles_found": [
    {
      "article_id": "uuid",
      "title": "string",
      "content": "string",
      "relevance_score": 0.85
    }
  ],
  "confidence": 0.85,
  "can_answer": true
}
```

### 4. Action Agent
**Role**: Executes operations on user accounts and reservations

**Responsibilities**:
- Looks up user information
- Manages subscriptions (cancel, upgrade, downgrade)
- Handles reservations (list, cancel)
- Validates actions before execution
- Returns action results

**LLM**: GPT-4o-mini

**Tools**: CultPass MCP tools, UDA-Hub MCP tools

**Available Actions**:
- `lookup_user(user_id)`
- `get_subscription(user_id)`
- `cancel_subscription(user_id, reason)`
- `update_subscription_tier(user_id, new_tier)`
- `get_reservations(user_id)`
- `cancel_reservation(reservation_id)`
- `check_available_experiences()`

### 5. Escalation Agent
**Role**: Handles cases requiring human intervention

**Responsibilities**:
- Identifies low-confidence scenarios
- Prepares comprehensive summaries for human agents
- Updates ticket status to "escalated"
- Documents the reason for escalation

**LLM**: GPT-4o-mini

**Output Schema**:
```json
{
  "escalation_reason": "string",
  "summary": "string",
  "attempted_actions": ["action1", "action2"],
  "recommended_next_steps": "string"
}
```

## Workflow Diagram

```mermaid
graph TD
    Start([User Ticket]) --> Classifier[Classifier Agent]
    Classifier -->|Classification Result| Supervisor{Supervisor Agent}
    
    Supervisor -->|Need Knowledge| Knowledge[Knowledge Agent]
    Supervisor -->|Need Action| Action[Action Agent]
    Supervisor -->|Low Confidence| Escalation[Escalation Agent]
    
    Knowledge -->|Articles + Confidence| Supervisor
    Action -->|Action Result| Supervisor
    Escalation -->|Summary| End([Ticket Escalated])
    
    Supervisor -->|Can Resolve| Response[Generate Response]
    Supervisor -->|Need More Info| Knowledge
    Supervisor -->|Need Action| Action
    
    Response --> CheckResolved{Resolved?}
    CheckResolved -->|Yes| End2([Ticket Resolved])
    CheckResolved -->|No, Continue| Supervisor
```

## State Schema

The workflow maintains a shared state that flows between agents:

```python
class AgentState(TypedDict):
    # Message history
    messages: Annotated[list[BaseMessage], add_messages]
    
    # Ticket information
    ticket_id: str
    user_id: str
    account_id: str
    
    # Classification results
    classification: dict  # ticket_type, urgency, user_intent
    
    # Knowledge retrieval results
    knowledge_results: list[dict]  # articles with scores
    confidence: float  # overall confidence in resolution
    
    # Action tracking
    actions_taken: list[dict]  # log of executed actions
    
    # Workflow control
    next_agent: str  # which agent to invoke next
    escalated: bool  # whether ticket is escalated
    resolved: bool  # whether ticket is resolved
```

## Decision Flow

### 1. Initial Classification
```
User Ticket → Classifier → Supervisor
- Classifier analyzes ticket and extracts metadata
- Supervisor receives classification and decides routing
```

### 2. Routing Logic (Supervisor)

**Route to Knowledge Agent if**:
- Ticket type is: technical, general, or experience (informational)
- User is asking "how to" or "what is" questions
- No action required

**Route to Action Agent if**:
- Ticket type is: billing, account
- User requests specific action: cancel, upgrade, refund
- Classification includes action intent

**Route to Escalation Agent if**:
- Confidence < 0.7 after knowledge retrieval
- Action requires manual approval
- Complex or ambiguous ticket
- User explicitly requests human agent

### 3. Iterative Resolution

The supervisor can invoke multiple agents in sequence:
```
Classifier → Supervisor → Knowledge → Supervisor → Action → Supervisor → Response
```

For example:
1. User asks: "I want to cancel my subscription, but first tell me what I'll lose"
2. Classifier identifies: billing + informational intent
3. Supervisor routes to Knowledge Agent (get subscription benefits)
4. Supervisor routes to Action Agent (prepare to cancel)
5. Supervisor generates comprehensive response

## Confidence Scoring

**Threshold**: 0.7

- **≥ 0.7**: Auto-resolve with confidence
- **< 0.7**: Escalate to human agent

**Confidence Sources**:
1. Knowledge Agent: Similarity score from vector search
2. Action Agent: Success/failure of action execution
3. Supervisor: Overall assessment of resolution completeness

## Memory Strategy

### Short-Term Memory (Session)
- **Implementation**: LangGraph MemorySaver with thread_id
- **Scope**: Single conversation/ticket session
- **Purpose**: Maintain context within multi-turn interactions
- **Thread ID**: Bound to ticket_id

### Long-Term Memory (Cross-Session)
- **Implementation**: Vector database (FAISS)
- **Scope**: Historical tickets and resolutions
- **Purpose**: Learn from past interactions
- **Features**:
  - Store resolved tickets with embeddings
  - Retrieve similar past resolutions
  - Personalize responses based on user history

## Error Handling

### Agent Failures
- Each agent has try-catch blocks
- Failures logged and reported to supervisor
- Supervisor decides: retry, route to different agent, or escalate

### Tool Failures
- MCP tools return structured error responses
- Action agent validates before execution
- Critical failures trigger escalation

### LLM Failures
- Fallback to simpler prompts
- Timeout handling (30 seconds max)
- Rate limit handling with exponential backoff

## Logging and Observability

All agent interactions are logged:
1. **Agent invocations**: Which agent, when, input/output
2. **Routing decisions**: Supervisor's reasoning
3. **Tool usage**: Which tools called, parameters, results
4. **Confidence scores**: Track decision quality
5. **Escalations**: Reason and context

Log structure:
```python
{
    "timestamp": "ISO-8601",
    "ticket_id": "uuid",
    "agent": "supervisor|classifier|knowledge|action|escalation",
    "action": "invoked|completed|failed",
    "input": {...},
    "output": {...},
    "confidence": 0.85,
    "duration_ms": 234
}
```

## Extension Points

The architecture supports easy extension:

1. **New Agents**: Add specialist agents (e.g., Sentiment Analyzer, Priority Scorer)
2. **New Tools**: Add MCP servers for additional operations
3. **New Knowledge Sources**: Integrate multiple vector stores
4. **Custom Routing**: Modify supervisor logic for specific use cases

## Performance Considerations

- **Parallel Execution**: Where possible, agents can run in parallel (not implemented in initial version)
- **Caching**: Knowledge retrieval results cached per session
- **Streaming**: Responses streamed to user for better UX
- **Rate Limiting**: Controlled LLM API calls to manage costs


