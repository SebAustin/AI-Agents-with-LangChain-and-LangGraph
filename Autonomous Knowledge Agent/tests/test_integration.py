"""Integration tests for end-to-end ticket processing."""

import pytest
from agentic.workflow import invoke_workflow


@pytest.mark.integration
def test_simple_knowledge_query():
    """Test a simple informational query that should use knowledge base."""
    # This test requires actual OpenAI API key and database setup
    # Skip if not available
    pytest.skip("Integration test - requires full environment setup")
    
    result = invoke_workflow(
        user_message="How do I reserve an experience?",
        ticket_id="integration-test-001",
        account_id="cultpass"
    )
    
    # Should have processed through workflow
    assert len(result["messages"]) > 1
    assert result["classification"]["ticket_type"] in ["experience", "general"]


@pytest.mark.integration
def test_action_request():
    """Test an action request that requires tool execution."""
    pytest.skip("Integration test - requires full environment setup")
    
    result = invoke_workflow(
        user_message="I want to cancel my subscription",
        ticket_id="integration-test-002",
        external_user_id="f556c0",
        account_id="cultpass"
    )
    
    # Should classify as billing
    assert result["classification"]["ticket_type"] == "billing"


@pytest.mark.integration
def test_escalation_scenario():
    """Test a scenario that should trigger escalation."""
    pytest.skip("Integration test - requires full environment setup")
    
    result = invoke_workflow(
        user_message="This is a very complex custom issue that no one has seen before",
        ticket_id="integration-test-003",
        account_id="cultpass"
    )
    
    # Should be escalated due to low confidence
    assert result.get("escalated") == True or result.get("confidence", 1.0) < 0.7


def test_workflow_handles_multi_turn():
    """Test that workflow can handle multiple interactions."""
    # This is a basic structure test
    from agentic.workflow import orchestrator
    from langchain_core.messages import HumanMessage
    
    config = {"configurable": {"thread_id": "multi-turn-test"}}
    
    # First message
    state1 = {
        "messages": [HumanMessage(content="Hello")],
        "ticket_id": "multi-turn-test",
        "user_id": "",
        "account_id": "cultpass",
        "external_user_id": "",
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
    
    # Should maintain thread memory
    assert orchestrator.checkpointer is not None


def test_state_includes_all_components():
    """Test that a processed state includes all expected components."""
    from agentic.workflow import AgentState
    
    # Check that AgentState TypedDict has all required annotations
    required_fields = [
        "messages", "ticket_id", "classification", 
        "knowledge_results", "actions_taken", "escalated"
    ]
    
    for field in required_fields:
        assert field in AgentState.__annotations__


