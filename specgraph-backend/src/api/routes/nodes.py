"""
Spec Nodes API Routes - Phase 1
CRUD operations for specification nodes
Spec reference: phase-1-core-infrastructure.md:103-108, 333-430
"""

from typing import List, Optional
from fastapi import APIRouter, HTTPException, Security, status, Path, Body
from datetime import datetime

from ...models.spec_node import (
    SpecNode,
    CreateSpecNodeRequest,
    UpdateSpecNodeRequest,
    NodeType,
    NodeStatus,
)
from ...models.spec_relationship import SpecRelationship, CreateRelationshipRequest
from ...services.neo4j_service import get_neo4j_service
from ...services.embedding_service import get_embedding_service
from ...utils.logger import get_logger
from ...utils.validation import validate_spec_node_id, validate_markdown_content
from ..middleware.auth import verify_read_permission, verify_write_permission

logger = get_logger(__name__)
router = APIRouter()


def _generate_node_id(node_type: NodeType, content: str, version: str) -> str:
    """
    Generate a unique node ID from type and content.
    Format: {type}-{kebab-case-name}-v{version}
    """
    # Extract a name from content (first heading or first few words)
    import re

    # Try to find first markdown heading
    heading_match = re.search(r'^#+ (.+)$', content, re.MULTILINE)
    if heading_match:
        name = heading_match.group(1).strip()
    else:
        # Use first 3-5 words
        words = content.strip().split()[:4]
        name = ' '.join(words)

    # Convert to kebab-case
    name = name.lower()
    name = re.sub(r'[^a-z0-9\s-]', '', name)  # Remove special chars
    name = re.sub(r'\s+', '-', name)  # Replace spaces with hyphens
    name = re.sub(r'-+', '-', name)  # Collapse multiple hyphens
    name = name.strip('-')  # Remove leading/trailing hyphens

    # Limit length
    name = name[:50]

    # Map node type to prefix
    type_prefix = {
        NodeType.PROJECT_CONTEXT: "project",
        NodeType.ARCHITECTURE_DECISION: "adr",
        NodeType.DOMAIN_CONCEPT: "domain",
        NodeType.DATA_CONTRACT: "contract",
        NodeType.STANDARD: "standard",
        NodeType.FEATURE_SPEC: "feature",
    }

    prefix = type_prefix.get(node_type, "spec")
    node_id = f"{prefix}-{name}-v{version.split('.')[0]}"

    return node_id


@router.post(
    "/nodes",
    response_model=SpecNode,
    status_code=status.HTTP_201_CREATED,
    summary="Create a spec node",
    description="Create a new specification node in the knowledge graph. "
    "Automatically generates embeddings if auto_embedding_generation is enabled.",
)
async def create_node(
    request: CreateSpecNodeRequest = Body(...),
    auth: dict = Security(verify_write_permission),
):
    """
    Create a new spec node.

    Request body should include:
    - type: SDD node type
    - content: Markdown content
    - status: Lifecycle status (default: draft)
    - version: Semantic version (default: 1.0.0)
    - author: Creator email/username
    - metadata: Optional metadata dict
    - relationships: Optional list of relationships to create

    Response: Created SpecNode with generated ID and embedding
    """
    # Validate content
    is_valid, error_msg = validate_markdown_content(request.content)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid content: {error_msg}",
        )

    # Generate node ID
    node_id = _generate_node_id(request.type, request.content, request.version)
    logger.info(f"Creating node: {node_id}")

    # Generate embedding
    embedding = None
    try:
        async with get_embedding_service() as embedding_service:
            embedding = await embedding_service.generate_embedding(request.content)
        logger.info(f"Generated embedding for node: {node_id}")
    except Exception as e:
        logger.error(f"Failed to generate embedding: {e}")
        # Continue without embedding if generation fails (can be retried later)
        if request.status == NodeStatus.APPROVED:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to generate embedding. Approved nodes require embeddings.",
            )

    # Create SpecNode instance
    node = SpecNode(
        id=node_id,
        type=request.type,
        content=request.content,
        content_embedding=embedding,
        status=request.status,
        version=request.version,
        author=request.author,
        metadata=request.metadata,
    )

    # Save to Neo4j
    neo4j_service = get_neo4j_service()

    try:
        created_node = neo4j_service.create_node(node)
    except Exception as e:
        logger.error(f"Failed to create node in Neo4j: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create node: {str(e)}",
        )

    # Create relationships if specified
    if request.relationships:
        for rel_req in request.relationships:
            try:
                relationship = SpecRelationship(
                    type=rel_req["type"],
                    from_node_id=node_id,
                    to_node_id=rel_req["target_id"],
                    reason=rel_req.get("reason", ""),
                    confidence=rel_req.get("confidence"),
                    created_by=request.author,
                )
                neo4j_service.create_relationship(node_id, rel_req["target_id"], relationship)
                logger.info(f"Created relationship: {node_id} -> {rel_req['target_id']}")
            except Exception as e:
                logger.error(f"Failed to create relationship: {e}")
                # Continue - node is created, relationships can be added later

    return created_node


