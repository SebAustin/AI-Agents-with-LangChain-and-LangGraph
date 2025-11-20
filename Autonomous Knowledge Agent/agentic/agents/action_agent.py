"""Action Agent for executing operations on user accounts and reservations."""

import time
from langchain_openai import ChatOpenAI
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from utils import log_decision, log_tool_usage


ACTION_AGENT_SYSTEM_PROMPT = """You are an action execution specialist for CultPass customer support.

Your role is to execute operations on user accounts, subscriptions, and reservations safely and accurately.

**Available Actions via Tools:**

**User & Subscription:**
- lookup_user: Get user information
- get_subscription: Get subscription details
- cancel_subscription: Cancel user's subscription
- update_subscription_tier: Change between basic/premium

**Reservations:**
- get_reservations: List user's reservations
- cancel_reservation: Cancel a specific reservation
- check_available_experiences: List available experiences

**Tickets:**
- update_ticket_status: Update ticket status
- add_ticket_message: Log messages to ticket

**Important Guidelines:**
1. Always verify user information before taking action
2. Confirm subscription/reservation status before cancellation
3. Provide clear feedback about what action was taken
4. Log all actions to the ticket
5. Handle errors gracefully and explain them to the user
6. Never make assumptions - use tools to verify

**Safety Checks:**
- Don't cancel already cancelled subscriptions/reservations
- Don't perform actions on blocked users (except lookup)
- Always validate user_id before operations

**Response Format:**
- Explain what you're doing
- Execute the action
- Confirm the result
- Provide next steps if needed

You have access to all the tools listed above. Use them to help the user.
"""


