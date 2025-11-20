# RAG (Retrieval-Augmented Generation) Documentation

## Overview

UDA-Hub uses a Retrieval-Augmented Generation (RAG) system to provide accurate, knowledge-based responses to customer support tickets. The RAG system combines semantic search with large language models to retrieve relevant information from the knowledge base and generate contextual responses.

## Architecture

### Components

1. **Vector Store**: FAISS (Facebook AI Similarity Search)
2. **Embedding Model**: OpenAI `text-embedding-3-small`
3. **Knowledge Source**: Support articles from the knowledge base
4. **Query Processing**: LangChain integration

### Why FAISS?

- **Fast**: Optimized for similarity search at scale
- **Local**: No external dependencies, works offline
- **Efficient**: Low memory footprint
- **Flexible**: Supports multiple index types

### Why OpenAI Embeddings?

- **High Quality**: State-of-the-art semantic understanding
- **Consistent**: Same model used for queries and documents
- **Dimension**: 1536 dimensions for `text-embedding-3-small`
- **Cost Effective**: Affordable at scale

## Data Flow

```
User Query
    ↓
Query Preprocessing
    ↓
Embedding Generation (OpenAI)
    ↓
Vector Similarity Search (FAISS)
    ↓
Top-K Results with Scores
    ↓
Confidence Filtering (threshold: 0.7)
    ↓
Context Enrichment
    ↓
LLM Generation (GPT-4o-mini)
    ↓
Response to User
```

## Implementation Details

### 1. Vector Store Initialization

**File**: `solution/agentic/rag/vector_store.py`

```python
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
    """
    # Create embeddings model
    embeddings = OpenAIEmbeddings(
        model="text-embedding-3-small",
        dimensions=1536
    )
    
    # Convert articles to LangChain documents
    documents = []
    for article in knowledge_articles:
        doc = Document(
            page_content=f"{article['title']}\n\n{article['content']}",
            metadata={
                "article_id": article["article_id"],
                "title": article["title"],
                "tags": article["tags"],
                "source": "knowledge_base"
            }
        )
        documents.append(doc)
    
    # Create FAISS index
    vector_store = FAISS.from_documents(documents, embeddings)
    
    return vector_store
```

### 2. Knowledge Search

```python
def search_knowledge(
    vector_store: FAISS,
    query: str,
    top_k: int = 5,
    score_threshold: float = 0.7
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
    """
    # Perform similarity search with scores
    results = vector_store.similarity_search_with_score(
        query=query,
        k=top_k
    )
    
    # Filter by threshold and format results
    filtered_results = []
    for doc, score in results:
        # Convert distance to similarity (FAISS returns L2 distance)
        similarity = 1 / (1 + score)
        
        if similarity >= score_threshold:
            filtered_results.append({
                "article_id": doc.metadata["article_id"],
                "title": doc.metadata["title"],
                "content": doc.page_content,
                "tags": doc.metadata["tags"],
                "relevance_score": similarity
            })
    
    return filtered_results
```

### 3. Confidence Scoring

**Confidence Formula**:
```
confidence = (avg_relevance_score * 0.7) + (num_results_found / top_k * 0.3)
```

**Components**:
- **Relevance Score (70%)**: Average similarity score of retrieved documents
- **Coverage (30%)**: How many results were found vs. requested

**Interpretation**:
- **≥ 0.9**: Very high confidence, definitely can answer
- **0.7 - 0.89**: Good confidence, likely can answer
- **0.5 - 0.69**: Moderate confidence, may need escalation
- **< 0.5**: Low confidence, should escalate

```python
def calculate_confidence(results: list[dict], top_k: int) -> float:
    """Calculate confidence score for retrieval results."""
    if not results:
        return 0.0
    
    avg_relevance = sum(r["relevance_score"] for r in results) / len(results)
    coverage = len(results) / top_k
    
    confidence = (avg_relevance * 0.7) + (coverage * 0.3)
    return confidence
```

## Embedding Strategy

### Document Processing

