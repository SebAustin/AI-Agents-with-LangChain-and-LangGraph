"""Supervisor Agent for orchestrating the multi-agent workflow."""

import json
import time
from langchain_openai import ChatOpenAI
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from utils import log_decision, log_routing


SUPERVISOR_SYSTEM_PROMPT = """You are the supervisor agent coordinating a multi-agent customer support system for CultPass.

**Your Role:**
You make routing decisions to direct tickets to the appropriate specialist agents.

**Available Specialist Agents:**
1. **knowledge**: Searches knowledge base for answers (use for informational questions)
2. **action**: Executes operations on accounts/subscriptions/reservations (use for action requests)
3. **escalation**: Escalates to human agents (use when unable to resolve)
4. **FINISH**: Complete the interaction (use when issue is resolved)

**Decision Making Process:**

After classifier provides ticket type and urgency:

**Route to KNOWLEDGE when:**
- ticket_type: technical, general, experience (informational)
- User asking "how to", "what is", "where can I"
- Need information from knowledge base

**Route to ACTION when:**
- ticket_type: billing, account
- User wants to: cancel, upgrade, check status, modify
- Need to execute operations on user account

**Route to ESCALATION when:**
- confidence < 0.7 after knowledge search
- Action failed or requires manual approval
- User explicitly requests human agent
- urgency: high and complex issue
- No clear automated path forward

**Route to FINISH when:**
- User's question has been answered satisfactorily
- Action completed successfully
- No follow-up needed

**Your Response Format (JSON only):**
{
    "next_agent": "knowledge|action|escalation|FINISH",
    "reasoning": "brief explanation of routing decision"
}

**Important:**
- Respond with ONLY valid JSON
- Make routing decisions based on context and classification
- Don't repeat already attempted routes unless new information available
- Consider conversation history when routing
- Prioritize user satisfaction
"""


