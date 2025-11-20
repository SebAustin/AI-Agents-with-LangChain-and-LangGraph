"""Vector store implementation using FAISS for knowledge base retrieval."""

import os
from typing import Optional
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document


def initialize_vector_store(knowledge_articles: list[dict]) -> FAISS:
    """
    Initialize FAISS vector store with knowledge articles.
    
    Args:
        knowledge_articles: List of dicts with keys: article_id, title, content, tags
        
    Returns:
        FAISS vector store instance
        
    Example:
        >>> articles = [
        ...     {
        ...         "article_id": "1",
        ...         "title": "How to Cancel",
        ...         "content": "To cancel...",
        ...         "tags": "billing, cancel"
        ...     }
        ... ]
        >>> vector_store = initialize_vector_store(articles)
    """
    if not knowledge_articles:
        raise ValueError("No knowledge articles provided")
    
    # Create embeddings model
    embeddings = OpenAIEmbeddings(
        model="text-embedding-3-small",
        base_url="https://openai.vocareum.com/v1"
    )
    
    # Convert articles to LangChain documents
    documents = []
    for article in knowledge_articles:
        # Combine title and content for richer semantic search
        page_content = f"{article['title']}\n\n{article['content']}"
        
        doc = Document(
            page_content=page_content,
            metadata={
                "article_id": article["article_id"],
                "title": article["title"],
                "tags": article.get("tags", ""),
                "source": "knowledge_base"
            }
        )
        documents.append(doc)
    
    # Create FAISS index
    vector_store = FAISS.from_documents(documents, embeddings)
    
    return vector_store


def save_vector_store(vector_store: FAISS, path: str) -> None:
    """
    Save FAISS index to disk.
    
    Args:
        vector_store: FAISS vector store instance
        path: Directory path to save the index
        
    Example:
        >>> save_vector_store(vector_store, "data/vector_stores/knowledge_base")
    """
    os.makedirs(path, exist_ok=True)
    vector_store.save_local(path)


def load_vector_store(path: str, allow_dangerous_deserialization: bool = True) -> FAISS:
    """
    Load FAISS index from disk.
    
    Args:
        path: Directory path where the index is saved
        allow_dangerous_deserialization: Allow pickle deserialization (required for FAISS)
        
    Returns:
        FAISS vector store instance
        
    Example:
        >>> vector_store = load_vector_store("data/vector_stores/knowledge_base")
    """
    embeddings = OpenAIEmbeddings(
        model="text-embedding-3-small",
        base_url="https://openai.vocareum.com/v1"
    )
    vector_store = FAISS.load_local(
        path,
        embeddings,
        allow_dangerous_deserialization=allow_dangerous_deserialization
    )
    return vector_store


def search_knowledge(
    vector_store: FAISS,
    query: str,
    top_k: int = 5,
    score_threshold: float = 0.6  # Lowered from 0.7 to accept more results
) -> list[dict]:
    """
    Search knowledge base for relevant articles.
    
    Args:
        vector_store: Initialized FAISS vector store
        query: User query string
        top_k: Number of results to return
        score_threshold: Minimum similarity score (0-1)
        
    Returns:
        List of relevant articles with scores
        
    Example:
        >>> results = search_knowledge(
        ...     vector_store,
        ...     "How do I cancel my subscription?",
        ...     top_k=3,
        ...     score_threshold=0.7
        ... )
        >>> for result in results:
        ...     print(f"{result['title']}: {result['relevance_score']}")
    """
    # Perform similarity search with scores
    # FAISS returns (Document, distance) tuples
    results_with_scores = vector_store.similarity_search_with_score(
        query=query,
        k=top_k
    )
    
    # Filter by threshold and format results
    filtered_results = []
    
    for doc, distance in results_with_scores:
        # Convert L2 distance to similarity score (0-1 range)
        # Lower distance = higher similarity
        # For cosine similarity normalized embeddings, distance ≈ 0-2
        # Using exponential decay: similarity = exp(-distance/2)
        # This gives: distance 0→1.0, distance 1→0.6, distance 2→0.37
        import math
        similarity = math.exp(-distance / 2.0)
        
        if similarity >= score_threshold:
            filtered_results.append({
                "article_id": doc.metadata.get("article_id", ""),
                "title": doc.metadata.get("title", ""),
                "content": doc.page_content,
                "tags": doc.metadata.get("tags", ""),
                "relevance_score": round(similarity, 3)
            })
    
    # Sort by relevance score descending
    filtered_results.sort(key=lambda x: x["relevance_score"], reverse=True)
    
    return filtered_results


