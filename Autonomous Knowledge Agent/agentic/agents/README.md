# Agents Module

This directory contains the specialized agents for the UDA-Hub multi-agent system.

## Agents

### Classifier Agent (`classifier.py`)
Analyzes incoming support tickets and classifies them by type, urgency, and user intent.

**Outputs**: 
- `ticket_type`: technical, billing, account, experience, general
- `urgency`: low, medium, high
- `user_intent`: Brief description of what the user wants
- `key_issues`: List of identified issues

### Supervisor Agent (`supervisor.py`)
Orchestrates the workflow by making routing decisions based on ticket classification and agent outputs.

**Routing Logic**:
- Routes to Knowledge Agent for informational queries
- Routes to Action Agent for operation requests
- Routes to Escalation Agent for complex/low-confidence scenarios
- Can invoke agents iteratively based on results

### Knowledge Agent (`knowledge_agent.py`)
Searches the knowledge base using RAG and provides information-based responses.

**Capabilities**:
- Semantic search using FAISS vector store
- Confidence scoring for retrieval quality
- Article citation in responses
- Synthesizes information from multiple articles

### Action Agent (`action_agent.py`)
Executes operations on user accounts, subscriptions, and reservations using MCP tools.

**Available Actions**:
- User lookup and account information
- Subscription management (cancel, upgrade/downgrade)
- Reservation management (list, cancel)
- Ticket status updates

### Escalation Agent (`escalation_agent.py`)
Handles tickets that require human intervention and prepares comprehensive summaries.

**Escalation Criteria**:
- Low confidence from knowledge retrieval (< 0.7)
- Action execution failures
- User explicitly requests human agent
- Complex multi-faceted issues

## Usage

Agents are integrated into the workflow via `agentic/workflow.py`. Each agent is created using its respective `create_*_node()` function:

```python
from agentic.agents import (
    create_classifier_node,
    create_supervisor_node,
    create_knowledge_node,
    create_action_node,
    create_escalation_node
)

classifier = create_classifier_node()
supervisor = create_supervisor_node()
# ... etc
```

## Agent State

All agents share a common state schema defined in `workflow.py`:

- `messages`: Conversation history
- `classification`: Ticket classification results
- `knowledge_results`: Retrieved articles
- `confidence`: Overall confidence score
- `actions_taken`: Log of executed actions
- `escalated`: Whether ticket has been escalated
- And more...

See `architecture.md` for detailed documentation.
