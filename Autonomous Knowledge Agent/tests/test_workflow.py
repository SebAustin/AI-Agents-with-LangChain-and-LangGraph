"""Tests for workflow orchestration."""

import pytest
from agentic.workflow import create_workflow, compile_workflow, AgentState


def test_create_workflow():
    """Test workflow graph creation."""
    workflow = create_workflow()
    
    # Should have the correct nodes
    assert "classifier" in workflow.nodes
    assert "supervisor" in workflow.nodes
    assert "knowledge_agent" in workflow.nodes
    assert "action_agent" in workflow.nodes
    assert "escalation_agent" in workflow.nodes


def test_compile_workflow():
    """Test workflow compilation."""
    compiled = compile_workflow()
    
    # Should be compiled and ready to invoke
    assert compiled is not None
    assert hasattr(compiled, 'invoke')
    assert hasattr(compiled, 'stream')


def test_agent_state_schema():
    """Test that AgentState has required fields."""
    # Check that the TypedDict has expected keys
    expected_keys = [
        "messages", "ticket_id", "user_id", "account_id",
        "classification", "knowledge_results", "confidence",
        "actions_taken", "next_agent", "escalated"
    ]
    
    # AgentState annotations should contain these keys
    annotations = AgentState.__annotations__
    for key in expected_keys:
        assert key in annotations, f"Missing required state field: {key}"


def test_workflow_state_persistence():
    """Test that workflow maintains state between nodes."""
    from langchain_core.messages import HumanMessage
    from langgraph.checkpoint.memory import MemorySaver
    
    workflow = compile_workflow(checkpointer=MemorySaver())
    
    initial_state = {
        "messages": [HumanMessage(content="Test message")],
        "ticket_id": "test-123",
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
    
    config = {"configurable": {"thread_id": "test-123"}}
    
    # Should be able to invoke without errors
    # (May not complete fully without actual LLM, but structure should work)
    try:
        result = workflow.invoke(initial_state, config)
        assert "messages" in result
        assert "classification" in result
    except Exception as e:
        # If it fails due to API keys, that's expected in testing
        if "OPENAI_API_KEY" not in str(e):
            raise