def create_action_node():
    """
    Create the action agent node for executing operations.
    
    Returns:
        Action agent function that processes agent state
    """
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0.1,
        base_url="https://openai.vocareum.com/v1"
    )
    
    def action_node(state: dict) -> dict:
        """
        Execute actions based on user request and classification.
        
        Args:
            state: Agent state with messages and classification
            
        Returns:
            Updated state with action results
        """
        start_time = time.time()
        ticket_id = state.get("ticket_id", "unknown")
        
        log_decision(ticket_id=ticket_id, agent="action_agent", action="invoked")
        
        messages = state.get("messages", [])
        classification = state.get("classification", {})
        actions_taken = state.get("actions_taken", [])
        
        # Get user request
        user_query = None
        for msg in reversed(messages):
            if isinstance(msg, HumanMessage) and not msg.content.startswith("["):
                user_query = msg.content
                break
        
        if not user_query:
            return {
                **state,
                "messages": messages + [
                    AIMessage(content="[ACTION] No user request found.")
                ]
            }
        
        # Determine which actions are needed based on classification
        ticket_type = classification.get("ticket_type", "general")
        user_intent = classification.get("user_intent", "")
        
        try:
            # Import direct callable tools (not MCP-wrapped)
            from agentic.tools.direct_tools import (
                lookup_user, get_subscription, cancel_subscription,
                update_subscription_tier, get_reservations, cancel_reservation,
                check_available_experiences, update_ticket_status, add_ticket_message
            )
            
            response_parts = []
            new_actions = []
            
            # Extract user_id if present in state
            external_user_id = state.get("external_user_id")
            
            # Detect complaints/disputes (should not auto-resolve)
            complaint_keywords = [
                "charged twice", "double charge", "overcharged", "billing error",
                "doesn't work", "not working", "broken", "can't access", "cannot access",
                "paid but", "paid for but", "already paid", "charged but",
                "still charged", "refund", "dispute"
            ]
            
            is_complaint = any(keyword in user_query.lower() for keyword in complaint_keywords)
            
            # Count how many issues are mentioned
            issue_indicators = ["and", "but", "also", "plus", "as well as"]
            multiple_issues = sum(1 for indicator in issue_indicators if indicator in user_query.lower()) >= 2
            
            # High urgency complaints should escalate
            urgency = classification.get("urgency", "low")
            
            if is_complaint and (urgency == "high" or multiple_issues):
                response_parts.append(
                    "I understand you're experiencing multiple issues with your account. "
                    "This situation requires careful review by our support team to ensure "
                    "everything is resolved properly. I'm escalating this to a specialist "
                    "who can investigate the charges and account access thoroughly."
                )
                
                # Log this decision
                new_actions.append({
                    "action": "detected_complaint",
                    "reason": "Complex billing/access complaint requiring manual review",
                    "result": "escalation_recommended"
                })
                
                # Return early - don't attempt automated actions
                response_text = "\n\n".join(response_parts)
                duration_ms = (time.time() - start_time) * 1000
                
                log_decision(
                    ticket_id=ticket_id,
                    agent="action_agent",
                    action="completed",
                    output_data={"complaint_detected": True, "escalation_recommended": True},
                    duration_ms=duration_ms,
                    metadata={"ticket_type": ticket_type, "urgency": urgency}
                )
                
                return {
                    **state,
                    "messages": messages + [AIMessage(content=response_text)],
                    "actions_taken": actions_taken + new_actions,
                    "confidence": 0.3  # Low confidence for complex complaints
                }
            
            # Handle different ticket types
            if ticket_type == "billing":
                if "cancel" in user_query.lower() and "subscription" in user_query.lower():
                    if not external_user_id:
                        response_parts.append("I need your user ID to cancel the subscription. Could you provide it?")
                    else:
                        # Get subscription first
                        sub_result = get_subscription(external_user_id)
                        if "error" in sub_result:
                            response_parts.append(f"I couldn't find your subscription: {sub_result['error']}")
                        elif sub_result['status'] == 'cancelled':
                            response_parts.append("Your subscription is already cancelled.")
                        else:
                            # Cancel subscription
                            cancel_result = cancel_subscription(external_user_id, "User requested cancellation")
                            if cancel_result.get("success"):
                                response_parts.append(
                                    f"✓ I've successfully cancelled your subscription. "
                                    f"It will remain active until {cancel_result['ended_at']}."
                                )
                                new_actions.append({
                                    "action": "cancel_subscription",
                                    "user_id": external_user_id,
                                    "result": "success"
                                })
                            else:
                                response_parts.append(f"I couldn't cancel the subscription: {cancel_result.get('error')}")
                
                elif "upgrade" in user_query.lower() or "premium" in user_query.lower():
                    if not external_user_id:
                        response_parts.append("I need your user ID to upgrade your subscription. Could you provide it?")
                    else:
                        upgrade_result = update_subscription_tier(external_user_id, "premium")
                        if upgrade_result.get("success"):
                            response_parts.append(
                                f"✓ I've upgraded your subscription to Premium! "
                                f"You now have {upgrade_result['monthly_quota']} experiences per month."
                            )
                            new_actions.append({
                                "action": "upgrade_subscription",
                                "user_id": external_user_id,
                                "result": "success"
                            })
                        else:
                            response_parts.append(f"I couldn't upgrade your subscription: {upgrade_result.get('error')}")
            
            elif ticket_type == "experience":
                if "cancel" in user_query.lower() and "reservation" in user_query.lower():
                    if not external_user_id:
                        response_parts.append("I need your user ID to check your reservations. Could you provide it?")
                    else:
                        # Get reservations
                        reservations_result = get_reservations(external_user_id)
                        if "error" in reservations_result:
                            response_parts.append(f"I couldn't find your reservations: {reservations_result['error']}")
                        elif not reservations_result.get("reservations"):
                            response_parts.append("You don't have any active reservations.")
                        else:
                            # List reservations
                            response_parts.append("Here are your active reservations:")
                            for res in reservations_result["reservations"]:
                                if res["status"] == "reserved":
                                    response_parts.append(
                                        f"- {res['experience_title']} on {res['when'][:10]} "
                                        f"(ID: {res['reservation_id']})"
                                    )
                            response_parts.append("\nWhich reservation would you like to cancel? Please provide the reservation ID.")
                
                elif "available" in user_query.lower() or "what" in user_query.lower():
                    experiences_result = check_available_experiences()
                    if experiences_result.get("experiences"):
                        response_parts.append(f"Here are {experiences_result['count']} available experiences:")
                        for exp in experiences_result["experiences"][:5]:  # Show first 5
                            premium_badge = "⭐ Premium" if exp["is_premium"] else ""
                            response_parts.append(
                                f"- {exp['title']} {premium_badge}\n"
                                f"  {exp['location']} on {exp['when'][:10]}\n"
                                f"  {exp['slots_available']} slots available"
                            )
                    else:
                        response_parts.append("No experiences are currently available.")
            
            elif ticket_type == "account":
                if external_user_id:
                    # Lookup user info
                    user_result = lookup_user(external_user_id)
                    if "error" not in user_result:
                        response_parts.append(
                            f"I found your account: {user_result['full_name']} ({user_result['email']})"
                        )
                        # Get subscription info
                        sub_result = get_subscription(external_user_id)
                        if "error" not in sub_result:
                            response_parts.append(
                                f"Subscription: {sub_result['tier']} tier, "
                                f"status: {sub_result['status']}, "
                                f"monthly quota: {sub_result['monthly_quota']}"
                            )
            
            # If no specific actions were taken
            if not response_parts:
                response_parts.append(
                    f"[ACTION] I can help with {ticket_type} issues. "
                    "However, I need more specific information to take action. "
                    "What would you like me to do?"
                )
            
            # Combine response
            response_text = "\n\n".join(response_parts)
            
            # Log completion
            duration_ms = (time.time() - start_time) * 1000
            log_decision(
                ticket_id=ticket_id,
                agent="action_agent",
                action="completed",
                output_data={
                    "actions_performed": len(new_actions),
                    "total_actions": len(actions_taken) + len(new_actions)
                },
                duration_ms=duration_ms,
                metadata={"ticket_type": classification.get("ticket_type")}
            )
            
            return {
                **state,
                "messages": messages + [AIMessage(content=response_text)],
                "actions_taken": actions_taken + new_actions
            }
            
        except Exception as e:
            print(f"Action agent error: {e}")
            import traceback
            traceback.print_exc()
            duration_ms = (time.time() - start_time) * 1000
            
            # Log error
            log_decision(
                ticket_id=ticket_id,
                agent="action_agent",
                action="failed",
                duration_ms=duration_ms,
                error=str(e)
            )
            
            return {
                **state,
                "messages": messages + [
                    AIMessage(content=f"[ACTION] I encountered an error while trying to help: {str(e)}")
                ]
            }
    
    return action_node