def calculate_confidence(results: list[dict], top_k: int) -> float:
    """
    Calculate confidence score for retrieval results.
    
    Confidence formula:
        confidence = (avg_relevance_score * 0.7) + (num_results_found / top_k * 0.3)
    
    Args:
        results: List of search results with relevance_score
        top_k: Number of results requested
        
    Returns:
        Confidence score between 0 and 1
        
    Interpretation:
        >= 0.9: Very high confidence
        0.7 - 0.89: Good confidence
        0.5 - 0.69: Moderate confidence
        < 0.5: Low confidence
        
    Example:
        >>> results = [{"relevance_score": 0.9}, {"relevance_score": 0.85}]
        >>> confidence = calculate_confidence(results, top_k=5)
        >>> print(f"Confidence: {confidence:.2f}")
        Confidence: 0.74
    """
    if not results:
        return 0.0
    
    # Average relevance score (70% weight)
    avg_relevance = sum(r["relevance_score"] for r in results) / len(results)
    
    # Coverage: how many results found vs requested (30% weight)
    coverage = min(len(results) / top_k, 1.0)
    
    confidence = (avg_relevance * 0.7) + (coverage * 0.3)
    
    return round(confidence, 3)


def enhance_query(query: str, ticket_metadata: Optional[dict] = None) -> str:
    """
    Enhance user query with ticket metadata for better retrieval.
    
    Args:
        query: Original user query
        ticket_metadata: Dict with classification, urgency, etc.
        
    Returns:
        Enhanced query string
        
    Example:
        >>> enhanced = enhance_query(
        ...     "I can't access my account",
        ...     {"ticket_type": "technical", "urgency": "high"}
        ... )
        >>> print(enhanced)
        [technical] I can't access my account (urgent)
    """
    if not ticket_metadata:
        return query
    
    enhanced = query
    
    # Add ticket type context
    if ticket_metadata.get("ticket_type"):
        ticket_type = ticket_metadata["ticket_type"]
        enhanced = f"[{ticket_type}] {enhanced}"
    
    # Add urgency context for high priority
    if ticket_metadata.get("urgency") == "high":
        enhanced = f"{enhanced} (urgent)"
    
    return enhanced


def get_article_by_title(vector_store: FAISS, title: str) -> Optional[dict]:
    """
    Retrieve a specific article by exact title match.
    
    Args:
        vector_store: FAISS vector store
        title: Exact article title
        
    Returns:
        Article dict or None if not found
        
    Example:
        >>> article = get_article_by_title(vector_store, "How to Cancel Subscription")
        >>> if article:
        ...     print(article['content'])
    """
    # Use similarity search with the title as query
    results = search_knowledge(
        vector_store,
        query=title,
        top_k=1,
        score_threshold=0.9  # High threshold for exact match
    )
    
    if results and results[0]["title"].lower() == title.lower():
        return results[0]
    
    return None


def batch_search_knowledge(
    vector_store: FAISS,
    queries: list[str],
    top_k: int = 3
) -> dict[str, list[dict]]:
    """
    Perform batch search for multiple queries.
    
    Args:
        vector_store: FAISS vector store
        queries: List of query strings
        top_k: Number of results per query
        
    Returns:
        Dict mapping each query to its results
        
    Example:
        >>> queries = ["How to cancel?", "Payment failed"]
        >>> all_results = batch_search_knowledge(vector_store, queries)
        >>> for query, results in all_results.items():
        ...     print(f"{query}: {len(results)} results")
    """
    results_map = {}
    
    for query in queries:
        results = search_knowledge(vector_store, query, top_k=top_k)
        results_map[query] = results
    
    return results_map


