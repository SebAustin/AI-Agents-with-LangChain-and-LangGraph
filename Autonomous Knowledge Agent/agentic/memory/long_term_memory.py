"""Long-term memory implementation using vector store for historical ticket resolutions."""

import os
import json
from datetime import datetime
from typing import Optional
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document


# Vector store path for long-term memory
LONG_TERM_MEMORY_PATH = os.path.join(
    os.path.dirname(__file__), '..', '..', 'data', 'vector_stores', 'long_term_memory'
)

# Cache for vector store
_long_term_memory_cache = None


def initialize_long_term_memory(force_new: bool = False) -> FAISS:
    """
    Initialize or load the long-term memory vector store.
    
    Args:
        force_new: Force creation of new vector store
        
    Returns:
        FAISS vector store instance
    """
    global _long_term_memory_cache
    
    if _long_term_memory_cache is not None and not force_new:
        return _long_term_memory_cache
    
    embeddings = OpenAIEmbeddings(
        model="text-embedding-3-small",
        base_url="https://openai.vocareum.com/v1"
    )
    
    # Try to load existing vector store
    if not force_new and os.path.exists(os.path.join(LONG_TERM_MEMORY_PATH, 'index.faiss')):
        try:
            _long_term_memory_cache = FAISS.load_local(
                LONG_TERM_MEMORY_PATH,
                embeddings,
                allow_dangerous_deserialization=True
            )
            return _long_term_memory_cache
        except Exception as e:
            print(f"Error loading long-term memory: {e}")
            # Will create new one below
    
    # Create new empty vector store with a dummy document
    # (FAISS requires at least one document to initialize)
    dummy_doc = Document(
        page_content="System initialized",
        metadata={
            "ticket_id": "system-init",
            "is_dummy": True,
            "created_at": datetime.now().isoformat()
        }
    )
    
    _long_term_memory_cache = FAISS.from_documents([dummy_doc], embeddings)
    
    # Save to disk
    os.makedirs(LONG_TERM_MEMORY_PATH, exist_ok=True)
    _long_term_memory_cache.save_local(LONG_TERM_MEMORY_PATH)
    
    return _long_term_memory_cache


def store_resolution(
    ticket_id: str,
    user_id: str,
    account_id: str,
    query: str,
    resolution: str,
    ticket_type: str,
    successful: bool = True,
    metadata: Optional[dict] = None
) -> bool:
    """
    Store a resolved ticket in long-term memory.
    
    Args:
        ticket_id: Unique ticket identifier
        user_id: User ID
        account_id: Account ID
        query: Original user query
        resolution: How the ticket was resolved
        ticket_type: Type of ticket (billing, technical, etc.)
        successful: Whether resolution was successful
        metadata: Additional metadata to store
        
    Returns:
        True if stored successfully
        
    Example:
        >>> store_resolution(
        ...     ticket_id="ticket-123",
        ...     user_id="user-456",
        ...     account_id="cultpass",
        ...     query="How do I cancel my subscription?",
        ...     resolution="Guided user through cancellation process...",
        ...     ticket_type="billing",
        ...     successful=True
        ... )
        True
    """
    try:
        vector_store = initialize_long_term_memory()
        
        # Combine query and resolution for embedding
        content = f"Query: {query}\n\nResolution: {resolution}"
        
        # Prepare metadata
        doc_metadata = {
            "ticket_id": ticket_id,
            "user_id": user_id,
            "account_id": account_id,
            "query": query,
            "resolution_summary": resolution[:200],  # Truncated for metadata
            "ticket_type": ticket_type,
            "successful": successful,
            "resolved_at": datetime.now().isoformat(),
            "is_dummy": False
        }
        
        if metadata:
            doc_metadata.update(metadata)
        
        # Create document
        doc = Document(
            page_content=content,
            metadata=doc_metadata
        )
        
        # Add to vector store
        vector_store.add_documents([doc])
        
        # Save updated vector store
        vector_store.save_local(LONG_TERM_MEMORY_PATH)
        
        return True
        
    except Exception as e:
        print(f"Error storing resolution: {e}")
        return False


def retrieve_similar_tickets(
    query: str,
    user_id: Optional[str] = None,
    account_id: str = "cultpass",
    top_k: int = 3,
    min_score: float = 0.55  # Lowered to 0.55 for better recall of similar queries
) -> list[dict]:
    """
    Retrieve similar past ticket resolutions.
    
    Args:
        query: Current query to find similar tickets for
        user_id: Optional user_id to filter results
        account_id: Account ID to filter by
        top_k: Number of results to return
        min_score: Minimum similarity score
        
    Returns:
        List of similar past tickets with resolutions
        
    Example:
        >>> similar = retrieve_similar_tickets(
        ...     query="Can't access my account",
        ...     top_k=3
        ... )
        >>> for ticket in similar:
        ...     print(f"{ticket['query']}: {ticket['resolution_summary']}")
    """
    try:
        vector_store = initialize_long_term_memory()
        
        # Search for similar tickets
        results = vector_store.similarity_search_with_score(
            query=query,
            k=top_k * 2  # Get more to filter
        )
        
        # Filter and format results
        similar_tickets = []
        for doc, distance in results:
            # Skip dummy documents
            if doc.metadata.get("is_dummy", False):
                continue
            
            # Convert distance to similarity using exponential decay
            # Same formula as RAG: similarity = exp(-distance/2)
            import math
            similarity = math.exp(-distance / 2.0)
            
            if similarity < min_score:
                continue
            
            # Filter by user_id if provided
            if user_id and doc.metadata.get("user_id") != user_id:
                # Still include but with lower priority
                similarity *= 0.8
            
            # Filter by account_id
            doc_account = doc.metadata.get("account_id")
            if doc_account != account_id:
                continue
            
            similar_tickets.append({
                "ticket_id": doc.metadata.get("ticket_id"),
                "user_id": doc.metadata.get("user_id"),
                "query": doc.metadata.get("query"),
                "resolution_summary": doc.metadata.get("resolution_summary"),
                "ticket_type": doc.metadata.get("ticket_type"),
                "successful": doc.metadata.get("successful", True),
                "resolved_at": doc.metadata.get("resolved_at"),
                "similarity_score": round(similarity, 3)
            })
        
        # Sort by similarity
        similar_tickets.sort(key=lambda x: x["similarity_score"], reverse=True)
        
        return similar_tickets[:top_k]
        
    except Exception as e:
        print(f"Error retrieving similar tickets: {e}")
        return []