@router.get(
    "/nodes/{node_id}",
    response_model=SpecNode,
    summary="Retrieve a spec node",
    description="Get a specification node by its unique ID",
)
async def get_node(
    node_id: str = Path(..., description="Unique node ID"),
    auth: dict = Security(verify_read_permission),
):
    """
    Retrieve a spec node by ID.

    Path parameter:
    - node_id: Unique node identifier

    Response: SpecNode if found, 404 if not found
    """
    # Validate ID format
    if not validate_spec_node_id(node_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid node ID format: {node_id}",
        )

    neo4j_service = get_neo4j_service()
    node = neo4j_service.get_node(node_id)

    if not node:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Node not found: {node_id}",
        )

    logger.info(f"Retrieved node: {node_id}")
    return node


@router.put(
    "/nodes/{node_id}",
    response_model=SpecNode,
    summary="Update a spec node",
    description="Update an existing specification node",
)
async def update_node(
    node_id: str = Path(..., description="Unique node ID"),
    request: UpdateSpecNodeRequest = Body(...),
    auth: dict = Security(verify_write_permission),
):
    """
    Update a spec node.

    Path parameter:
    - node_id: Unique node identifier

    Request body can include:
    - content: Updated markdown content
    - status: Updated status
    - version: Updated version
    - metadata: Updated metadata

    Response: Updated SpecNode if successful, 404 if not found
    """
    # Validate ID format
    if not validate_spec_node_id(node_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid node ID format: {node_id}",
        )

    # Validate content if provided
    if request.content:
        is_valid, error_msg = validate_markdown_content(request.content)
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid content: {error_msg}",
            )

    # Generate new embedding if content changed
    embedding = None
    if request.content:
        try:
            async with get_embedding_service() as embedding_service:
                embedding = await embedding_service.generate_embedding(request.content)
            logger.info(f"Generated new embedding for node: {node_id}")
        except Exception as e:
            logger.error(f"Failed to generate embedding: {e}")
            # Continue without embedding update

    # Update node
    neo4j_service = get_neo4j_service()

    try:
        updated_node = neo4j_service.update_node(
            node_id=node_id,
            content=request.content,
            status=request.status,
            version=request.version,
            metadata=request.metadata,
            content_embedding=embedding,
        )
    except Exception as e:
        logger.error(f"Failed to update node in Neo4j: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update node: {str(e)}",
        )

    if not updated_node:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Node not found: {node_id}",
        )

    logger.info(f"Updated node: {node_id}")
    return updated_node


@router.delete(
    "/nodes/{node_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a spec node",
    description="Delete a specification node and all its relationships",
)
async def delete_node(
    node_id: str = Path(..., description="Unique node ID"),
    auth: dict = Security(verify_write_permission),
):
    """
    Delete a spec node.

    Path parameter:
    - node_id: Unique node identifier

    Response: 204 No Content if successful, 404 if not found
    """
    # Validate ID format
    if not validate_spec_node_id(node_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid node ID format: {node_id}",
        )

    neo4j_service = get_neo4j_service()
    deleted = neo4j_service.delete_node(node_id)

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Node not found: {node_id}",
        )

    logger.info(f"Deleted node: {node_id}")
    return None


@router.get(
    "/nodes/{node_id}/relationships",
    response_model=List[SpecRelationship],
    summary="Get node relationships",
    description="Get all relationships for a node (incoming, outgoing, or both)",
)
async def get_node_relationships(
    node_id: str = Path(..., description="Unique node ID"),
    direction: str = "both",  # 'incoming', 'outgoing', or 'both'
    auth: dict = Security(verify_read_permission),
):
    """
    Get relationships for a node.

    Path parameter:
    - node_id: Unique node identifier

    Query parameter:
    - direction: 'incoming', 'outgoing', or 'both' (default: both)

    Response: List of relationships
    """
    # Validate ID format
    if not validate_spec_node_id(node_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid node ID format: {node_id}",
        )

    neo4j_service = get_neo4j_service()

    try:
        relationships = neo4j_service.get_node_relationships(node_id, direction=direction)
    except Exception as e:
        logger.error(f"Failed to get relationships: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get relationships: {str(e)}",
        )

    logger.info(f"Retrieved {len(relationships)} relationships for node: {node_id}")
    return relationships