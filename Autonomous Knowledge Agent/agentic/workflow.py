"""
UDA-Hub Workflow Orchestration using LangGraph.

This module implements the supervisor pattern for multi-agent ticket resolution.
"""

from typing import Annotated, TypedDict
from langchain_core.messages import BaseMessage
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver

# Import agent creators
from agentic.agents.supervisor import create_supervisor_node, route_after_supervisor
from agentic.agents.classifier import create_classifier_node
from agentic.agents.knowledge_agent import create_knowledge_node
from agentic.agents.action_agent import create_action_node
from agentic.agents.escalation_agent import create_escalation_node


class AgentState(TypedDict):
    """
    State schema for the multi-agent workflow.
    
    This state is shared across all agents and persists throughout the conversation.
    """
    # Message history
    messages: Annotated[list[BaseMessage], add_messages]
    
    # Ticket information
    ticket_id: str
    user_id: str
    account_id: str
    external_user_id: str
    
    # Classification results
    classification: dict  # {ticket_type, urgency, user_intent, key_issues}
    
    # Knowledge retrieval results
    knowledge_results: list[dict]  # List of articles with scores
    confidence: float  # Overall confidence in resolution
    
    # Action tracking
    actions_taken: list[dict]  # Log of executed actions
    
    # Workflow control
    next_agent: str  # Which agent to invoke next
    supervisor_reasoning: str  # Supervisor's routing reasoning
    
    # Escalation tracking
    escalated: bool  # Whether ticket has been escalated
    escalation_reason: str  # Reason for escalation
    escalation_summary: str  # Full escalation summary
    
    # Resolution tracking
    resolved: bool  # Whether ticket is resolved


def create_workflow():
    """
    Create the LangGraph workflow with supervisor pattern.
    
    Returns:
        Compiled workflow graph
    """
    # Initialize the graph
    workflow = StateGraph(AgentState)
    
    # Create agent nodes
    classifier_node = create_classifier_node()
    supervisor_node = create_supervisor_node()
    knowledge_node = create_knowledge_node()
    action_node = create_action_node()
    escalation_node = create_escalation_node()
    
    # Add nodes to the graph
    workflow.add_node("classifier", classifier_node)
    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("knowledge_agent", knowledge_node)
    workflow.add_node("action_agent", action_node)
    workflow.add_node("escalation_agent", escalation_node)
    
    # Set entry point
    workflow.set_entry_point("classifier")
    
    # Define edges
    # 1. Classifier always goes to Supervisor
    workflow.add_edge("classifier", "supervisor")
    
    # 2. Supervisor routes conditionally based on decision
    workflow.add_conditional_edges(
        "supervisor",
        route_after_supervisor,
        {
            "knowledge_agent": "knowledge_agent",
            "action_agent": "action_agent",
            "escalation_agent": "escalation_agent",
            "END": END
        }
    )
    
    # 3. Specialist agents return to Supervisor for next decision
    workflow.add_edge("knowledge_agent", "supervisor")
    workflow.add_edge("action_agent", "supervisor")
    
    # 4. Escalation agent ends the workflow
    workflow.add_edge("escalation_agent", END)
    
    return workflow


def compile_workflow(checkpointer=None):
    """
    Compile the workflow graph with checkpointer for memory.
    
    Args:
        checkpointer: LangGraph checkpointer for state persistence
        
    Returns:
        Compiled workflow graph ready for execution
    """
    workflow = create_workflow()
    
    # Use MemorySaver if no checkpointer provided
    if checkpointer is None:
        checkpointer = MemorySaver()
    
    # Compile the graph
    compiled_workflow = workflow.compile(checkpointer=checkpointer)
    
    return compiled_workflow


# Create the default orchestrator instance
orchestrator = compile_workflow()


