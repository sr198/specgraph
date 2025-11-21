"""
Search API Routes - Phase 1
Semantic search over specification nodes
Spec reference: phase-1-core-infrastructure.md:107, 435-469
"""

from typing import List, Optional
from fastapi import APIRouter, HTTPException, Security, status, Body
from pydantic import BaseModel, Field
from datetime import datetime
import time

from ...models.spec_node import SpecNode, NodeType
from ...services.neo4j_service import get_neo4j_service
from ...services.embedding_service import get_embedding_service
from ...utils.logger import get_logger
from ..middleware.auth import verify_read_permission

logger = get_logger(__name__)
router = APIRouter()


class SearchRequest(BaseModel):
    """Request model for semantic search"""

    query: str = Field(..., min_length=1, description="Search query text")
    node_types: Optional[List[NodeType]] = Field(
        None, description="Filter by node types (optional)"
    )
    top_k: int = Field(5, ge=1, le=50, description="Number of results to return")
    min_similarity: float = Field(
        0.0, ge=0.0, le=1.0, description="Minimum similarity score"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "query": "How do we handle bulk operations in the support domain?",
                "node_types": ["ArchitectureDecision", "FeatureSpec"],
                "top_k": 5,
                "min_similarity": 0.7,
            }
        }


class SearchResultItem(BaseModel):
    """Single search result item"""

    id: str
    type: str
    similarity_score: float
    content_preview: str = Field(..., description="First 200 characters of content")
    metadata: dict


class SearchResponse(BaseModel):
    """Response model for semantic search"""

    results: List[SearchResultItem]
    query_embedding: Optional[List[float]] = Field(
        None, description="Embedding of the search query"
    )
    execution_time_ms: int = Field(..., description="Search execution time in milliseconds")
    total_results: int = Field(..., description="Total number of results returned")

    class Config:
        json_schema_extra = {
            "example": {
                "results": [
                    {
                        "id": "adr-7-bulk-ops-v1",
                        "type": "ArchitectureDecision",
                        "similarity_score": 0.89,
                        "content_preview": "# ADR-7: Bulk Operations Pattern\n\nIntroduce standardized bulk operation pattern...",
                        "metadata": {"tags": ["architecture", "patterns"]},
                    }
                ],
                "execution_time_ms": 245,
                "total_results": 1,
            }
        }


@router.post(
    "/search",
    response_model=SearchResponse,
    summary="Semantic search",
    description="Perform semantic search over spec nodes using vector similarity. "
    "Generates embedding for query and finds most similar nodes in the knowledge graph.",
)
async def search_nodes(
    request: SearchRequest = Body(...),
    auth: dict = Security(verify_read_permission),
    include_embedding: bool = False,
):
    """
    Perform semantic search over spec nodes.

    Request body should include:
    - query: Search query text
    - node_types: Optional filter by node types
    - top_k: Number of results (default: 5, max: 50)
    - min_similarity: Minimum similarity score (default: 0.0)

    Query parameters:
    - include_embedding: Include query embedding in response (default: false)

    Response: SearchResponse with matching nodes and similarity scores
    """
    start_time = time.time()

    logger.info(
        f"Semantic search: query='{request.query[:50]}...', "
        f"top_k={request.top_k}, min_similarity={request.min_similarity}"
    )

    # Generate embedding for query
    query_embedding = None
    try:
        async with get_embedding_service() as embedding_service:
            query_embedding = await embedding_service.generate_embedding(request.query)
        logger.info("Generated embedding for search query")
    except Exception as e:
        logger.error(f"Failed to generate query embedding: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate query embedding",
        )

    # Perform vector similarity search
    neo4j_service = get_neo4j_service()

    try:
        search_results = neo4j_service.vector_search(
            query_embedding=query_embedding,
            top_k=request.top_k,
            node_types=request.node_types,
            min_similarity=request.min_similarity,
        )
    except Exception as e:
        logger.error(f"Vector search failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Search failed: {str(e)}",
        )

    # Format results
    results = []
    for result in search_results:
        node: SpecNode = result["node"]
        score: float = result["similarity_score"]

        # Create content preview (first 200 chars)
        content_preview = node.content[:200]
        if len(node.content) > 200:
            content_preview += "..."

        results.append(
            SearchResultItem(
                id=node.id,
                type=node.type.value,
                similarity_score=score,
                content_preview=content_preview,
                metadata=node.metadata,
            )
        )

    # Calculate execution time
    execution_time_ms = int((time.time() - start_time) * 1000)

    logger.info(
        f"Search completed: {len(results)} results in {execution_time_ms}ms"
    )

    return SearchResponse(
        results=results,
        query_embedding=query_embedding if include_embedding else None,
        execution_time_ms=execution_time_ms,
        total_results=len(results),
    )


@router.get(
    "/nodes",
    response_model=List[SpecNode],
    summary="List nodes by type",
    description="Retrieve nodes filtered by type and optionally by status",
)
async def list_nodes(
    node_type: Optional[NodeType] = None,
    status: Optional[str] = None,
    limit: int = 100,
    auth: dict = Security(verify_read_permission),
):
    """
    List spec nodes with optional filtering.

    Query parameters:
    - node_type: Filter by SDD node type (optional)
    - status: Filter by status (draft, approved, implemented, deprecated)
    - limit: Maximum number of results (default: 100, max: 1000)

    Response: List of SpecNode objects
    """
    if limit > 1000:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Limit cannot exceed 1000",
        )

    neo4j_service = get_neo4j_service()

    try:
        if node_type:
            from ...models.spec_node import NodeStatus

            node_status = NodeStatus(status) if status else None
            nodes = neo4j_service.search_by_type(
                node_type=node_type, status=node_status, limit=limit
            )
        else:
            # Get all nodes (up to limit)
            # This is a simple implementation - for production, consider pagination
            with neo4j_service.get_session() as session:
                result = session.run(
                    """
                    MATCH (n:SpecNode)
                    RETURN n
                    LIMIT $limit
                    """,
                    limit=limit,
                )

                nodes = []
                for record in result:
                    node_data = dict(record["n"])
                    nodes.append(SpecNode.from_neo4j_node(node_data))

    except Exception as e:
        logger.error(f"Failed to list nodes: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list nodes: {str(e)}",
        )

    logger.info(f"Listed {len(nodes)} nodes")
    return nodes