def create_supervisor_node():
    """
    Create the supervisor node for workflow orchestration.
    
    Returns:
        Supervisor function that processes agent state and makes routing decisions
    """
    llm = ChatOpenAI(
        model="gpt-4o",
        temperature=0,
        base_url="https://openai.vocareum.com/v1"
    )  # Using GPT-4 for better reasoning
    
    def supervisor_node(state: dict) -> dict:
        """
        Make routing decisions based on current state.
        
        Args:
            state: Agent state with messages, classification, results
            
        Returns:
            Updated state with next_agent decision
        """
        start_time = time.time()
        ticket_id = state.get("ticket_id", "unknown")
        
        messages = state.get("messages", [])
        classification = state.get("classification", {})
        knowledge_results = state.get("knowledge_results", [])
        actions_taken = state.get("actions_taken", [])
        confidence = state.get("confidence", 0.0)
        escalated = state.get("escalated", False)
        
        # Log supervisor invocation
        log_decision(
            ticket_id=ticket_id,
            agent="supervisor",
            action="invoked",
            input_data={
                "ticket_type": classification.get("ticket_type", "unknown"),
                "urgency": classification.get("urgency", "unknown"),
                "confidence": confidence,
                "agents_invoked_count": sum(1 for msg in messages if isinstance(msg, AIMessage))
            }
        )
        
        # If already escalated, finish
        if escalated:
            log_routing(
                ticket_id=ticket_id,
                from_agent="supervisor",
                to_agent="FINISH",
                reasoning="Already escalated, finishing workflow"
            )
            return {
                **state,
                "next_agent": "FINISH"
            }
        
        # Build context for supervisor
        ticket_type = classification.get("ticket_type", "unknown")
        urgency = classification.get("urgency", "medium")
        user_intent = classification.get("user_intent", "")
        
        # Track which agents have been invoked
        agents_invoked = []
        for msg in messages:
            if isinstance(msg, AIMessage):
                if "[KNOWLEDGE]" in msg.content:
                    agents_invoked.append("knowledge")
                elif "[ACTION]" in msg.content:
                    agents_invoked.append("action")
                elif "[ESCALATION]" in msg.content or "ESCALATION SUMMARY" in msg.content:
                    agents_invoked.append("escalation")
        
        # Build supervisor prompt
        supervisor_prompt = f"""
**Current Situation:**
- Ticket Type: {ticket_type}
- Urgency: {urgency}
- User Intent: {user_intent}
- Agents Already Invoked: {', '.join(agents_invoked) if agents_invoked else 'None (fresh ticket - start with knowledge or action)'}
"""
        
        # Only show knowledge/action results if they were actually attempted
        if "knowledge" in agents_invoked:
            supervisor_prompt += f"- Knowledge Search Confidence: {confidence}\n"
            supervisor_prompt += f"- Knowledge Results: {len(knowledge_results)} articles found\n"
        
        if "action" in agents_invoked:
            supervisor_prompt += f"- Actions Taken: {len(actions_taken)}\n"
        
        supervisor_prompt += f"""
**Conversation Summary:**
{len(messages)} messages exchanged

**Recent Messages:**
"""
        # Add last few messages for context
        for msg in messages[-3:]:
            role = "User" if isinstance(msg, HumanMessage) else "Agent"
            content = msg.content[:200] + "..." if len(msg.content) > 200 else msg.content
            supervisor_prompt += f"\n{role}: {content}"
        
        supervisor_prompt += "\n\n**Decision Required:** Which agent should handle this next?"
        
        try:
            response = llm.invoke([
                SystemMessage(content=SUPERVISOR_SYSTEM_PROMPT),
                HumanMessage(content=supervisor_prompt)
            ])
            
            # Parse JSON response
            response_content = response.content.strip()
            
            # Try to extract JSON if wrapped in markdown
            if "```json" in response_content:
                json_start = response_content.find("```json") + 7
                json_end = response_content.find("```", json_start)
                response_content = response_content[json_start:json_end].strip()
            elif "```" in response_content:
                json_start = response_content.find("```") + 3
                json_end = response_content.find("```", json_start)
                response_content = response_content[json_start:json_end].strip()
            
            decision = json.loads(response_content)
            next_agent = decision.get("next_agent", "escalation")
            reasoning = decision.get("reasoning", "No reasoning provided")
            
            # Validate next_agent
            valid_agents = ["knowledge", "action", "escalation", "FINISH"]
            if next_agent not in valid_agents:
                next_agent = "escalation"
            
            # Safety checks
            # Don't invoke same agent twice in a row without new information
            if agents_invoked and agents_invoked[-1] == next_agent and next_agent != "FINISH":
                # If knowledge was tried and failed, escalate
                if next_agent == "knowledge" and confidence < 0.7:
                    next_agent = "escalation"
                    reasoning = "Knowledge search already attempted with low confidence"
                # If action was tried, maybe need knowledge or escalate
                elif next_agent == "action":
                    next_agent = "escalation"
                    reasoning = "Action already attempted"
            
            # If confidence is too low and knowledge was tried, escalate
            if "knowledge" in agents_invoked and confidence < 0.6 and next_agent not in ["escalation", "FINISH"]:
                next_agent = "escalation"
                reasoning = "Low confidence after knowledge search"
            
            # Add supervisor decision to messages (but not when finishing - keep agent's final response)
            if next_agent != "FINISH":
                decision_msg = f"[SUPERVISOR] Routing to: {next_agent}. Reason: {reasoning}"
                new_messages = messages + [AIMessage(content=decision_msg)]
            else:
                # When finishing, don't add supervisor message - keep the agent's response as final
                new_messages = messages
            
            # Log routing decision
            duration_ms = (time.time() - start_time) * 1000
            log_routing(
                ticket_id=ticket_id,
                from_agent="supervisor",
                to_agent=next_agent,
                reasoning=reasoning
            )
            
            # Also log completion with full context
            log_decision(
                ticket_id=ticket_id,
                agent="supervisor",
                action="completed",
                output_data={
                    "next_agent": next_agent,
                    "reasoning": reasoning
                },
                duration_ms=duration_ms,
                metadata={
                    "ticket_type": ticket_type,
                    "urgency": urgency,
                    "confidence": confidence
                }
            )
            
            return {
                **state,
                "messages": new_messages,
                "next_agent": next_agent,
                "supervisor_reasoning": reasoning
            }
            
        except json.JSONDecodeError as e:
            print(f"Supervisor JSON parse error: {e}")
            duration_ms = (time.time() - start_time) * 1000
            
            # Log error
            log_decision(
                ticket_id=ticket_id,
                agent="supervisor",
                action="failed",
                duration_ms=duration_ms,
                error=f"JSON parse error: {str(e)}"
            )
            
            # Log fallback routing
            log_routing(
                ticket_id=ticket_id,
                from_agent="supervisor",
                to_agent="escalation",
                reasoning="Error in routing decision - defaulting to escalation"
            )
            
            # Default to escalation on error
            return {
                **state,
                "next_agent": "escalation",
                "supervisor_reasoning": "Error in routing decision"
            }
        except Exception as e:
            print(f"Supervisor error: {e}")
            duration_ms = (time.time() - start_time) * 1000
            
            # Log error
            log_decision(
                ticket_id=ticket_id,
                agent="supervisor",
                action="failed",
                duration_ms=duration_ms,
                error=f"Supervisor error: {str(e)}"
            )
            
            # Log fallback routing
            log_routing(
                ticket_id=ticket_id,
                from_agent="supervisor",
                to_agent="escalation",
                reasoning=f"Supervisor error - defaulting to escalation"
            )
            
            return {
                **state,
                "next_agent": "escalation",
                "supervisor_reasoning": f"Supervisor error: {str(e)}"
            }
    
    return supervisor_node


def route_after_supervisor(state: dict) -> str:
    """
    Routing function to determine next node after supervisor.
    
    Args:
        state: Current agent state with next_agent decision
        
    Returns:
        Name of next node to execute
    """
    next_agent = state.get("next_agent", "escalation")
    
    # Map to actual node names
    if next_agent == "knowledge":
        return "knowledge_agent"
    elif next_agent == "action":
        return "action_agent"
    elif next_agent == "escalation":
        return "escalation_agent"
    elif next_agent == "FINISH":
        return "END"
    else:
        # Default to escalation
        return "escalation_agent"


