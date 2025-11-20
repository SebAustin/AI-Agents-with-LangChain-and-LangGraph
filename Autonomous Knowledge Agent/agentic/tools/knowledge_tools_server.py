"""Knowledge Tools MCP server for knowledge base operations."""

import os
from typing import Optional
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastmcp import FastMCP

# Import UDA-Hub models for knowledge base
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from data.models import udahub

# Import RAG functions
from agentic.rag import vector_store as vs

# Initialize MCP server
mcp = FastMCP("Knowledge Tools")

# Database setup
DB_PATH = os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'core', 'udahub.db')
engine = create_engine(f"sqlite:///{DB_PATH}", echo=False)
Session = sessionmaker(bind=engine)

# Vector store path
VECTOR_STORE_PATH = os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'vector_stores', 'knowledge_base')

# Cache for vector store
_vector_store_cache = None


def get_session():
    """Get database session."""
    return Session()


def get_vector_store():
    """Get or load vector store."""
    global _vector_store_cache
    
    if _vector_store_cache is not None:
        return _vector_store_cache
    
    # Try to load existing vector store
    index_path = os.path.join(VECTOR_STORE_PATH, 'index.faiss')
    
    if os.path.exists(index_path):
        try:
            _vector_store_cache = vs.load_vector_store(VECTOR_STORE_PATH)
            return _vector_store_cache
        except Exception as e:
            # Will initialize new one below
            pass
    
    # Initialize new vector store from database
    try:
        session = get_session()
        articles = session.query(udahub.Knowledge).all()
        session.close()
        
        if not articles:
            return None
        
        articles_list = [
            {
                "article_id": article.article_id,
                "title": article.title,
                "content": article.content,
                "tags": article.tags or ""
            }
            for article in articles
        ]
        
        _vector_store_cache = vs.initialize_vector_store(articles_list)
        
        # Save for future use
        vs.save_vector_store(_vector_store_cache, VECTOR_STORE_PATH)
        
        return _vector_store_cache
        
    except Exception as e:
        print(f"Error initializing vector store: {e}")
        return None


def initialize_vector_store():
    """
    Helper function to initialize vector store (callable directly).
    
    Returns:
        Dictionary with success status and article count
    """
    global _vector_store_cache
    
    try:
        session = get_session()
        articles = session.query(udahub.Knowledge).all()
        session.close()
        
        if not articles:
            return {
                "success": False,
                "error": "No articles found in database",
                "error_code": "NOT_FOUND"
            }
        
        articles_list = [
            {
                "article_id": article.article_id,
                "title": article.title,
                "content": article.content,
                "tags": article.tags or ""
            }
            for article in articles
        ]
        
        # Initialize new vector store
        _vector_store_cache = vs.initialize_vector_store(articles_list)
        
        # Save to disk
        vs.save_vector_store(_vector_store_cache, VECTOR_STORE_PATH)
        
        return {
            "success": True,
            "message": "Vector store initialized successfully",
            "articles_indexed": len(articles_list)
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": f"Initialization error: {str(e)}",
            "error_code": "DATABASE_ERROR"
        }


def search_knowledge_base_direct(
    query: str,
    top_k: int = 5,
    score_threshold: float = 0.6,
    tags: Optional[str] = None
) -> dict:
    """
    Direct callable function for semantic search of knowledge base articles.
    NOT decorated with @mcp.tool() so it can be called directly by agents.
    
    Args:
        query: Search query string
        top_k: Number of results to return (default: 5)
        score_threshold: Minimum similarity score 0-1 (default: 0.6)
        tags: Optional comma-separated tags to filter by
        
    Returns:
        Dictionary with articles, confidence, and count
    """
    try:
        vector_store = get_vector_store()
        
        if vector_store is None:
            return {
                "error": "Vector store not initialized",
                "error_code": "DATABASE_ERROR",
                "articles": [],
                "confidence": 0.0,
                "num_results": 0
            }
        
        # Search using RAG module
        results = vs.search_knowledge(
            vector_store=vector_store,
            query=query,
            top_k=top_k,
            score_threshold=score_threshold
        )
        
        # Filter by tags if provided
        if tags:
            tag_list = [t.strip().lower() for t in tags.split(',')]
            results = [
                r for r in results
                if any(tag in r.get('tags', '').lower() for tag in tag_list)
            ]
        
        # Calculate confidence
        confidence = vs.calculate_confidence(results, top_k)
        
        return {
            "articles": results,
            "confidence": confidence,
            "num_results": len(results)
        }
        
    except Exception as e:
        print(f"Search error: {e}")
        import traceback
        traceback.print_exc()
        return {
            "error": f"Search error: {str(e)}",
            "error_code": "DATABASE_ERROR",
            "articles": [],
            "confidence": 0.0,
            "num_results": 0
        }