**What gets embedded**:
1. Article title
2. Article content
3. Combined: `f"{title}\n\n{content}"`

**Why combine title and content?**
- Titles often contain key terms (e.g., "How to Cancel Subscription")
- Content provides detailed context
- Combined embedding captures both

**Preprocessing steps**:
1. Lowercase normalization (handled by OpenAI)
2. No special character removal (semantic context preserved)
3. No truncation (full articles embedded)

### Query Processing

**Query enhancement**:
```python
def enhance_query(query: str, ticket_metadata: dict) -> str:
    """
    Enhance user query with ticket metadata.
    
    Args:
        query: Original user query
        ticket_metadata: Classification results, urgency, etc.
        
    Returns:
        Enhanced query string
    """
    enhanced = query
    
    # Add ticket type context
    if ticket_metadata.get("ticket_type"):
        enhanced = f"[{ticket_metadata['ticket_type']}] {enhanced}"
    
    # Add urgency context
    if ticket_metadata.get("urgency") == "high":
        enhanced = f"{enhanced} (urgent)"
    
    return enhanced
```

### Metadata Filtering

FAISS supports metadata filtering for targeted search:

```python
# Search only billing-related articles
results = vector_store.similarity_search(
    query=query,
    k=5,
    filter={"tags": {"$contains": "billing"}}
)
```

## Persistence and Loading

### Save Vector Store

```python
def save_vector_store(vector_store: FAISS, path: str):
    """Save FAISS index to disk."""
    vector_store.save_local(path)
```

### Load Vector Store

```python
def load_vector_store(path: str) -> FAISS:
    """Load FAISS index from disk."""
    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
    vector_store = FAISS.load_local(
        path,
        embeddings,
        allow_dangerous_deserialization=True
    )
    return vector_store
```

### Storage Location

```
solution/
├── data/
│   └── vector_stores/
│       ├── knowledge_base/
│       │   ├── index.faiss
│       │   └── index.pkl
│       └── long_term_memory/
│           ├── index.faiss
│           └── index.pkl
```

## Retrieval Strategies

### 1. Basic Similarity Search

Most common, works for general queries:
```python
results = vector_store.similarity_search(query, k=5)
```

### 2. Similarity Search with Score Threshold

Filter out low-quality results:
```python
results = vector_store.similarity_search_with_score(query, k=5)
filtered = [r for r in results if r[1] > 0.7]
```

### 3. MMR (Maximum Marginal Relevance)

Diversify results to avoid redundancy:
```python
results = vector_store.max_marginal_relevance_search(
    query,
    k=5,
    fetch_k=20,
    lambda_mult=0.5  # Balance relevance vs. diversity
)
```

### 4. Hybrid Search (Planned)

Combine keyword and semantic search:
```python
# Keyword search
keyword_results = keyword_search(query)

# Semantic search
semantic_results = vector_store.similarity_search(query)

# Merge with ranking
final_results = merge_and_rank(keyword_results, semantic_results)
```

## Integration with Knowledge Agent

### Agent Workflow

```python
def knowledge_agent_process(state: AgentState) -> AgentState:
    """
    Knowledge agent processing with RAG.
    
    Steps:
    1. Extract query from user message
    2. Enhance query with ticket metadata
    3. Search vector store
    4. Calculate confidence
    5. Format results for supervisor
    """
    # Extract query
    user_query = state["messages"][-1].content
    
    # Enhance with metadata
    enhanced_query = enhance_query(
        user_query,
        state.get("classification", {})
    )
    
    # Search knowledge base
    results = search_knowledge(
        vector_store=get_vector_store(),
        query=enhanced_query,
        top_k=5,
        score_threshold=0.7
    )
    
    # Calculate confidence
    confidence = calculate_confidence(results, top_k=5)
    
    # Update state
    state["knowledge_results"] = results
    state["confidence"] = confidence
    
    # Add message with results
    if results:
        response = format_knowledge_response(results)
        state["messages"].append(AIMessage(content=response))
    else:
        state["messages"].append(
            AIMessage(content="No relevant knowledge found.")
        )
    
    return state
```

