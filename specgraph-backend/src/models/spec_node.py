"""
SpecNode Model - Phase 1
Domain model representing a single SDD specification unit
Spec reference: phase-1-core-infrastructure.md:263-288
"""

from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum
from pydantic import BaseModel, Field, field_validator
import re


class NodeType(str, Enum):
    """SDD node types (6 levels)"""
    PROJECT_CONTEXT = "ProjectContext"
    ARCHITECTURE_DECISION = "ArchitectureDecision"
    DOMAIN_CONCEPT = "DomainConcept"
    DATA_CONTRACT = "DataContract"
    STANDARD = "Standard"
    FEATURE_SPEC = "FeatureSpec"


class NodeStatus(str, Enum):
    """Lifecycle status of a spec node"""
    DRAFT = "draft"
    APPROVED = "approved"
    IMPLEMENTED = "implemented"
    DEPRECATED = "deprecated"


class SpecNode(BaseModel):
    """
    Represents a single specification node in the knowledge graph

    Attributes:
        id: Unique identifier (format: {type}-{kebab-case-name}-v{version})
        type: One of 6 SDD node types
        content: Markdown content of the specification
        content_embedding: Vector embedding (1536-dim) for semantic search
        status: Lifecycle status
        version: Semantic version string
        author: Email or username of creator
        created_at: Creation timestamp (ISO 8601)
        updated_at: Last update timestamp (ISO 8601)
        metadata: Flexible key-value pairs for additional data

    Invariants:
        - id must match pattern: ^[a-z0-9-]+-v\\d+$
        - content cannot be empty for status=approved
        - content_embedding must be generated before status=approved
        - type must be one of 6 valid SDD levels
    """

    id: str = Field(..., description="Unique identifier")
    type: NodeType = Field(..., description="SDD node type")
    content: str = Field(..., description="Markdown content")
    content_embedding: Optional[List[float]] = Field(
        None,
        description="1536-dim vector embedding",
        min_length=1536,
        max_length=1536,
    )
    status: NodeStatus = Field(default=NodeStatus.DRAFT, description="Lifecycle status")
    version: str = Field(..., description="Semantic version (e.g., 1.0.0)")
    author: str = Field(..., description="Creator email or username")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Update timestamp")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

    @field_validator('id')
    @classmethod
    def validate_id_format(cls, v: str) -> str:
        """Validate ID matches required pattern"""
        pattern = r'^[a-z0-9-]+-v\d+$'
        if not re.match(pattern, v):
            raise ValueError(
                f"ID must match pattern '{pattern}'. "
                f"Example: 'feature-bulk-assign-v1'"
            )
        return v

    @field_validator('content')
    @classmethod
    def validate_content_not_empty(cls, v: str, info) -> str:
        """Ensure content is not empty for approved nodes"""
        if not v or not v.strip():
            raise ValueError("Content cannot be empty")
        return v

    @field_validator('version')
    @classmethod
    def validate_version_format(cls, v: str) -> str:
        """Validate semantic version format"""
        pattern = r'^\d+\.\d+(\.\d+)?$'
        if not re.match(pattern, v):
            raise ValueError(
                f"Version must follow semantic versioning (e.g., '1.0' or '1.0.0')"
            )
        return v

    def model_post_init(self, __context: Any) -> None:
        """Post-initialization validation"""
        # Invariant: content_embedding required for approved status
        if self.status == NodeStatus.APPROVED and not self.content_embedding:
            raise ValueError(
                "Content embedding must be generated before node can be approved"
            )

    def to_neo4j_properties(self) -> Dict[str, Any]:
        """Convert to Neo4j node properties"""
        props = {
            "id": self.id,
            "type": self.type.value,
            "content": self.content,
            "status": self.status.value,
            "version": self.version,
            "author": self.author,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "metadata": self.metadata,
        }

        if self.content_embedding:
            props["content_embedding"] = self.content_embedding

        return props

    @classmethod
    def from_neo4j_node(cls, node: Dict[str, Any]) -> "SpecNode":
        """Create SpecNode from Neo4j node data"""
        return cls(
            id=node["id"],
            type=NodeType(node["type"]),
            content=node["content"],
            content_embedding=node.get("content_embedding"),
            status=NodeStatus(node["status"]),
            version=node["version"],
            author=node["author"],
            created_at=datetime.fromisoformat(node["created_at"].replace("Z", "+00:00"))
            if isinstance(node["created_at"], str)
            else node["created_at"],
            updated_at=datetime.fromisoformat(node["updated_at"].replace("Z", "+00:00"))
            if isinstance(node["updated_at"], str)
            else node["updated_at"],
            metadata=node.get("metadata", {}),
        )

    class Config:
        json_schema_extra = {
            "example": {
                "id": "feature-bulk-assign-v1",
                "type": "FeatureSpec",
                "content": "# Feature: Bulk Ticket Assignment\n\n## Summary\n...",
                "status": "draft",
                "version": "1.0.0",
                "author": "dev@example.com",
                "metadata": {"tags": ["support", "bulk-operations"]},
            }
        }


class CreateSpecNodeRequest(BaseModel):
    """Request model for creating a spec node"""
    type: NodeType
    content: str = Field(..., min_length=1)
    status: NodeStatus = NodeStatus.DRAFT
    version: str = "1.0.0"
    author: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    relationships: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Relationships to create with this node"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "type": "FeatureSpec",
                "content": "# Feature: Bulk Ticket Assignment\\n\\n## Summary\\n...",
                "status": "draft",
                "version": "1.0.0",
                "author": "dev@example.com",
                "metadata": {"tags": ["support"]},
                "relationships": [
                    {
                        "type": "REFERENCES",
                        "target_id": "domain-support-v1",
                        "reason": "Primary domain for this feature"
                    }
                ],
            }
        }


class UpdateSpecNodeRequest(BaseModel):
    """Request model for updating a spec node"""
    content: Optional[str] = None
    status: Optional[NodeStatus] = None
    version: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

    class Config:
        json_schema_extra = {
            "example": {
                "content": "# Updated content...",
                "status": "approved",
                "metadata": {"tags": ["support", "updated"]},
            }
        }