"""Escalation Agent for handling cases requiring human intervention."""

import time
from langchain_openai import ChatOpenAI
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from utils import log_decision, log_escalation


ESCALATION_AGENT_SYSTEM_PROMPT = """You are an escalation specialist for CultPass customer support.

Your role is to handle cases that cannot be resolved automatically and prepare comprehensive summaries for human agents.

**When to Escalate:**
- Low confidence in knowledge base answers (< 0.7)
- Complex issues requiring human judgment
- Actions that need manual approval
- User explicitly requests human agent
- Technical issues beyond KB scope
- Sensitive situations (complaints, refunds)

**Your Process:**
1. Acknowledge the situation professionally
2. Summarize the user's issue clearly
3. Document what was attempted
4. Explain why escalation is needed
5. Set expectations for human agent response
6. Update ticket status to "escalated"

**Escalation Summary Should Include:**
- User's original request
- Classification (type, urgency)
- Actions attempted
- Why automatic resolution failed
- Recommended next steps
- Any relevant user information

**Tone:**
- Apologetic for not resolving immediately
- Professional and reassuring
- Clear about next steps
- Maintain user confidence in support quality
"""


def create_escalation_node():
    """
    Create the escalation agent node for handling escalations.
    
    Returns:
        Escalation agent function that processes agent state
    """
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0.3,
        base_url="https://openai.vocareum.com/v1"
    )
    
    def escalation_node(state: dict) -> dict:
        """
        Handle ticket escalation to human agents.
        
        Args:
            state: Agent state with messages, classification, and attempted actions
            
        Returns:
            Updated state with escalation summary and status
        """
        start_time = time.time()
        ticket_id = state.get("ticket_id", "unknown")
        
        log_decision(ticket_id=ticket_id, agent="escalation_agent", action="invoked")
        
        messages = state.get("messages", [])
        classification = state.get("classification", {})
        knowledge_results = state.get("knowledge_results", [])
        actions_taken = state.get("actions_taken", [])
        confidence = state.get("confidence", 0.0)
        ticket_id = state.get("ticket_id")
        
        # Get user's original query
        user_query = None
        for msg in messages:
            if isinstance(msg, HumanMessage) and not msg.content.startswith("["):
                user_query = msg.content
                break
        
        # Build escalation context
        ticket_type = classification.get("ticket_type", "unknown")
        urgency = classification.get("urgency", "medium")
        user_intent = classification.get("user_intent", "Not classified")
        
        # Prepare escalation summary
        escalation_context = f"""
**ESCALATION SUMMARY**

**User Request:** {user_query}

**Classification:**
- Type: {ticket_type}
- Urgency: {urgency}
- Intent: {user_intent}

**What Was Attempted:**
"""
        
        if knowledge_results:
            escalation_context += f"\n- Knowledge base search (confidence: {confidence:.2f})"
            escalation_context += f"\n- Articles found: {len(knowledge_results)}"
        
        if actions_taken:
            escalation_context += f"\n- Actions attempted: {len(actions_taken)}"
            for action in actions_taken:
                escalation_context += f"\n  - {action.get('action', 'unknown')}: {action.get('result', 'unknown')}"
        
        if not knowledge_results and not actions_taken:
            escalation_context += "\n- No automated resolution attempted"
        
        # Determine escalation reason
        reasons = []
        if confidence < 0.7 and knowledge_results:
            reasons.append("Low confidence in knowledge base results")
        elif not knowledge_results:
            reasons.append("No relevant knowledge base articles found")
        if urgency == "high":
            reasons.append("High urgency issue")
        if any("error" in str(action) for action in actions_taken):
            reasons.append("Errors occurred during action execution")
        
        if not reasons:
            reasons.append("Complex issue requiring human judgment")
        
        escalation_context += f"\n\n**Escalation Reason:** {', '.join(reasons)}"
        
        # Recommended next steps
        if ticket_type == "billing":
            next_steps = "Review subscription/billing history and resolve per company policy"
        elif ticket_type == "technical":
            next_steps = "Investigate technical issue, potentially escalate to engineering"
        elif ticket_type == "account":
            next_steps = "Verify user identity and handle account-related request"
        elif ticket_type == "experience":
            next_steps = "Check reservation details and coordinate with venue if needed"
        else:
            next_steps = "Review full context and provide personalized assistance"
        
        escalation_context += f"\n\n**Recommended Next Steps:** {next_steps}"
        
        # Generate user-facing message
        try:
            response = llm.invoke([
                SystemMessage(content=ESCALATION_AGENT_SYSTEM_PROMPT),
                HumanMessage(
                    content=f"Generate a professional escalation message for this situation:\n\n{escalation_context}"
                )
            ])
            
            user_message = response.content
            
        except Exception as e:
            print(f"Escalation LLM error: {e}")
            user_message = (
                "I apologize, but I'm unable to fully resolve your issue automatically. "
                "I've escalated your ticket to our support team who will assist you shortly. "
                "They have all the context from our conversation and will reach out to you soon."
            )
        
        # Update ticket status if ticket_id is available
        if ticket_id:
            try:
                from agentic.tools.direct_tools import update_ticket_status
                
                # Update status to escalated
                update_ticket_status(
                    ticket_id=ticket_id,
                    status="escalated",
                    main_issue_type=ticket_type
                )
                
            except Exception as e:
                print(f"Error updating ticket status: {e}")
        
        # Add complete escalation info to messages
        full_message = f"{user_message}\n\n---\n\n{escalation_context}"
        
        # Log escalation event
        duration_ms = (time.time() - start_time) * 1000
        log_escalation(
            ticket_id=ticket_id,
            reason=', '.join(reasons),
            summary=escalation_context,
            classification=classification,
            attempted_actions=actions_taken,
            confidence=confidence,
            metadata={
                "escalation_reasons_count": len(reasons),
                "actions_attempted_count": len(actions_taken)
            }
        )
        
        log_decision(
            ticket_id=ticket_id,
            agent="escalation_agent",
            action="completed",
            output_data={"escalated": True, "reason": ', '.join(reasons)},
            duration_ms=duration_ms
        )
        
        return {
            **state,
            "messages": messages + [AIMessage(content=full_message)],
            "escalated": True,
            "escalation_reason": ', '.join(reasons),
            "escalation_summary": escalation_context
        }
    
    return escalation_node