def invoke_workflow(
    user_message: str,
    ticket_id: str,
    user_id: str = None,
    account_id: str = "cultpass",
    external_user_id: str = None
) -> dict:
    """
    Invoke the workflow with a user message.
    
    Args:
        user_message: User's support ticket message
        ticket_id: Unique ticket ID (used as thread_id for memory)
        user_id: Internal UDA-Hub user_id
        account_id: Account identifier (default: "cultpass")
        external_user_id: External user ID from client system
        
    Returns:
        Final state after workflow execution
        
    Example:
        >>> result = invoke_workflow(
        ...     user_message="I can't log in to my account",
        ...     ticket_id="ticket-001",
        ...     external_user_id="a4ab87"
        ... )
        >>> print(result["messages"][-1].content)
    """
    from langchain_core.messages import HumanMessage
    
    # Build initial state
    initial_state = {
        "messages": [HumanMessage(content=user_message)],
        "ticket_id": ticket_id,
        "user_id": user_id or "",
        "account_id": account_id,
        "external_user_id": external_user_id or "",
        "classification": {},
        "knowledge_results": [],
        "confidence": 0.0,
        "actions_taken": [],
        "next_agent": "",
        "supervisor_reasoning": "",
        "escalated": False,
        "escalation_reason": "",
        "escalation_summary": "",
        "resolved": False
    }
    
    # Configure with thread_id for memory
    config = {
        "configurable": {
            "thread_id": ticket_id
        }
    }
    
    # Execute workflow
    final_state = orchestrator.invoke(initial_state, config)
    
    return final_state


def stream_workflow(
    user_message: str,
    ticket_id: str,
    user_id: str = None,
    account_id: str = "cultpass",
    external_user_id: str = None
):
    """
    Stream the workflow execution for real-time updates.
    
    Args:
        user_message: User's support ticket message
        ticket_id: Unique ticket ID
        user_id: Internal UDA-Hub user_id
        account_id: Account identifier
        external_user_id: External user ID
        
    Yields:
        State updates as workflow progresses
        
    Example:
        >>> for update in stream_workflow("Cancel my subscription", "ticket-002"):
        ...     print(update)
    """
    from langchain_core.messages import HumanMessage
    
    initial_state = {
        "messages": [HumanMessage(content=user_message)],
        "ticket_id": ticket_id,
        "user_id": user_id or "",
        "account_id": account_id,
        "external_user_id": external_user_id or "",
        "classification": {},
        "knowledge_results": [],
        "confidence": 0.0,
        "actions_taken": [],
        "next_agent": "",
        "supervisor_reasoning": "",
        "escalated": False,
        "escalation_reason": "",
        "escalation_summary": "",
        "resolved": False
    }
    
    config = {
        "configurable": {
            "thread_id": ticket_id
        }
    }
    
    # Stream workflow execution
    for state_update in orchestrator.stream(initial_state, config):
        yield state_update


def get_workflow_history(ticket_id: str):
    """
    Retrieve workflow execution history for a ticket.
    
    Args:
        ticket_id: Ticket ID to retrieve history for
        
    Returns:
        List of state snapshots from workflow execution
        
    Example:
        >>> history = get_workflow_history("ticket-001")
        >>> for snapshot in history:
        ...     print(snapshot.values["next_agent"])
    """
    config = {
        "configurable": {
            "thread_id": ticket_id
        }
    }
    
    history = list(orchestrator.get_state_history(config))
    return history


if __name__ == "__main__":
    # Example usage
    print("UDA-Hub Workflow Orchestrator")
    print("=" * 50)
    
    # Test workflow
    result = invoke_workflow(
        user_message="How do I cancel my subscription?",
        ticket_id="test-001",
        external_user_id="f556c0"
    )
    
    print("\nFinal State:")
    print(f"Classification: {result['classification']}")
    print(f"Confidence: {result['confidence']}")
    print(f"Escalated: {result['escalated']}")
    print(f"\nFinal Response:")
    print(result['messages'][-1].content)