@mcp.tool()
def search_knowledge_base(
    query: str,
    top_k: int = 5,
    score_threshold: float = 0.6,
    tags: Optional[str] = None
) -> dict:
    """
    Semantic search of knowledge base articles (MCP tool wrapper).
    
    Args:
        query: Search query string
        top_k: Number of results to return (default: 5)
        score_threshold: Minimum similarity score 0-1 (default: 0.6)
        tags: Optional comma-separated tags to filter by
        
    Returns:
        Dictionary with articles, confidence, and count
    """
    return search_knowledge_base_direct(query, top_k, score_threshold, tags)


@mcp.tool()
def get_article_by_id(article_id: str) -> dict:
    """
    Retrieve a specific article by ID.
    
    Args:
        article_id: Article ID to retrieve
        
    Returns:
        Article details or error
        
    Example:
        >>> result = get_article_by_id("21e466ef-11a9-4637-b970-859fcc89cff0")
        >>> print(result["title"])
        How to Reserve a Spot for an Event
    """
    try:
        session = get_session()
        article = session.query(udahub.Knowledge).filter_by(
            article_id=article_id
        ).first()
        session.close()
        
        if not article:
            return {
                "error": "Article not found",
                "error_code": "NOT_FOUND"
            }
        
        return {
            "article_id": article.article_id,
            "title": article.title,
            "content": article.content,
            "tags": article.tags or "",
            "created_at": article.created_at.isoformat() if article.created_at else None,
            "updated_at": article.updated_at.isoformat() if article.updated_at else None
        }
        
    except Exception as e:
        return {
            "error": f"Database error: {str(e)}",
            "error_code": "DATABASE_ERROR"
        }


@mcp.tool()
def list_all_articles(account_id: str = "cultpass") -> dict:
    """
    List all knowledge base articles for an account.
    
    Args:
        account_id: Account ID to filter by (default: "cultpass")
        
    Returns:
        Dictionary with list of article summaries
        
    Example:
        >>> result = list_all_articles()
        >>> print(len(result["articles"]))
        14
    """
    try:
        session = get_session()
        articles = session.query(udahub.Knowledge).filter_by(
            account_id=account_id
        ).all()
        session.close()
        
        articles_list = [
            {
                "article_id": article.article_id,
                "title": article.title,
                "tags": article.tags or "",
                "created_at": article.created_at.isoformat() if article.created_at else None
            }
            for article in articles
        ]
        
        return {
            "articles": articles_list,
            "count": len(articles_list)
        }
        
    except Exception as e:
        return {
            "error": f"Database error: {str(e)}",
            "error_code": "DATABASE_ERROR"
        }


@mcp.tool()
def refresh_vector_store() -> dict:
    """
    Refresh the vector store with latest articles from database.
    
    Returns:
        Success status and article count
        
    Example:
        >>> result = refresh_vector_store()
        >>> print(result["success"], result["articles_indexed"])
        True 14
    """
    global _vector_store_cache
    
    try:
        session = get_session()
        articles = session.query(udahub.Knowledge).all()
        session.close()
        
        if not articles:
            return {
                "error": "No articles found in database",
                "error_code": "NOT_FOUND"
            }
        
        articles_list = [
            {
                "article_id": article.article_id,
                "title": article.title,
                "content": article.content,
                "tags": article.tags or ""
            }
            for article in articles
        ]
        
        # Initialize new vector store
        _vector_store_cache = vs.initialize_vector_store(articles_list)
        
        # Save to disk
        vs.save_vector_store(_vector_store_cache, VECTOR_STORE_PATH)
        
        return {
            "success": True,
            "message": "Vector store refreshed successfully",
            "articles_indexed": len(articles_list)
        }
        
    except Exception as e:
        return {
            "error": f"Refresh error: {str(e)}",
            "error_code": "DATABASE_ERROR"
        }


if __name__ == "__main__":
    # Run the MCP server
    mcp.run()


