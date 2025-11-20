# Tools Documentation

## Overview

UDA-Hub uses FastMCP (Model Context Protocol) to create modular, reusable tools that agents can invoke to perform operations. MCP provides a standardized interface for tool creation and integration with LangChain agents.

## Why MCP?

### Benefits of FastMCP

1. **Standardization**: Consistent tool interface across all operations
2. **Type Safety**: Automatic validation of inputs and outputs
3. **Documentation**: Self-documenting tools with schemas
4. **Testability**: Easy to test tools independently
5. **Modularity**: Tools can be developed and deployed separately
6. **Interoperability**: Works with multiple AI frameworks (LangChain, LlamaIndex, etc.)

### MCP vs. Regular Functions

| Aspect | Regular Functions | MCP Tools |
|--------|-------------------|-----------|
| Type Checking | Manual | Automatic |
| Documentation | Docstrings only | Schema + Docstrings |
| Validation | Manual | Built-in |
| Error Handling | Custom | Standardized |
| Discovery | Manual imports | Auto-discovery |
| Testing | Standard pytest | MCP test tools |

## Tool Architecture

### Three MCP Servers

```
UDA-Hub Tools
├── CultPass Tools Server
│   └── External database operations
├── UDA-Hub Tools Server
│   └── Internal platform operations
└── Knowledge Tools Server
    └── Knowledge base operations
```

## 1. CultPass Tools Server

**File**: `solution/agentic/tools/cultpass_tools_server.py`

**Purpose**: Interface with CultPass external database for customer account operations

**Database**: `data/external/cultpass.db`

### Tools

#### 1.1 lookup_user

**Description**: Retrieve user information by user ID

**Input**:
```python
{
    "user_id": str  # CultPass user ID
}
```

**Output**:
```python
{
    "user_id": str,
    "full_name": str,
    "email": str,
    "is_blocked": bool,
    "created_at": str  # ISO format
}
```

**Example**:
```python
result = lookup_user(user_id="a4ab87")
# Returns: {"user_id": "a4ab87", "full_name": "Alice Kingsley", ...}
```

**Error Cases**:
- User not found: Returns `{"error": "User not found"}`
- Database error: Returns `{"error": "Database connection failed"}`

#### 1.2 get_subscription

**Description**: Get subscription details for a user

**Input**:
```python
{
    "user_id": str  # CultPass user ID
}
```

**Output**:
```python
{
    "subscription_id": str,
    "user_id": str,
    "status": str,  # "active" | "cancelled"
    "tier": str,    # "basic" | "premium"
    "monthly_quota": int,
    "started_at": str,
    "ended_at": str | None
}
```

**Example**:
```python
result = get_subscription(user_id="a4ab87")
# Returns: {"subscription_id": "bfa31c", "status": "cancelled", ...}
```

#### 1.3 cancel_subscription

**Description**: Cancel a user's subscription

**Input**:
```python
{
    "user_id": str,
    "reason": str  # Cancellation reason
}
```

**Output**:
```python
{
    "success": bool,
    "message": str,
    "subscription_id": str,
    "ended_at": str  # ISO format
}
```

**Business Rules**:
- Cannot cancel already cancelled subscription
- Cannot cancel if user is blocked
- Cancellation takes effect immediately
- User keeps access until end of billing period (not implemented yet)

**Example**:
```python
result = cancel_subscription(
    user_id="f556c0",
    reason="User requested cancellation"
)
# Returns: {"success": true, "message": "Subscription cancelled", ...}
```

#### 1.4 update_subscription_tier

**Description**: Upgrade or downgrade subscription tier

**Input**:
```python
{
    "user_id": str,
    "new_tier": str  # "basic" | "premium"
}
```

**Output**:
```python
{
    "success": bool,
    "message": str,
    "old_tier": str,
    "new_tier": str,
    "monthly_quota": int  # Updated quota
}
```

**Business Rules**:
- Premium: 8 experiences per month
- Basic: 4 experiences per month
- Tier change is immediate
- Cannot change tier on cancelled subscription

**Example**:
```python
result = update_subscription_tier(user_id="f556c0", new_tier="premium")
# Returns: {"success": true, "old_tier": "basic", "new_tier": "premium", ...}
```

