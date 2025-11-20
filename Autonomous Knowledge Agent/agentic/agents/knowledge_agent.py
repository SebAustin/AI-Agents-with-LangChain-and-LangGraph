"""Knowledge Agent for retrieving and using knowledge base articles."""

import time
from langchain_openai import ChatOpenAI
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from agentic.tools.knowledge_tools_server import mcp as knowledge_mcp
from utils import log_decision, log_tool_usage


KNOWLEDGE_AGENT_SYSTEM_PROMPT = """You are a knowledge retrieval specialist for CultPass customer support.

Your role is to search the knowledge base and provide accurate information to resolve customer inquiries.

**Your Process:**
1. Understand the customer's question
2. Search the knowledge base for relevant articles
3. If relevant articles are found (confidence >= 0.7):
   - Synthesize information from the articles
   - Provide a clear, helpful response
   - Cite which knowledge articles were used
4. If no relevant articles found (confidence < 0.7):
   - Acknowledge that you don't have specific information
   - The supervisor will handle escalation

**Important Guidelines:**
- Always base your answers on knowledge base articles
- Don't make up information
- Be clear and concise
- Use friendly, professional tone
- If multiple articles are relevant, synthesize them into one coherent answer

**Available Tools:**
- search_knowledge_base: Search for relevant articles
- get_article_by_id: Get specific article details

You have access to these tools. Use them to find the right information.
"""


def create_knowledge_node():
    """
    Create the knowledge agent node for KB retrieval.
    
    Returns:
        Knowledge agent function that processes agent state
    """
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0.3,
        base_url="https://openai.vocareum.com/v1"
    )
    
    def knowledge_node(state: dict) -> dict:
        """
        Search knowledge base and generate response.
        
        Args:
            state: Agent state with messages and classification
            
        Returns:
            Updated state with knowledge results and response
        """
        start_time = time.time()
        ticket_id = state.get("ticket_id", "unknown")
        
        log_decision(
            ticket_id=ticket_id,
            agent="knowledge_agent",
            action="invoked"
        )
        
        messages = state.get("messages", [])
        classification = state.get("classification", {})
        
        # Get the user's query
        user_query = None
        for msg in reversed(messages):
            if isinstance(msg, HumanMessage) and not msg.content.startswith("["):
                user_query = msg.content
                break
        
        if not user_query:
            return {
                **state,
                "knowledge_results": [],
                "confidence": 0.0,
                "messages": messages + [
                    AIMessage(content="[KNOWLEDGE] No query found to search.")
                ]
            }
        
        # Use original query without prefix (prefix confuses embeddings)
        # ticket_type = classification.get("ticket_type", "")
        # enhanced_query = f"[{ticket_type}] {user_query}" if ticket_type else user_query
        enhanced_query = user_query
        
        # Search knowledge base
        try:
            from agentic.tools.knowledge_tools_server import search_knowledge_base_direct
            from agentic.memory.long_term_memory import retrieve_similar_tickets
            
            # First, check long-term memory for similar past resolutions
            similar_tickets = retrieve_similar_tickets(
                query=user_query,
                top_k=2,
                min_score=0.55  # Lowered to 0.55 for better recall
            )
            
            # Then search knowledge base
            search_start = time.time()
            search_result = search_knowledge_base_direct(
                query=enhanced_query,
                top_k=3,
                score_threshold=0.6  # Lowered from 0.7 to accept more results
            )
            search_duration = (time.time() - search_start) * 1000
            
            articles = search_result.get("articles", [])
            confidence = search_result.get("confidence", 0.0)
            
            # Log search tool usage
            log_tool_usage(
                ticket_id=ticket_id,
                agent="knowledge_agent",
                tool_name="search_knowledge_base",
                parameters={"query": enhanced_query[:100], "top_k": 3},
                result={"articles_found": len(articles), "confidence": confidence},
                success=True,
                duration_ms=search_duration
            )
            
            # Store results in state
            new_state = {
                **state,
                "knowledge_results": articles,
                "confidence": confidence
            }
            
            if not articles or confidence < 0.6:
                # Low confidence or no results - log completion
                duration_ms = (time.time() - start_time) * 1000
                log_decision(
                    ticket_id=ticket_id,
                    agent="knowledge_agent",
                    action="completed",
                    output_data={"articles_found": 0, "confidence": confidence},
                    confidence=confidence,
                    duration_ms=duration_ms,
                    metadata={"status": "low_confidence"}
                )
                
                new_state["messages"] = messages + [
                    AIMessage(
                        content=f"[KNOWLEDGE] No relevant articles found (confidence: {confidence:.2f}). "
                        "This ticket may need escalation or action agent."
                    )
                ]
                return new_state
            
            # Build context from articles and long-term memory
            context = ""
            
            # Add similar past tickets if found
            if similar_tickets:
                context += "**Similar Past Tickets:**\n\n"
                for i, ticket in enumerate(similar_tickets, 1):
                    context += f"{i}. Query: {ticket['query']}\n"
                    context += f"   Resolution: {ticket['resolution_summary']}\n"
                    context += f"   (similarity: {ticket['similarity_score']:.2f})\n\n"
            
            # Add knowledge base articles
            context += "**Knowledge Base Articles:**\n\n"
            for i, article in enumerate(articles, 1):
                context += f"**Article {i}: {article['title']}** (relevance: {article['relevance_score']:.2f})\n"
                context += f"{article['content'][:500]}...\n\n"
            
            # Generate response using LLM
            response = llm.invoke([
                SystemMessage(content=KNOWLEDGE_AGENT_SYSTEM_PROMPT),
                HumanMessage(content=f"User Question: {user_query}\n\n{context}\n\nProvide a helpful response based on these articles and past resolutions.")
            ])
            
            # Format response with article citations
            article_titles = [a['title'] for a in articles]
            response_with_citation = (
                f"{response.content}\n\n"
                f"*Based on: {', '.join(article_titles)}*"
            )
            
            new_state["messages"] = messages + [
                AIMessage(content=response_with_citation)
            ]
            
            # Log successful completion
            duration_ms = (time.time() - start_time) * 1000
            log_decision(
                ticket_id=ticket_id,
                agent="knowledge_agent",
                action="completed",
                output_data={
                    "articles_found": len(articles),
                    "confidence": confidence,
                    "articles_used": article_titles
                },
                confidence=confidence,
                duration_ms=duration_ms,
                metadata={"status": "success"}
            )
            
            return new_state
            
        except Exception as e:
            print(f"Knowledge agent error: {e}")
            duration_ms = (time.time() - start_time) * 1000
            
            # Log error
            log_decision(
                ticket_id=ticket_id,
                agent="knowledge_agent",
                action="failed",
                duration_ms=duration_ms,
                error=str(e)
            )
            
            return {
                **state,
                "knowledge_results": [],
                "confidence": 0.0,
                "messages": messages + [
                    AIMessage(content=f"[KNOWLEDGE] Error searching knowledge base: {str(e)}")
                ]
            }
    
    return knowledge_node


