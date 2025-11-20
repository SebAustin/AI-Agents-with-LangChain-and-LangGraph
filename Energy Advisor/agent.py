import os
import logging
from typing import Dict, Any, Optional
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage
from langgraph.prebuilt import create_react_agent
from tools import TOOL_KIT

load_dotenv()

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Agent:
    def __init__(self, instructions: str, model: str = "gpt-4o-mini"):
        """
        Initialize the Energy Advisor agent.
        
        Args:
            instructions (str): System instructions for the agent
            model (str): Model name to use (default: gpt-4o-mini)
        """
        try:
            # Validate API key
            api_key = os.getenv("VOCAREUM_API_KEY")
            if not api_key:
                raise ValueError("VOCAREUM_API_KEY not found in environment variables")
            
            # Initialize the LLM
            llm = ChatOpenAI(
                model=model,
                temperature=0.0,
                base_url="https://openai.vocareum.com/v1",
                api_key=api_key
            )

            # Create the Energy Advisor agent
            self.graph = create_react_agent(
                name="energy_advisor",
                prompt=SystemMessage(content=instructions),
                model=llm,
                tools=TOOL_KIT,
            )
            
            self.instructions = instructions
            self.model = model
            logger.info(f"Energy Advisor agent initialized with model: {model}")
            
        except Exception as e:
            logger.error(f"Failed to initialize agent: {str(e)}")
            raise

    def invoke(self, question: str, context: Optional[str] = None) -> Dict[str, Any]:
        """
        Ask the Energy Advisor a question about energy optimization.
        
        Args:
            question (str): The user's question about energy optimization
            context (str, optional): Additional context like location, preferences, etc.
        
        Returns:
            Dict[str, Any]: The complete agent response including messages and metadata
        """
        try:
            # Validate inputs
            if not question or not question.strip():
                raise ValueError("Question cannot be empty")
            
            # Prepare messages
            messages = []
            
            if context:
                # Parse and enhance context
                enhanced_context = self._parse_context(context)
                messages.append(("system", enhanced_context))
                logger.info(f"Added context: {enhanced_context[:100]}...")
            
            messages.append(("user", question))
            logger.info(f"Processing question: {question[:100]}...")
            
            # Get response from the agent
            response = self.graph.invoke(
                input={"messages": messages},
                config={"recursion_limit": 50}  # Prevent infinite loops
            )
            
            # Log tool usage
            if "messages" in response:
                tool_calls = [
                    msg.name for msg in response["messages"] 
                    if hasattr(msg, "tool_call_id")
                ]
                if tool_calls:
                    logger.info(f"Tools used: {', '.join(tool_calls)}")
            
            return response
            
        except ValueError as ve:
            logger.error(f"Validation error: {str(ve)}")
            raise
        except Exception as e:
            import traceback
            logger.error(f"Error during agent invocation: {str(e)}")
            logger.error(f"Full traceback:\n{traceback.format_exc()}")
            # Return error response instead of crashing
            return {
                "messages": [{
                    "type": "error",
                    "content": f"I apologize, but I encountered an error: {str(e)}. Please try rephrasing your question or contact support if the issue persists."
                }],
                "error": str(e),
                "traceback": traceback.format_exc()
            }
    
    def _parse_context(self, context: str) -> str:
        """
        Parse and enhance the context string to provide better information to the agent.
        
        Args:
            context (str): Raw context string
            
        Returns:
            str: Enhanced context with structured information
        """
        import re
        
        # Extract location if present (case-insensitive)
        location_match = re.search(r'location:\s*([^,\n]+)', context, re.IGNORECASE)
        if location_match:
            location = location_match.group(1).strip()
            enhanced = f"User Location: {location}\n"
        else:
            enhanced = ""
        
        # Add the original context
        enhanced += f"Context: {context}"
        
        return enhanced

    def stream(self, question: str, context: Optional[str] = None):
        """
        Stream the agent's response token by token (for real-time UI updates).
        
        Args:
            question (str): The user's question
            context (str, optional): Additional context
            
        Yields:
            str: Response tokens as they are generated
        """
        try:
            messages = []
            if context:
                enhanced_context = self._parse_context(context)
                messages.append(("system", enhanced_context))
            
            messages.append(("user", question))
            
            # Stream the response
            for chunk in self.graph.stream(
                input={"messages": messages},
                config={"recursion_limit": 50}
            ):
                yield chunk
                
        except Exception as e:
            logger.error(f"Error during streaming: {str(e)}")
            yield {"error": str(e)}

    def get_agent_tools(self):
        """Get list of available tools for the Energy Advisor"""
        return [t.name for t in TOOL_KIT]
    
    def get_agent_info(self) -> Dict[str, Any]:
        """Get information about the agent configuration"""
        return {
            "model": self.model,
            "tools": self.get_agent_tools(),
            "instructions_length": len(self.instructions),
            "tool_count": len(TOOL_KIT)
        }
