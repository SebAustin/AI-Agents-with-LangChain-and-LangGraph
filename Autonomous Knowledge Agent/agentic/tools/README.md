# Tools Module

This directory contains FastMCP server-based tools for agent operations.

## MCP Servers

### CultPass Tools Server (`cultpass_tools_server.py`)
Interfaces with the CultPass external database for customer account operations.

**Tools**:
- `lookup_user(user_id)`: Get user information
- `get_subscription(user_id)`: Get subscription details
- `cancel_subscription(user_id, reason)`: Cancel subscription
- `update_subscription_tier(user_id, new_tier)`: Upgrade/downgrade
- `get_reservations(user_id)`: List user reservations
- `cancel_reservation(reservation_id)`: Cancel specific reservation
- `check_available_experiences()`: List available experiences

**Database**: `data/external/cultpass.db`

### UDA-Hub Tools Server (`udahub_tools_server.py`)
Interfaces with the UDA-Hub internal database for ticket management.

**Tools**:
- `get_ticket_history(user_id, limit)`: Retrieve past tickets
- `update_ticket_status(ticket_id, status, main_issue_type)`: Update ticket
- `add_ticket_message(ticket_id, role, content)`: Add message to ticket
- `get_ticket_details(ticket_id)`: Get full ticket information
- `create_user_if_not_exists(account_id, external_user_id, user_name)`: Create user

**Database**: `data/core/udahub.db`

### Knowledge Tools Server (`knowledge_tools_server.py`)
Provides knowledge base search capabilities using RAG.

**Tools**:
- `search_knowledge_base(query, top_k, score_threshold, tags)`: Semantic search
- `get_article_by_id(article_id)`: Get specific article
- `list_all_articles(account_id)`: List all articles
- `refresh_vector_store()`: Rebuild vector index

**Vector Store**: `data/vector_stores/knowledge_base/`

## MCP Adapter

The `mcp_adapter.py` module converts FastMCP tools to LangChain tools:

```python
from agentic.tools.mcp_adapter import initialize_all_tools, get_tools_for_agent

# Get all tools categorized
all_tools = initialize_all_tools()

# Get tools for specific agent type
knowledge_tools = get_tools_for_agent("knowledge")
action_tools = get_tools_for_agent("action")
```

## Error Handling

All tools return standardized error formats:

```python
{
    "error": "Error message",
    "error_code": "NOT_FOUND | VALIDATION_ERROR | DATABASE_ERROR | ..."
}
```

## Usage Example

```python
from agentic.tools.cultpass_tools_server import get_subscription

result = get_subscription(user_id="f556c0")
if "error" not in result:
    print(f"Status: {result['status']}, Tier: {result['tier']}")
else:
    print(f"Error: {result['error']}")
```

See `tools_documentation.md` in the design directory for comprehensive documentation.