## Performance Optimization

### Indexing Strategies

**Index Type**: `IndexFlatL2` (default FAISS)
- Exact search, no approximation
- Best for small to medium datasets (< 100K documents)
- Fast enough for our use case (< 100ms search)

**For larger scale** (future):
- `IndexIVFFlat`: Inverted file index with clustering
- `IndexHNSW`: Hierarchical Navigable Small World graphs

### Batch Processing

```python
def batch_embed_documents(documents: list[str], batch_size: int = 100):
    """Embed documents in batches to optimize API calls."""
    embeddings_model = OpenAIEmbeddings()
    all_embeddings = []
    
    for i in range(0, len(documents), batch_size):
        batch = documents[i:i+batch_size]
        batch_embeddings = embeddings_model.embed_documents(batch)
        all_embeddings.extend(batch_embeddings)
    
    return all_embeddings
```

### Caching

```python
from functools import lru_cache

@lru_cache(maxsize=100)
def cached_search(query: str, top_k: int) -> tuple:
    """Cache search results for repeated queries."""
    results = search_knowledge(get_vector_store(), query, top_k)
    return tuple(results)
```

## Quality Assurance

### Evaluation Metrics

1. **Retrieval Accuracy**: Are the right articles retrieved?
2. **Retrieval Latency**: How fast are results returned?
3. **Relevance Score Distribution**: Are scores well-calibrated?

### Testing Strategy

```python
def test_retrieval_quality():
    """Test RAG retrieval quality with known queries."""
    test_cases = [
        {
            "query": "How do I cancel my subscription?",
            "expected_articles": ["Cancel or Pause Subscription"],
            "min_score": 0.8
        },
        {
            "query": "Login problems",
            "expected_articles": ["Handle Login Issues"],
            "min_score": 0.7
        }
    ]
    
    for case in test_cases:
        results = search_knowledge(
            vector_store=get_vector_store(),
            query=case["query"],
            top_k=3
        )
        
        # Check if expected article is in results
        titles = [r["title"] for r in results]
        assert any(exp in titles for exp in case["expected_articles"])
        
        # Check minimum score
        assert max(r["relevance_score"] for r in results) >= case["min_score"]
```

## Error Handling

### Common Issues and Solutions

**Issue 1: No results found**
```python
if not results:
    # Fallback: Lower threshold and retry
    results = search_knowledge(vector_store, query, top_k=5, score_threshold=0.5)
    
    if not results:
        # Escalate to human
        return escalate_ticket(state)
```

**Issue 2: Low relevance scores**
```python
if confidence < 0.7:
    # Try query reformulation
    reformulated_query = reformulate_query(query)
    results = search_knowledge(vector_store, reformulated_query, top_k=5)
    
    if calculate_confidence(results, 5) < 0.7:
        return escalate_ticket(state)
```

**Issue 3: Vector store not initialized**
```python
try:
    vector_store = load_vector_store(VECTOR_STORE_PATH)
except FileNotFoundError:
    # Initialize from database
    articles = load_articles_from_db()
    vector_store = initialize_vector_store(articles)
    save_vector_store(vector_store, VECTOR_STORE_PATH)
```

## Future Enhancements

### Planned Improvements

1. **Reranking**: Use cross-encoder model to rerank top results
2. **Query Expansion**: Automatically expand queries with synonyms
3. **Contextual Embeddings**: Use conversation history in embeddings
4. **Multi-Vector**: Store multiple embeddings per document
5. **Hybrid Search**: Combine BM25 keyword search with semantic search

### Advanced Features

1. **Dynamic Indexing**: Auto-update index when KB articles change
2. **A/B Testing**: Compare different embedding models
3. **Feedback Loop**: Learn from user ratings of answers
4. **Cross-Lingual**: Support multiple languages
5. **Visual Search**: Embed images from KB articles (diagrams, screenshots)


