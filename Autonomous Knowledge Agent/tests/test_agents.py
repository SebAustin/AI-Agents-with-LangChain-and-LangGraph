"""Tests for individual agents."""

import pytest
from langchain_core.messages import HumanMessage, AIMessage
from agentic.agents.classifier import create_classifier_node
from agentic.agents.supervisor import create_supervisor_node, route_after_supervisor


def test_classifier_node_basic(sample_agent_state):
    """Test classifier node with basic input."""
    classifier = create_classifier_node()
    
    state = {
        **sample_agent_state,
        "messages": [HumanMessage(content="I can't log in to my account")]
    }
    
    result = classifier(state)
    
    # Should have classification
    assert "classification" in result
    assert result["classification"].get("ticket_type") in [
        "technical", "billing", "account", "experience", "general"
    ]
    assert result["classification"].get("urgency") in ["low", "medium", "high"]


def test_supervisor_routing_logic(sample_agent_state):
    """Test supervisor routing decisions."""
    # State after classification with technical issue
    state = {
        **sample_agent_state,
        "classification": {
            "ticket_type": "technical",
            "urgency": "medium",
            "user_intent": "Login help"
        },
        "messages": [
            HumanMessage(content="I can't log in"),
            AIMessage(content="[CLASSIFIER] Classified as technical")
        ]
    }
    
    # Route should be determined
    next_node = route_after_supervisor({"next_agent": "knowledge"})
    assert next_node == "knowledge_agent"
    
    next_node = route_after_supervisor({"next_agent": "action"})
    assert next_node == "action_agent"
    
    next_node = route_after_supervisor({"next_agent": "escalation"})
    assert next_node == "escalation_agent"
    
    next_node = route_after_supervisor({"next_agent": "FINISH"})
    assert next_node == "END"


def test_classifier_handles_empty_messages():
    """Test classifier handles edge case of no messages."""
    classifier = create_classifier_node()
    
    state = {
        "messages": [],
        "classification": {}
    }
    
    result = classifier(state)
    
    # Should still return valid classification (fallback)
    assert "classification" in result
    assert result["classification"]["ticket_type"] == "general"


def test_escalation_node_basic(sample_agent_state):
    """Test escalation node."""
    from agentic.agents.escalation_agent import create_escalation_node
    
    escalation = create_escalation_node()
    
    state = {
        **sample_agent_state,
        "classification": {
            "ticket_type": "billing",
            "urgency": "high",
            "user_intent": "Urgent billing issue"
        },
        "confidence": 0.3,  # Low confidence
        "knowledge_results": []
    }
    
    result = escalation(state)
    
    # Should mark as escalated
    assert result.get("escalated") == True
    assert result.get("escalation_reason")
    assert len(result["messages"]) > len(state["messages"])