#### 1.5 get_reservations

**Description**: List all reservations for a user

**Input**:
```python
{
    "user_id": str
}
```

**Output**:
```python
{
    "reservations": [
        {
            "reservation_id": str,
            "experience_id": str,
            "experience_title": str,
            "experience_location": str,
            "when": str,  # ISO format
            "status": str  # "reserved" | "cancelled" | "completed"
        }
    ]
}
```

**Example**:
```python
result = get_reservations(user_id="a4ab87")
# Returns: {"reservations": [{"reservation_id": "abc123", ...}, ...]}
```

#### 1.6 cancel_reservation

**Description**: Cancel a specific reservation

**Input**:
```python
{
    "reservation_id": str
}
```

**Output**:
```python
{
    "success": bool,
    "message": str,
    "reservation_id": str,
    "refund_quota": bool  # Whether quota slot was refunded
}
```

**Business Rules**:
- Can only cancel "reserved" status
- Cannot cancel within 24 hours of event (not implemented yet)
- Quota slot is refunded to user

**Example**:
```python
result = cancel_reservation(reservation_id="abc123")
# Returns: {"success": true, "refund_quota": true, ...}
```

#### 1.7 check_available_experiences

**Description**: List all available experiences with slots

**Input**: None

**Output**:
```python
{
    "experiences": [
        {
            "experience_id": str,
            "title": str,
            "description": str,
            "location": str,
            "when": str,  # ISO format
            "slots_available": int,
            "is_premium": bool
        }
    ]
}
```

**Example**:
```python
result = check_available_experiences()
# Returns: {"experiences": [{"experience_id": "77cb90", ...}, ...]}
```

## 2. UDA-Hub Tools Server

**File**: `solution/agentic/tools/udahub_tools_server.py`

**Purpose**: Internal UDA-Hub platform operations for ticket management

**Database**: `data/core/udahub.db`

### Tools

#### 2.1 get_ticket_history

**Description**: Retrieve past tickets for a user

**Input**:
```python
{
    "user_id": str,  # UDA-Hub internal user_id (not external_user_id)
    "limit": int = 10
}
```

**Output**:
```python
{
    "tickets": [
        {
            "ticket_id": str,
            "created_at": str,
            "status": str,
            "main_issue_type": str,
            "message_count": int,
            "resolved": bool
        }
    ]
}
```

**Use Cases**:
- Check if user has had similar issues before
- Provide context to agents about user history
- Identify repeat issues

**Example**:
```python
result = get_ticket_history(user_id="a104aa35-5f37-4230-b247-21d24961e526")
# Returns: {"tickets": [{"ticket_id": "...", "status": "resolved", ...}]}
```

#### 2.2 update_ticket_status

**Description**: Update ticket metadata status

**Input**:
```python
{
    "ticket_id": str,
    "status": str,  # "open" | "in_progress" | "resolved" | "escalated"
    "main_issue_type": str = None  # Optional
}
```

**Output**:
```python
{
    "success": bool,
    "ticket_id": str,
    "old_status": str,
    "new_status": str
}
```

**Status Flow**:
```
open → in_progress → resolved
             ↓
         escalated
```

**Example**:
```python
result = update_ticket_status(
    ticket_id="uuid-1234",
    status="resolved",
    main_issue_type="billing"
)
# Returns: {"success": true, "old_status": "in_progress", ...}
```

#### 2.3 add_ticket_message

**Description**: Add a message to a ticket conversation

**Input**:
```python
{
    "ticket_id": str,
    "role": str,  # "user" | "agent" | "ai" | "system"
    "content": str
}
```

**Output**:
```python
{
    "success": bool,
    "message_id": str,
    "ticket_id": str,
    "created_at": str
}
```

**Use Cases**:
- Log AI agent responses
- Record system actions
- Store escalation notes

**Example**:
```python
result = add_ticket_message(
    ticket_id="uuid-1234",
    role="ai",
    content="I've cancelled your subscription as requested."
)
# Returns: {"success": true, "message_id": "msg-5678", ...}
```

#### 2.4 search_long_term_memory

**Description**: Semantic search of past ticket resolutions

**Input**:
```python
{
    "user_id": str = None,  # Optional: filter by user
    "query": str,
    "top_k": int = 3
}
```