def update_user_preferences(
    user_id: str,
    preferences: dict,
    account_id: str = "cultpass"
) -> bool:
    """
    Update user preferences in long-term memory.
    
    Note: This is a simplified implementation. In production,
    preferences would be stored in a separate database table.
    
    Args:
        user_id: User ID
        preferences: Preferences dictionary
        account_id: Account ID
        
    Returns:
        True if updated successfully
        
    Example:
        >>> update_user_preferences(
        ...     user_id="user-123",
        ...     preferences={
        ...         "communication_style": "concise",
        ...         "preferred_language": "en"
        ...     }
        ... )
        True
    """
    try:
        vector_store = initialize_long_term_memory()
        
        # Store preferences as a document
        content = f"User preferences for {user_id}"
        
        doc = Document(
            page_content=content,
            metadata={
                "type": "user_preferences",
                "user_id": user_id,
                "account_id": account_id,
                "preferences": json.dumps(preferences),
                "updated_at": datetime.now().isoformat(),
                "is_dummy": False
            }
        )
        
        vector_store.add_documents([doc])
        vector_store.save_local(LONG_TERM_MEMORY_PATH)
        
        return True
        
    except Exception as e:
        print(f"Error updating user preferences: {e}")
        return False


def get_user_history(
    user_id: str,
    account_id: str = "cultpass"
) -> dict:
    """
    Get user's interaction history summary.
    
    Args:
        user_id: User ID
        account_id: Account ID
        
    Returns:
        Dictionary with user history statistics
        
    Example:
        >>> history = get_user_history("user-123")
        >>> print(history["total_tickets"], history["common_issues"])
    """
    try:
        vector_store = initialize_long_term_memory()
        
        # Search for all user's tickets
        # Use a generic query to get user's documents
        all_docs = vector_store.similarity_search(
            query=f"user {user_id}",
            k=100,  # Get many to filter
            filter={"user_id": user_id} if hasattr(vector_store, 'filter') else None
        )
        
        # Filter and analyze
        user_tickets = []
        ticket_types = []
        
        for doc in all_docs:
            if doc.metadata.get("user_id") == user_id:
                if doc.metadata.get("is_dummy", False):
                    continue
                user_tickets.append(doc)
                ticket_type = doc.metadata.get("ticket_type")
                if ticket_type:
                    ticket_types.append(ticket_type)
        
        # Calculate statistics
        from collections import Counter
        type_counts = Counter(ticket_types)
        
        return {
            "user_id": user_id,
            "account_id": account_id,
            "total_tickets": len(user_tickets),
            "common_issues": dict(type_counts.most_common(3)),
            "last_interaction": max(
                [doc.metadata.get("resolved_at", "") for doc in user_tickets],
                default=None
            )
        }
        
    except Exception as e:
        print(f"Error getting user history: {e}")
        return {
            "user_id": user_id,
            "account_id": account_id,
            "total_tickets": 0,
            "common_issues": {},
            "last_interaction": None
        }


def clear_long_term_memory():
    """
    Clear the long-term memory vector store.
    
    Warning: This deletes all stored resolutions.
    """
    global _long_term_memory_cache
    _long_term_memory_cache = None
    
    if os.path.exists(LONG_TERM_MEMORY_PATH):
        import shutil
        shutil.rmtree(LONG_TERM_MEMORY_PATH)
    
    # Reinitialize
    initialize_long_term_memory(force_new=True)


if __name__ == "__main__":
    # Example usage
    print("Long-Term Memory System")
    print("=" * 50)
    
    # Initialize
    vector_store = initialize_long_term_memory()
    print("✓ Long-term memory initialized")
    
    # Store a resolution
    success = store_resolution(
        ticket_id="test-001",
        user_id="user-123",
        account_id="cultpass",
        query="How do I cancel my subscription?",
        resolution="Guided user to Settings > Subscription > Cancel. Explained billing cycle end date.",
        ticket_type="billing",
        successful=True
    )
    print(f"✓ Stored resolution: {success}")
    
    # Retrieve similar
    similar = retrieve_similar_tickets(
        query="I want to cancel my account",
        top_k=3
    )
    print(f"✓ Found {len(similar)} similar tickets")
    for ticket in similar:
        print(f"  - {ticket['query']} (score: {ticket['similarity_score']})")


