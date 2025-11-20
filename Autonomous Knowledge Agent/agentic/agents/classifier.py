"""Classifier Agent for ticket classification and metadata extraction."""

import json
import time
from typing import TypedDict
from langchain_openai import ChatOpenAI
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from utils import log_decision


CLASSIFIER_SYSTEM_PROMPT = """You are a ticket classification specialist for CultPass customer support.

Your role is to analyze incoming support tickets and classify them accurately.

**Classification Categories:**
- technical: App issues, login problems, QR codes, notifications
- billing: Payments, refunds, subscription charges, billing cycles
- account: Profile updates, account deletion, preferences
- experience: Reservations, cancellations, event information
- general: Other inquiries

**Urgency Levels:**
- high: Account blocked, payment failures, cannot access service, event starting soon
- medium: Feature not working, reservation issues, unclear billing
- low: General questions, informational requests

**Your Output Must Be Valid JSON:**
{
    "ticket_type": "technical|billing|account|experience|general",
    "urgency": "low|medium|high",
    "user_intent": "brief description of what user wants",
    "key_issues": ["issue1", "issue2"]
}

**Important:**
- Always respond with ONLY valid JSON, no extra text
- Extract user intent clearly and concisely
- Identify all key issues mentioned
- Be accurate in classification to enable proper routing
"""


def create_classifier_node():
    """
    Create the classifier node for ticket classification.
    
    Returns:
        Classifier function that processes agent state
    """
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0,
        base_url="https://openai.vocareum.com/v1"
    )
    
    def classifier_node(state: dict) -> dict:
        """
        Classify the ticket based on user message.
        
        Args:
            state: Agent state with messages
            
        Returns:
            Updated state with classification results
        """
        start_time = time.time()
        ticket_id = state.get("ticket_id", "unknown")
        
        # Log agent invocation
        log_decision(
            ticket_id=ticket_id,
            agent="classifier",
            action="invoked",
            input_data={"message_count": len(state.get("messages", []))}
        )
        
        # Get the latest user message
        messages = state.get("messages", [])
        
        if not messages:
            return {
                **state,
                "classification": {
                    "ticket_type": "general",
                    "urgency": "low",
                    "user_intent": "No message provided",
                    "key_issues": []
                }
            }
        
        # Find the last human message
        user_message = None
        for msg in reversed(messages):
            if isinstance(msg, HumanMessage):
                user_message = msg.content
                break
        
        if not user_message:
            return {
                **state,
                "classification": {
                    "ticket_type": "general",
                    "urgency": "low",
                    "user_intent": "No user message found",
                    "key_issues": []
                }
            }
        
        # Call LLM for classification
        try:
            response = llm.invoke([
                SystemMessage(content=CLASSIFIER_SYSTEM_PROMPT),
                HumanMessage(content=f"Classify this ticket:\n\n{user_message}")
            ])
            
            # Parse JSON response
            classification = json.loads(response.content)
            
            # Validate classification
            valid_types = ["technical", "billing", "account", "experience", "general"]
            valid_urgencies = ["low", "medium", "high"]
            
            if classification.get("ticket_type") not in valid_types:
                classification["ticket_type"] = "general"
            
            if classification.get("urgency") not in valid_urgencies:
                classification["urgency"] = "medium"
            
            # Add classifier message to history
            classification_summary = (
                f"[CLASSIFIER] Ticket classified as: {classification['ticket_type']} "
                f"(urgency: {classification['urgency']}). "
                f"User intent: {classification['user_intent']}"
            )
            
            new_messages = messages + [AIMessage(content=classification_summary)]
            
            # Log successful classification
            duration_ms = (time.time() - start_time) * 1000
            log_decision(
                ticket_id=ticket_id,
                agent="classifier",
                action="completed",
                input_data={"user_message": user_message[:200]},  # Truncate for logging
                output_data=classification,
                duration_ms=duration_ms,
                metadata={
                    "classification_type": classification.get("ticket_type"),
                    "urgency": classification.get("urgency")
                }
            )
            
            return {
                **state,
                "messages": new_messages,
                "classification": classification
            }
            
        except json.JSONDecodeError as e:
            # Fallback if JSON parsing fails
            duration_ms = (time.time() - start_time) * 1000
            print(f"Classifier JSON parse error: {e}")
            
            # Log the error
            log_decision(
                ticket_id=ticket_id,
                agent="classifier",
                action="failed",
                input_data={"user_message": user_message[:200]},
                duration_ms=duration_ms,
                error=f"JSON parse error: {str(e)}"
            )
            
            return {
                **state,
                "classification": {
                    "ticket_type": "general",
                    "urgency": "medium",
                    "user_intent": "Unable to classify",
                    "key_issues": []
                }
            }
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            print(f"Classifier error: {e}")
            
            # Log the error
            log_decision(
                ticket_id=ticket_id,
                agent="classifier",
                action="failed",
                input_data={"user_message": user_message[:200] if user_message else "N/A"},
                duration_ms=duration_ms,
                error=f"Classification error: {str(e)}"
            )
            
            return {
                **state,
                "classification": {
                    "ticket_type": "general",
                    "urgency": "medium",
                    "user_intent": "Classification error",
                    "key_issues": []
                }
            }
    
    return classifier_node