**Output**:
```python
{
    "similar_tickets": [
        {
            "ticket_id": str,
            "user_id": str,
            "query": str,
            "resolution": str,
            "similarity_score": float,
            "resolved_at": str
        }
    ]
}
```

**Use Cases**:
- Find how similar issues were resolved
- Learn from past successful resolutions
- Personalize based on user history

**Example**:
```python
result = search_long_term_memory(
    query="can't log in to account",
    top_k=3
)
# Returns: {"similar_tickets": [{"ticket_id": "...", "resolution": "...", ...}]}
```

## 3. Knowledge Tools Server

**File**: `solution/agentic/tools/knowledge_tools_server.py`

**Purpose**: Knowledge base search and retrieval using RAG

### Tools

#### 3.1 search_knowledge_base

**Description**: Semantic search of knowledge base articles

**Input**:
```python
{
    "query": str,
    "top_k": int = 5,
    "score_threshold": float = 0.7,
    "tags": str = None  # Optional: filter by tags
}
```

**Output**:
```python
{
    "articles": [
        {
            "article_id": str,
            "title": str,
            "content": str,
            "tags": str,
            "relevance_score": float
        }
    ],
    "confidence": float,
    "num_results": int
}
```

**Example**:
```python
result = search_knowledge_base(
    query="How do I cancel my subscription?",
    top_k=3
)
# Returns: {"articles": [...], "confidence": 0.85, "num_results": 3}
```

#### 3.2 get_article_by_id

**Description**: Retrieve a specific article by ID

**Input**:
```python
{
    "article_id": str
}
```

**Output**:
```python
{
    "article_id": str,
    "title": str,
    "content": str,
    "tags": str,
    "created_at": str,
    "updated_at": str
}
```

**Use Cases**:
- Fetch full article after search
- Reference specific article in response
- Verify article content

**Example**:
```python
result = get_article_by_id(article_id="21e466ef-11a9-4637-b970-859fcc89cff0")
# Returns: {"title": "How to Reserve a Spot for an Event", ...}
```

## MCP Adapter

**File**: `solution/agentic/tools/mcp_adapter.py`

**Purpose**: Convert MCP servers to LangChain tools

### Implementation

```python
from fastmcp import FastMCP
from langchain.tools import StructuredTool
from langchain_mcp_adapters import MCPServerAdapter

def create_langchain_tools_from_mcp(mcp_server: FastMCP) -> list[StructuredTool]:
    """
    Convert MCP server tools to LangChain StructuredTools.
    
    Args:
        mcp_server: FastMCP server instance
        
    Returns:
        List of LangChain StructuredTool instances
    """
    adapter = MCPServerAdapter(mcp_server)
    tools = adapter.get_tools()
    return tools
```

### Usage in Agents

```python
# Initialize MCP servers
cultpass_server = initialize_cultpass_server()
udahub_server = initialize_udahub_server()
knowledge_server = initialize_knowledge_server()

# Convert to LangChain tools
cultpass_tools = create_langchain_tools_from_mcp(cultpass_server)
udahub_tools = create_langchain_tools_from_mcp(udahub_server)
knowledge_tools = create_langchain_tools_from_mcp(knowledge_server)

# Provide to agents
action_agent = create_action_agent(
    tools=cultpass_tools + udahub_tools
)

knowledge_agent = create_knowledge_agent(
    tools=knowledge_tools
)
```

## Tool Selection Strategy

### By Agent

| Agent | Available Tools | Reason |
|-------|----------------|--------|
| Supervisor | None | Decision-making only |
| Classifier | None | Classification only |
| Knowledge Agent | Knowledge Tools | Needs KB access |
| Action Agent | CultPass + UDA-Hub Tools | Needs DB operations |
| Escalation Agent | UDA-Hub Tools | Needs to update ticket status |

### Tool Access Control

```python
# Action agent gets different tools based on ticket type
def get_tools_for_action_agent(ticket_type: str) -> list:
    if ticket_type == "billing":
        return [
            get_subscription,
            cancel_subscription,
            update_subscription_tier
        ]
    elif ticket_type == "experience":
        return [
            get_reservations,
            cancel_reservation,
            check_available_experiences
        ]
    elif ticket_type == "account":
        return [
            lookup_user,
            get_subscription
        ]
    else:
        return [lookup_user]  # Read-only access
```

## Error Handling

### Standardized Error Format

All MCP tools return errors in consistent format:

```python
{
    "error": str,  # Error message
    "error_code": str,  # Machine-readable code
    "details": dict = None  # Optional details
}
```

**Error Codes**:
- `NOT_FOUND`: Resource doesn't exist
- `VALIDATION_ERROR`: Invalid input parameters
- `PERMISSION_DENIED`: Action not allowed
- `DATABASE_ERROR`: Database operation failed
- `ALREADY_EXISTS`: Resource already exists
- `INVALID_STATE`: Operation not valid in current state

### Error Handling in Agents

```python
def action_agent_with_error_handling(state: AgentState):
    result = cancel_subscription(user_id="123", reason="user request")
    
    if "error" in result:
        if result["error_code"] == "INVALID_STATE":
            # Subscription already cancelled
            return respond("Your subscription is already cancelled.")
        elif result["error_code"] == "NOT_FOUND":
            # User not found
            return escalate("Unable to find user account.")
        else:
            # Generic error
            return escalate(f"An error occurred: {result['error']}")
    
    # Success
    return respond(f"Successfully cancelled subscription {result['subscription_id']}")
```

## Testing Tools

### Unit Tests

```python
import pytest
from agentic.tools.cultpass_tools_server import lookup_user

def test_lookup_user_success():
    result = lookup_user(user_id="a4ab87")
    assert result["user_id"] == "a4ab87"
    assert result["email"] == "alice.kingsley@wonderland.com"
    assert "error" not in result

def test_lookup_user_not_found():
    result = lookup_user(user_id="nonexistent")
    assert "error" in result
    assert result["error_code"] == "NOT_FOUND"
```

### Integration Tests

```python
def test_full_cancellation_workflow():
    # 1. Lookup user
    user = lookup_user(user_id="f556c0")
    assert user["full_name"] == "Bob Stone"
    
    # 2. Get subscription
    subscription = get_subscription(user_id="f556c0")
    assert subscription["status"] == "active"
    
    # 3. Cancel subscription
    result = cancel_subscription(user_id="f556c0", reason="test")
    assert result["success"] == True
    
    # 4. Verify cancellation
    subscription = get_subscription(user_id="f556c0")
    assert subscription["status"] == "cancelled"
```

## Performance Considerations

### Database Connection Pooling

```python
from sqlalchemy import create_engine
from sqlalchemy.pool import QueuePool

# Create engine with connection pool
engine = create_engine(
    "sqlite:///data/external/cultpass.db",
    poolclass=QueuePool,
    pool_size=5,
    max_overflow=10
)
```

### Caching

```python
from functools import lru_cache

@lru_cache(maxsize=100)
def get_cached_user(user_id: str):
    """Cache user lookups to reduce DB hits."""
    return lookup_user(user_id)
```

### Async Operations (Future Enhancement)

```python
async def cancel_subscription_async(user_id: str, reason: str):
    """Async version for better performance."""
    async with get_async_session() as session:
        result = await session.execute(...)
        return result
```

## Security Considerations

1. **Input Validation**: All inputs validated by MCP schemas
2. **SQL Injection**: Using SQLAlchemy ORM prevents SQL injection
3. **Access Control**: Tools check user permissions before operations
4. **Audit Logging**: All tool invocations logged
5. **Rate Limiting**: Prevent abuse of cancellation/update operations
6. **Data Privacy**: PII handled according to privacy policy

## Monitoring and Logging

### Tool Usage Metrics

```python
{
    "tool_name": "cancel_subscription",
    "invoked_at": "2024-01-15T10:30:00Z",
    "agent": "action_agent",
    "ticket_id": "uuid-1234",
    "input": {"user_id": "f556c0", "reason": "..."},
    "output": {"success": true, ...},
    "duration_ms": 45,
    "error": None
}
```

### Key Metrics

1. **Tool Invocation Rate**: Calls per minute
2. **Success Rate**: % of successful tool calls
3. **Error Rate**: % of failed tool calls by error type
4. **Latency**: Average tool execution time
5. **Most Used Tools**: Top 5 most frequently called


